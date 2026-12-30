"""Run selected integrations against a disposable pair of etcd-backed gateways."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from demo import client, cluster
from guard import identity
from idemify_cps import retry_key

EXAMPLES = Path(__file__).resolve().parents[1]
VENVS = Path(os.environ.get("DEMO_VENVS", ".demo-envs")).resolve()
STACKS = (
    "langgraph",
    "crewai",
    "hermes",
    "openclaw",
    "google-workspace-cli",
    "microsoft-agent-framework",
    "n8n",
)


def launch(stack, env):
    if stack == "openclaw":
        cmd = ["node", EXAMPLES / stack / "run.mjs"]
    else:
        package = (
            "agent-framework-core" if stack == "microsoft-agent-framework" else stack
        )
        python = VENVS / package / "bin/python"
        cmd = [
            python if python.exists() else sys.executable,
            EXAMPLES / stack / "run.py",
        ]
    if stack == "google-workspace-cli":
        env = env | {
            k: v
            for k, v in os.environ.items()
            if k.lower() in ("https_proxy", "ssl_cert_file")
        }
    return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, text=True)


def finish(p, expected):
    try:
        out = p.communicate(timeout=65)[0].strip().splitlines()
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        raise
    if p.returncode or not out or out[-1] != expected:
        raise RuntimeError(f"expected {expected}, got {out[-1:]}, exit {p.returncode}")


def exercise(stacks, peers, folder):
    first, second = peers
    common = dict(
        PATH=os.environ["PATH"],
        PYTHONPATH=os.environ["PYTHONPATH"],
        HOME=str(folder),
        DEMO_DIR=str(folder),
        CREWAI_DISABLE_TELEMETRY="true",
        OTEL_SDK_DISABLED="true",
        IDEMIFY_REGISTRY=str(Path("registry.json").resolve()),
    )
    a, b = common | first, common | second
    log = folder / "writes.jsonl"

    def rows():
        return [json.loads(line) for line in log.read_text().splitlines()]

    if "langgraph" in stacks:
        for stack in ("mcp", "langgraph"):
            finish(launch(stack, dict(b, DEMO_BASELINE="1")), "unguarded")
        assert [row["key"] for row in rows()] == [identity("abc")] * 2
        print("Baseline: both unguarded edits reached the same file", flush=True)
        log.unlink()

    # Hold the real stdio tool open across all competing calls.
    holder = launch("mcp", dict(a, DEMO_HOLD="1"))
    try:
        for _ in range(300):
            if (folder / "ready").exists():
                break
            if holder.poll() is not None:
                raise RuntimeError("MCP exited early")
            time.sleep(0.05)
        else:
            raise TimeoutError("MCP startup")
        assert rows() == [{"key": identity("abc"), "name": "MCP budget"}]
        for stack in stacks:
            before = rows()
            if stack == "microsoft-agent-framework":
                # Same local ID on Graph is independent of Google Drive.
                finish(launch(stack, b), "written")
                key = identity("abc", "drive1")
                assert rows() == before + [{"key": key, "name": "Graph budget"}]
                before = rows()
                grant = client(a).acquire(key, 60, retry_key())
                finish(launch(stack, b), "conflict")
                client(a).release(grant, retry_key())
            else:
                finish(launch(stack, b), "conflict")
            assert rows() == before
            print(stack, "conflict, no additional write", flush=True)
    finally:
        (folder / "done").touch()
        finish(holder, "written")

    for stack in stacks:
        before = len(rows())
        finish(launch(stack, b), "written")
        assert len(rows()) == before + 1
        assert rows()[-1]["key"] == identity(
            "abc", "drive1" if stack == "microsoft-agent-framework" else None
        )
        print(stack, "succeeded after release", flush=True)
    assert client(a).inspect(identity("abc"))["records"] == []


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stacks", nargs="*", help=" ".join(STACKS))
    selected = parser.parse_args().stacks or ["langgraph"]
    if not set(selected) <= set(STACKS):
        parser.error("unknown stack")
    with cluster() as gateways, tempfile.TemporaryDirectory() as directory:
        exercise(selected, gateways, Path(directory))
