#!/usr/bin/env bash
set -eu
for stack in "$@"; do
  case "$stack" in
    mcp|langgraph|crewai) package="$stack" ;;
    microsoft-agent-framework) package=agent-framework-core ;;
    *) echo "Unknown Python example: $stack" >&2; exit 1 ;;
  esac
  envdir="${DEMO_VENVS:-.demo-envs}/$package"
  python -m venv "$envdir"
  "$envdir/bin/python" -m pip install -r "examples/$stack/requirements.txt"
done
