"""Discover and dispatch a real Hermes plugin without a model or user profile."""

import json
import os
import shutil
import tempfile
from pathlib import Path


def run():
    with tempfile.TemporaryDirectory() as home:
        os.environ["HERMES_HOME"] = home
        root = Path(home)
        shutil.copytree(
            Path(__file__).with_name("idemify-demo"), root / "plugins/idemify-demo"
        )
        (root / "config.yaml").write_text("plugins:\n  enabled: [idemify-demo]\n")

        from hermes_cli.plugins import discover_plugins
        from tools.registry import registry

        discover_plugins()
        if registry.get_entry("idemify_rename") is None:
            raise RuntimeError("Hermes did not discover idemify_rename")
        result = registry.dispatch(
            "idemify_rename", {"file_id": "abc", "name": "Hermes budget"}
        )
        data = json.loads(result) if isinstance(result, str) else result
        if data.get("outcome") not in ("conflict", "written"):
            raise RuntimeError("Hermes tool failed")
        return data["outcome"]


if __name__ == "__main__":
    print(run())
