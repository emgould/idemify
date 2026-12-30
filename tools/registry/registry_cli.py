"""Local registry developer tooling; no runtime service or automatic uploads."""
import argparse
import json
import re
import subprocess
import sys
import os
import tempfile
from pathlib import Path
from urllib.parse import quote
import yaml
from jsonschema import Draft202012Validator

SLOT = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
SEGMENT = re.compile(r"[A-Za-z0-9._~-]+")
SLUG = re.compile(r"[a-z][a-z0-9-]*")
PROVIDER = re.compile(r"[a-z0-9][a-z0-9.-]*")

class StrictLoader(yaml.BaseLoader):
    """String-only scalar subset; no implicit YAML type coercion."""
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases are not supported")
        event = self.peek_event()
        if getattr(event, "anchor", None) or getattr(event, "tag", None):
            raise ValueError("YAML anchors and explicit tags are not supported")
        return super().compose_node(parent, index)

def mapping(loader, node):
    out = {}
    for k, v in node.value:
        key = loader.construct_object(k)
        if not isinstance(key, str) or key in out or key == "<<":
            raise ValueError("duplicate, non-string or merge key")
        out[key] = loader.construct_object(v)
    return out

StrictLoader.add_constructor("tag:yaml.org,2002:map", mapping)

def load(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=StrictLoader)

def validate_definition(d, schema):
    # URI syntax is enforced by the schema pattern even without optional format extras.
    Draft202012Validator(schema).validate(d)
    prefix = "idemify:" + d["taxonomy"] + "/"
    t = d["template"]
    if not t.startswith(prefix):
        raise ValueError("taxonomy/template mismatch")
    parts = t[len(prefix):].split("/")
    names = set()
    for part in parts:
        m = SLOT.fullmatch(part)
        if m:
            names.add(m[1])
        elif not SEGMENT.fullmatch(part) or part in (".", ".."):
            raise ValueError("unsupported template segment: " + part)
    if names != set(d["attributes"]):
        raise ValueError("template variables must match attributes")
    if any("normalization" in a for a in d["attributes"].values()):
        raise ValueError("normalization vocabulary not implemented in draft profile")

def identify(d, attrs):
    if not isinstance(attrs, dict) or set(attrs) != set(d["attributes"]):
        raise ValueError("attribute mismatch")
    def encode(m):
        v = attrs[m[1]]
        if not isinstance(v, str) or v in ("", ".", ".."):
            raise ValueError("invalid raw attribute")
        return quote(v, safe="-._~", errors="strict")
    return SLOT.sub(encode, d["template"])

