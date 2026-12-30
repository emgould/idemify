import unittest
from pathlib import Path
from registry_cli import registry, test_vectors, identify, load, snapshot_bytes, export_snapshot
import tempfile

class RegistryTests(unittest.TestCase):
    def test_registry(self):
        root = Path(__file__).resolve().parents[2] / "registry"
        test_vectors(root, registry(root))
    def test_unsafe_yaml(self):
        for value in ["a: x\na: y", "a: &x y\nb: *x", "a: !!str x", "<<: x"]:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "bad.yaml"
                p.write_text(value)
                with self.assertRaises(ValueError):
                    load(p)
    def test_encoding(self):
        self.assertEqual(identify({"attributes":{"id":{}},"template":"idemify:test/{id}"},{"id":"%/é"}),"idemify:test/%25%2F%C3%A9")

    def test_snapshot(self):
        import json
        root = Path(__file__).resolve().parents[2] / "registry"
        defs = registry(root)
        data = snapshot_bytes(root, defs)
        self.assertEqual(data, snapshot_bytes(root, dict(reversed(list(defs.items())))))
        snapshot = json.loads(data)
        self.assertEqual({(d["taxonomy"],d.get("provider"),d["node"]):d for d in snapshot["definitions"]}, {k:d for k,(_,d) in defs.items()})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "registry.json"
            export_snapshot(root, defs, p)
            self.assertEqual(p.read_bytes(), data)

    def test_catalog(self):
        from registry_cli import catalog_markdown, catalog_tree
        root = Path(__file__).resolve().parents[2] / "registry"
        defs = registry(root)
        markdown = catalog_markdown(root, defs)
        self.assertEqual(markdown, (root / "CATALOG.md").read_text())
        self.assertEqual(markdown, catalog_markdown(root, dict(reversed(list(defs.items())))))
        for (_, _, node), (path, _) in defs.items():
            self.assertIn(f"[{node}]({path.relative_to(root).as_posix()})", markdown)
        self.assertIn(f"{len(defs)} definitions", catalog_tree(root, defs))
