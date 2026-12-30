# Idemify developer alpha

This preview includes the registry, validation schemas, shared fixtures and four SDKs. The protocols and package names can change. Use synthetic resources to evaluate coordination. Live provider identity validation is incomplete, and the single-authority example has no distributed failover or production certification.

## Start from a GitHub Release

Download **all assets** from the same reviewed prerelease into an empty directory. Check VERSION and COMMIT against the chosen tag. Run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. A checksum detects changed files. Verify the source of the checksum list separately.

Install the Python wheel in a virtual environment and load the local snapshot:

```sh
python -m pip install ./idemify_ris-*.whl
python - <<'PY'
from idemify import Registry
files = Registry.load("registry.json").definition("file", "google.com", "item")
print(files.identify({"file_id": "abc"}))
PY
```

Expected output is `idemify:file/google.com/items/abc`. This runs offline and needs no account or server.

| Asset | Use |
|---|---|
| registry.json, schemas and registry-vectors archive | Pin the same snapshot for all participants. Its internal format version is independent of the release tag. |
| Python wheel | Includes idemify and idemify_cps. Python spells alpha.1 as a1. |
| npm .tgz | Install with `npm install ./idemify-ris-*.tgz`. Import @idemify/ris or @idemify/ris/cps. |
| Go .tar.gz | Extract and use a local replace for github.com/emgould/idemify/sdk/go pointing to the extracted go directory. |
| Rust .crate files | Extract each as a gzip tar archive and use local Cargo path dependencies for idemify-ris and idemify-cps. |

To run integrations, download the matching source archive in addition to the SDK bundle. The source includes the registry CLI, SQLite server, etcd lock example, cross-framework demos, coding sandbox and Phanify MCP adapter. Start with examples/cross-framework/README.md from the source root. The etcd demo uses two gateways and one member. It covers finite exclusive locks, inspection and release. The Phanify example defaults to preview and coordinates only its own handoffs. No public package registry is required. All first-party code, specifications and registry definitions are MIT licensed. See LICENSE.
