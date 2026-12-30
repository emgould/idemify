#!/usr/bin/env bash
# Use the upstream source in a disposable virtual environment.
set -euo pipefail
envdir="${DEMO_VENVS:-.demo-envs}/hermes"
"${HERMES_PYTHON:-python3.14}" -m venv "$envdir"
archive="$(mktemp)"
trap 'rm -f "$archive"' EXIT
curl --retry 3 -fsSL https://codeload.github.com/NousResearch/hermes-agent/tar.gz/refs/tags/v1.1.2 -o "$archive"
"$envdir/bin/python" - "$archive" <<'PY'
import hashlib
import sys

with open(sys.argv[1], "rb") as source:
    digest = hashlib.file_digest(source, "sha256").hexdigest()
if digest != "286541abb2def8b508cc7b0e795efe30412b5e907cb4fb608f2a2d6c79ec908e":
    raise SystemExit("unexpected Hermes archive")
PY
mkdir -p "$envdir/source"
tar xzf "$archive" --strip-components=1 -C "$envdir/source"
"$envdir/bin/python" -m pip install -e "$envdir/source"