def registry(root):
    schema = json.loads((root / "schemas/resource-definition.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    definitions = {}
    for path in sorted((root / "taxonomies").rglob("*.yaml")):
        d = load(path)
        try:
            validate_definition(d, schema)
            key = (d["taxonomy"], d.get("provider"), d["node"])
            if key in definitions:
                raise ValueError("duplicate definition selector")
            definitions[key] = (path, d)
        except Exception as e:
            raise ValueError(f"{path}: {e}") from e
    if not definitions:
        raise ValueError("no resource definitions found")
    return definitions

def test_vectors(root, definitions):
    base = root.parent
    suites = sorted((base / "conformance/resource-identification").glob("*.json"))
    covered = set()
    count = 0
    by_path = {p.resolve(): d for p,d in definitions.values()}
    for path in suites:
        suite = json.loads(path.read_text())
        target = (base / suite["definition"]).resolve()
        if target not in by_path:
            raise ValueError(f"{path}: unknown definition")
        cases = suite["cases"]
        if not cases or not any("expected" in c for c in cases) or not any(c.get("error") is True for c in cases):
            raise ValueError(f"{path}: positive and negative vectors required")
        covered.add(target)
        for c in cases:
            negative = c.get("error") is True
            if negative == ("expected" in c):
                raise ValueError(f"{path}: exactly one expected result or error required")
            try:
                result = identify(by_path[target], c["attributes"])
            except ValueError:
                if not negative:
                    raise
            else:
                if negative or result != c["expected"]:
                    raise ValueError(f"{path}: vector mismatch: {c}")
            count += 1
    if covered != set(by_path):
        raise ValueError("missing vectors: " + ", ".join(str(p) for p in set(by_path)-covered))
    print(f"{count} vectors across {len(covered)} definitions passed")

def validate_snapshot(root, snapshot):
    schema = json.loads((root / "schemas/registry-snapshot.schema.json").read_text())
    Draft202012Validator(schema).validate(snapshot)
    leaf = json.loads((root / "schemas/resource-definition.schema.json").read_text())
    selectors = set()
    for item in snapshot["definitions"]:
        validate_definition(item, leaf)
        key = (item["taxonomy"], item.get("provider"), item["node"])
        if key in selectors:
            raise ValueError("duplicate selector")
        selectors.add(key)


def snapshot_bytes(root, definitions):
    ordered = [d for _,d in sorted(definitions.values(), key=lambda x:(x[1]["taxonomy"],x[1].get("provider",""),x[1]["node"]))]
    snapshot = {"format":"idemify-registry-0.1","definitions":ordered}
    validate_snapshot(root, snapshot)
    return (json.dumps(snapshot, ensure_ascii=True, sort_keys=True, separators=(",",":"), allow_nan=False)+"\n").encode("utf-8")

def export_snapshot(root, definitions, output):
    data = snapshot_bytes(root, definitions)
    output = output.resolve()
    if output.suffix != ".json" or output.is_relative_to(root / "taxonomies") or output.is_relative_to(root / "schemas"):
        raise ValueError("output must be a JSON file outside source and schema directories")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(tmp, output)
        finally:
            tmp.unlink(missing_ok=True)

def export_vectors(root, definitions, output):
    test_vectors(root, definitions)
    by_path = {p.resolve():d for p,d in definitions.values()}
    output.mkdir(parents=True, exist_ok=True)
    for path in sorted((root.parent / "conformance/resource-identification").glob("*.json")):
        suite = json.loads(path.read_text())
        d = by_path[(root.parent / suite["definition"]).resolve()]
        suite["selector"] = {k:d[k] for k in ("taxonomy","provider","node") if k in d}
        (output / path.name).write_text(json.dumps(suite, sort_keys=True), encoding="utf-8")

def catalog_groups(root, definitions):
    groups = {}
    for (taxonomy, provider, node), (path, _) in sorted(definitions.items(), key=lambda x: (x[0][0], x[0][1] or "", x[0][2])):
        groups.setdefault(taxonomy, {}).setdefault(provider, []).append((node, path.relative_to(root).as_posix()))
    return groups

def catalog_markdown(root, definitions):
    groups = catalog_groups(root, definitions)
    lines = ["# Taxonomy catalog", "", "Generated from the validated registry definitions. Do not edit manually.", "",
             f"{len(definitions)} resource definitions across {len(groups)} taxonomies.", "",
             "Grouping is for discovery only. It implies no resource containment, inheritance or coordination behavior. All definitions are draft.", ""]
    for taxonomy, providers in groups.items():
        lines.extend([f"## {taxonomy}", "", "| Provider | Resource definitions |", "|---|---|"])
        for provider, nodes in providers.items():
            links = ", ".join(f"[{node}]({path})" for node, path in nodes)
            lines.append(f"| {provider or '(provider-independent)'} | {links} |")
        lines.append("")
    return "\n".join(lines) + "\n"

def catalog_tree(root, definitions):
    groups = catalog_groups(root, definitions)
    lines = [f"Idemify registry ({len(definitions)} definitions, {len(groups)} taxonomies)"]
    for taxonomy, providers in groups.items():
        lines.append(taxonomy)
        for provider, nodes in providers.items():
            lines.append(f"  {provider or '(provider-independent)'}")
            for node, _ in nodes:
                lines.append(f"    - {node}")
    return "\n".join(lines)

def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)

def main():
    p = argparse.ArgumentParser(prog="idemify")
    top = p.add_subparsers(dest="group", required=True)
    r = top.add_parser("registry")
    r.add_argument("--root", type=Path, default=Path("registry"))
    sub = r.add_subparsers(dest="command", required=True)
    for name in ("validate", "test", "diff", "contribute"):
        sub.add_parser(name)
    catalog = sub.add_parser("catalog", help="Browse taxonomy and resource definitions")
    mode = catalog.add_mutually_exclusive_group()
    mode.add_argument("--markdown", action="store_true", help="Print generated Markdown catalog")
    mode.add_argument("--check", action="store_true", help="Check registry/CATALOG.md is current")
    e = sub.add_parser("export")
    e.add_argument("--output", type=Path, required=True)
    e.add_argument("--vectors-output", type=Path, help="Optional generated conformance fixture directory")
    c = sub.add_parser("clone")
    c.add_argument("destination")
    c.add_argument("--url", default="https://github.com/emgould/idemify.git")
    c.add_argument("--ref", required=True, help="Git commit, tag or branch")
    n = sub.add_parser("new")
    n.add_argument("taxonomy")
    n.add_argument("node")
    n.add_argument("--provider")
    n.add_argument("--attribute", action="append", required=True)
    a = p.parse_args()
    root = a.root.resolve()
    try:
        if a.command == "clone":
            git("clone", "--", a.url, a.destination)
            git("checkout", "--detach", a.ref, cwd=a.destination)
            git("rev-parse", "HEAD", cwd=a.destination)
        elif a.command == "new":
            if not SLUG.fullmatch(a.taxonomy) or not SLUG.fullmatch(a.node) or (a.provider and not PROVIDER.fullmatch(a.provider)):
                raise ValueError("invalid selector")
            if len(set(a.attribute)) != len(a.attribute) or any(not re.fullmatch(r"[a-z_][a-z0-9_]*", x) for x in a.attribute):
                raise ValueError("invalid or duplicate attribute")
            folder = root / "taxonomies" / a.taxonomy
            if a.provider:
                folder /= a.provider
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (a.node + ".yaml")
            d = {"taxonomy":a.taxonomy,"node":a.node,"description":"TODO: describe authoritative identity","attributes":{x:{"description":"TODO: describe authoritative value"} for x in a.attribute},"template":"idemify:"+"/".join([a.taxonomy]+([a.provider] if a.provider else [])+[a.node]+["{"+x+"}" for x in a.attribute])}
            if a.provider:
                d["provider"] = a.provider
            with path.open("x", encoding="utf-8") as out:
                yaml.safe_dump(d, out, sort_keys=False)
            print(f"Created draft {path}; review template and add vectors before adoption.")
        elif a.command == "diff":
            git("status", "--short", "--", "registry", "conformance/resource-identification", cwd=root.parent)
            git("diff", "HEAD", "--", "registry", "conformance/resource-identification", cwd=root.parent)
        elif a.command == "contribute":
            test_vectors(root, registry(root))
            print("Review git status/diff, remove private data, then open an issue or submit a PR with definitions, vectors and rationale. Nothing uploaded.")
        else:
            definitions = registry(root)
            if a.command == "catalog":
                if a.check:
                    if (root / "CATALOG.md").read_text(encoding="utf-8") != catalog_markdown(root, definitions):
                        raise ValueError("catalog is stale; run idemify registry catalog --markdown > registry/CATALOG.md")
                elif a.markdown:
                    sys.stdout.write(catalog_markdown(root, definitions))
                else:
                    print(catalog_tree(root, definitions))
                return 0
            print(f"{len(definitions)} definitions structurally validated")
            if a.command == "export":
                export_snapshot(root, definitions, a.output)
                if a.vectors_output:
                    export_vectors(root, definitions, a.vectors_output)
                print(f"Exported {a.output}")
            if a.command == "test":
                test_vectors(root, definitions)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
