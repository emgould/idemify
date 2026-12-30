# CI dependencies

The Python 3.12 jobs install pinned wheels with pip hash verification. Local
projects are built from the checkout without fetching build requirements.
Regenerate the locks from the repository root with uv and review the diff.
Regenerate registry and Phanify together because their dependencies overlap.

```bash
lock() {
  uv pip compile --python-version 3.12 --generate-hashes --no-header "$2" -o "tools/ci/requirements-$1.txt"
}
lock build tools/ci/build.in
lock registry tools/registry/pyproject.toml
lock pages tools/ci/pages.in
lock phanify examples/phanify/requirements.txt
```

Check the full set in a fresh Python 3.12 virtual environment with
`bash tools/ci/install.sh sdk registry pages phanify`. Before running
`tools/release/package.sh`, use `bash tools/ci/install.sh registry`.

The gws lock covers the npm installer. The demo runs the upstream binary
installer separately. Third-party agent demos use their own environments.
