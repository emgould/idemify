# Registry CLI (developer preview)

From a checkout, install with `python -m pip install -e tools/registry`. Run commands from the checkout root (or pass `registry --root PATH` before the subcommand).

```sh
idemify registry validate
idemify registry test
idemify registry new document example --provider example.com --attribute document_id
idemify registry diff
idemify registry contribute
idemify registry clone my-copy --ref COMMIT_OR_TAG
```

Clone downloads the repository, checks out the selected ref and prints its resolved commit. Use an exact commit for reproducibility. New creates a non-overwriting draft; review the template and replace TODO descriptions. Diff compares tracked files against HEAD and lists untracked files; compare against an upstream ref using ordinary Git. Contribute runs checks and prints the manual issue/PR workflow, never uploads. The repository is private until release.

The CLI validates standalone leaves using JSON Schema plus cross-field checks and runs shared JSON vectors. YAML uses a restricted string-only scalar subset; no tags, aliases, merge keys or duplicate keys. The schema and encoding profile are draft, not released standards. Normalization is rejected until a vocabulary is implemented. Structural checks and synthetic vectors do not prove provider identity. The four SDKs still have limited loaders and their original shared prototype suite; full cross-language registry coverage remains pending.

[ADR-028](../../decisions/ADR-028.md) implementation: conventional YAML sources, offline `idemify registry export --output registry.json`, JSON snapshot SDK loaders and shared CI artifact are implemented in draft. To run SDK conformance locally, export with `--vectors-output registry-vectors` as well. See [snapshot contract](../../registry/SNAPSHOT.md). Strict SDK validation parity and permanent release publishing remain pending.

## Browse the taxonomy

`idemify registry catalog` prints a grouped tree from validated definitions, including private additions. `idemify registry catalog --markdown > registry/CATALOG.md` regenerates the linked GitHub catalog. `idemify registry catalog --check` checks freshness in CI. The grouping is purely for discovery, not a semantic hierarchy.
