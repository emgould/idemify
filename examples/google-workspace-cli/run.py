"""Run the community gws CLI against synthetic input, always in dry-run mode."""

import json
import os
import subprocess
import tempfile

from guard import rename


def preview(file_id, name):
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(
            [
                "gws",
                "drive",
                "files",
                "update",
                "--params",
                json.dumps({"fileId": file_id}),
                "--json",
                json.dumps({"name": name}),
                "--dry-run",
            ],
            env={
                "HOME": home,
                "PATH": os.environ["PATH"],
                **{
                    k: v
                    for k, v in os.environ.items()
                    if k.lower() in ("https_proxy", "ssl_cert_file")
                },
            },
            capture_output=True,
            check=True,
            timeout=25,
        )
    request = json.loads(result.stdout)
    if (
        request.get("dry_run") is not True
        or request["method"] != "PATCH"
        or not request["url"].endswith("/files/" + file_id)
        or request["body"] != {"name": name}
    ):
        raise RuntimeError("unexpected gws preview")


if __name__ == "__main__":
    print(rename("abc", "CLI budget", action=lambda: preview("abc", "CLI budget")))
