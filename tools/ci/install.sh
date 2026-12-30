#!/usr/bin/env bash
# Run from the checkout root. Build first-party packages from this commit
# with only the pinned build tools, then install the local wheels offline.
set -euo pipefail
wheels=$(mktemp -d)
trap 'rm -rf "$wheels"' EXIT
locks=(-r tools/ci/requirements-build.txt)
projects=()
for component in "$@"; do
  case "$component" in
    registry) projects+=(tools/registry); locks+=(-r tools/ci/requirements-registry.txt) ;;
    sdk) projects+=(sdk/python) ;;
    pages|phanify) locks+=(-r "tools/ci/requirements-$component.txt") ;;
    *) echo "Unknown component: $component" >&2; exit 1 ;;
  esac
done
python -m pip install --only-binary=:all: --require-hashes "${locks[@]}"
python -m pip wheel --no-index --no-build-isolation --no-deps -w "$wheels" "${projects[@]}"
python -m pip install --no-index --no-deps --force-reinstall "$wheels"/*.whl
python -m pip check
