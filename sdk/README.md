# Experimental Idemify SDKs

[Coordination clients and examples](CPS.md) cover all eight operations of the draft HTTP protocol. Identifier construction remains local and requires no running service.

## Resource identification

Rust, Python, TypeScript and Go independently construct resource identifiers from validated JSON snapshots. No provider-specific logic or YAML runtime dependency. Draft profile only.

From repository root: install the developer CLI with `python -m pip install -e tools/registry`, then `idemify registry export --output registry.json --vectors-output registry-vectors`. Run tests in sdk/python (python -m unittest test_prototype), sdk/go (go test ./...), sdk/rust (cargo test), sdk/typescript (npm install && npm test). All use the same snapshot and generated selector-based shared vectors.

Python: `Registry.load("registry.json").identify("file","google.com","item",{"file_id":"abc"})`. Equivalent native APIs in other SDKs. See [snapshot contract](../registry/SNAPSHOT.md). Full schema validation parity remains pending; use validated snapshots, not untrusted arbitrary JSON. No live provider validation claimed.

## SDK API draft

Each SDK supports loading a snapshot file or parsing in-memory JSON, enumerating selectors and constructing an identifier. Rust: Registry::load / from_json / selectors / identify. Go: LoadRegistry / ParseRegistry / Selectors / Identify (empty provider argument means absent). Python: Registry.load / from_json / selectors / identify. TypeScript: Registry.load / fromJSON / selectors / identify. Enumeration order is not part of the contract.

The SDKs now check definition shape, selector syntax, descriptions, attribute declarations, whole-segment templates, unsupported normalization and generic RFC 3986 URI syntax. Shared negative snapshot fixtures are in conformance/snapshot-validation.json. These checks implement the registry draft and do not validate scheme-specific reference semantics. Strict JSON member and surrogate checks are implemented; full schema parity remains open. No provider-specific logic or new runtime dependency was introduced.

### Definition discovery

Use definition(taxonomy, provider, node) (Go: Definition) to inspect the selected resource's description, required attribute descriptions, template and references before resolving attributes through the host's own tools. Returns a first-class immutable Definition with read-only metadata (Go uses getters and defensive copies). Unknown selectors fail explicitly. No provider API is called by the SDK.

Example:
```python
r = Registry.load("registry.json")
d = r.definition("file", "google.com", "item")
# Host resolves the authoritative attributes described by d.attributes.
key = d.identify({"file_id": "abc"})
```

Strict JSON parsing now rejects duplicate decoded object names, unpaired Unicode surrogates, malformed JSON and excessive nesting (64 levels) using native parsers plus checks. Shared raw JSON fixtures: conformance/snapshot-json.json. All four SDKs follow the [snapshot whitespace rules](../registry/SNAPSHOT.md). The exporter and SDKs share syntax tests for URI references. Rust adds serde (already transitive through serde_json) for duplicate-aware deserialization.

## Local packages and executable examples (0.1.0-alpha.2)

Python: pip install ./sdk/python. Rust: path dependency idemify-ris = { path = "sdk/rust" }. Go: module github.com/emgould/idemify/sdk/go (local replace for development). TypeScript: cd sdk/typescript && npm install && npm pack (private package, no publication). Package names are provisional and availability on public registries is not verified. No snapshot is embedded; callers choose their own snapshot.

After exporting registry.json at the repository root, run from each SDK directory:
- Python: python example.py ../../registry.json
- Rust: cargo run --example identify -- ../../registry.json
- Go: go run ./examples/identify ../../registry.json
- TypeScript: npm run build && node dist/example.js ../../registry.json

Each prints idemify:file/google.com/items/abc. CI checks exact output. Synthetic example, no provider API access. The [alpha workflow](../.github/workflows/check.yml) checks packages on macOS and Linux. Use [GitHub Release assets](../RELEASE.md) when available. Public package registry publication is separate.

## Stable draft error categories

Registry APIs expose native errors with four language-independent codes: io_error (file access), invalid_snapshot (parse or validation), unknown_definition (selector not present), invalid_attributes (construction failed). Error messages are diagnostic, not a compatibility contract. Python RisError.code, TypeScript RisError.code, Go *RisError.Code (errors.As), Rust RisError.code.as_str(). Low-level prototype identify functions are not part of this error contract. No automatic fallback, inference or retry.

The registry convenience method delegates to definition lookup followed by Definition.identify (Go: Identify). Both paths run the same constructor. All shared resource construction vectors exercise both paths. A missing selector returns unknown_definition at lookup; invalid attributes return invalid_attributes at construction. Definitions do not resolve provider attributes or contact a coordination service. Python and TypeScript expose metadata properties; Rust and Go expose getters. Provider absence uses None/null/Option::None/empty string respectively. This is a pre-release API change, not a registry format or specification change.
