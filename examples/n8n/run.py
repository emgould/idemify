"""Import and execute the workflow in an isolated n8n profile."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from threading import Thread

from bridge import Handler, ThreadingHTTPServer


def run():
    with (
        tempfile.TemporaryDirectory() as home,
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server,
    ):
        outcome = []

        class Capture(Handler):
            def send_response(self, code, message=None):
                if code == 200:
                    outcome.append(code)
                super().send_response(code, message)

        server.RequestHandlerClass = Capture
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            workflow = json.loads(Path(__file__).with_name("workflow.json").read_text())
            params = workflow["nodes"][1]["parameters"]
            params["url"] = params["url"].replace(":8787", f":{server.server_port}")
            source = Path(home) / "workflow.json"
            source.write_text(json.dumps(workflow))
            env = dict(
                PATH=os.environ["PATH"],
                HOME=home,
                N8N_USER_FOLDER=home,
                N8N_DIAGNOSTICS_ENABLED="false",
                N8N_VERSION_NOTIFICATIONS_ENABLED="false",
                N8N_TEMPLATES_ENABLED="false",
                N8N_PERSONALIZATION_ENABLED="false",
            )
            subprocess.run(
                ["n8n", "import:workflow", f"--input={source}"],
                env=env,
                check=True,
                stdout=subprocess.DEVNULL,
                timeout=30,
            )
            result = subprocess.run(
                ["n8n", "execute", "--id=IdemifyLocalDemo", "--rawOutput"],
                env=env,
                check=True,
                stdout=subprocess.PIPE,
                text=True,
                timeout=30,
            )
            if outcome != [200]:
                raise RuntimeError("expected exactly one HTTP action")
            for value in ("written", "conflict"):
                if f'"outcome": "{value}"' in result.stdout:
                    return value
            raise ValueError("missing workflow output")
        finally:
            server.shutdown()


if __name__ == "__main__":
    print(run())
