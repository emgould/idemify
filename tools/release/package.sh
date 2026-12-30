#!/usr/bin/env bash
# Build from tracked files only. Nothing here creates a tag or publishes a package.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
root=$PWD
out="$root/dist"
mkdir "$out"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
commit=$(git rev-parse HEAD)
git archive "$commit" sdk registry tools/registry conformance/resource-identification LICENSE VERSION RELEASE.md CHANGELOG.md | tar -x -C "$stage"
cd "$stage"
version=$(cat VERSION)
if [[ ${GITHUB_REF:-} == refs/tags/v* ]]; then
  test "$version" = "$GITHUB_REF_NAME"
fi
python - <<'PY'
import json, re, tomllib
from pathlib import Path
v = Path('VERSION').read_text().strip().removeprefix('v')
if not re.fullmatch(r'0\.\d+\.\d+-alpha\.\d+', v):
    raise SystemExit('Expected an alpha release version')
versions = [json.loads(Path('sdk/typescript/package.json').read_text())['version']]
for name in ['sdk/rust', 'sdk/rust/cps']:
    versions.append(tomllib.loads(Path(name, 'Cargo.toml').read_text())['package']['version'])
py = tomllib.loads(Path('sdk/python/pyproject.toml').read_text())['project']['version']
if any(item != v for item in versions) or py != v.replace('-alpha.', 'a'):
    raise SystemExit('SDK version mismatch')
PY
cp VERSION LICENSE RELEASE.md "$out/"
# Only include the section for this exact version in the GitHub draft.
awk -v version="$version" '
  /^## / { include = ($0 == "## " version); next }
  include { print }
' CHANGELOG.md > "$out/RELEASE-NOTES.md"
grep -q '[^[:space:]]' "$out/RELEASE-NOTES.md" || {
  echo "Missing release notes for $version" >&2
  exit 1
}
printf '%s\n' "$commit" > "$out/COMMIT"
# Resolve definitions, vectors, schemas and CLI from the same archive as the SDKs.
python tools/registry/registry_cli.py registry validate
python tools/registry/registry_cli.py registry test
python tools/registry/registry_cli.py registry export --output "$out/registry.json" --vectors-output "$stage/registry-vectors"
python tools/registry/registry_cli.py registry export --output "$stage/recheck.json"
cmp "$out/registry.json" "$stage/recheck.json"
cp registry/schemas/*.json "$out/"
cd "$stage"
tar czf "$out/registry-vectors-$version.tar.gz" registry-vectors
for package in python typescript go rust rust/cps; do
  cp LICENSE "sdk/$package/"
done
python -m pip wheel --no-index --no-build-isolation --no-deps ./sdk/python -w "$out"
python -m pip install --no-index --no-deps --force-reinstall "$out"/*.whl
PYTHONPATH='' python -c 'from idemify import Registry; from idemify_cps import Client'
expected='idemify:file/google.com/items/abc'
test "$(python -I sdk/python/example.py "$out/registry.json")" = "$expected"
(
  cd sdk/typescript
  npm ci --ignore-scripts
  npm pack --pack-destination "$out"
)
mkdir consumer
(
  cd consumer
  npm install --offline --ignore-scripts --no-save --no-audit "$out"/*.tgz
  node --input-type=module - "$out/registry.json" <<'JS'
import { Registry } from '@idemify/ris';
import { Client } from '@idemify/ris/cps';
import assert from 'node:assert/strict';
assert.equal(typeof Client, 'function');
const r = Registry.load(process.argv[2]);
assert.equal(r.identify('file','google.com','item',{file_id:'abc'}), 'idemify:file/google.com/items/abc');
JS
)
tar czf "$out/idemify-go-$version.tar.gz" -C sdk go
mkdir go-consumer
tar xzf "$out/idemify-go-$version.tar.gz" -C go-consumer
(
  cd go-consumer/go
  go build ./...
  test "$(go run ./examples/identify "$out/registry.json")" = "$expected"
)
# Keep separate target directories so the RIS archive cannot absorb CPS build output.
for crate in rust rust/cps; do
  (
    cd "sdk/$crate"
    export CARGO_TARGET_DIR="$stage/build-${crate##*/}"
    cargo package --allow-dirty
    cp "$CARGO_TARGET_DIR"/package/*.crate "$out/"
  )
done
cd "$out"
python - <<'PY'
import hashlib
from pathlib import Path
files = sorted(Path('.').iterdir())
with open('SHA256SUMS','w') as index:
    for path in files:
        index.write(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")
PY
shasum -a 256 -c SHA256SUMS
