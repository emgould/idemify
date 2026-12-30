# Idemify developer alpha

This preview includes the registry, validation schemas, shared fixtures and four SDKs. The protocols and package names can change. Use synthetic resources to evaluate coordination. Live provider identity validation is incomplete, and the single-authority example has no distributed failover or production certification.

## Start from a GitHub Release

Download all attached files from one reviewed prerelease into an empty directory. Get the expected tag and full commit SHA from the reviewed source revision. For releases after `v0.1.0-alpha.1`, verify the signed checksum list with a current GitHub CLI before installing anything. Replace the two placeholders below with those independently reviewed values.

```sh
tag='<release tag>'
commit='<full commit SHA>'
gh attestation verify SHA256SUMS --repo emgould/idemify \
  --bundle provenance.sigstore.json --deny-self-hosted-runners \
  --signer-workflow emgould/idemify/.github/workflows/check.yml \
  --source-ref "refs/tags/$tag" --source-digest "$commit"
```

Stop if the bundle is missing or verification fails. The first preview, `v0.1.0-alpha.1`, predates signing. For that version, verify the checksum list independently.

Run `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Linux. Check VERSION and COMMIT against the reviewed tag and commit. Only install files listed in the verified manifest, and stop on any mismatch.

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
