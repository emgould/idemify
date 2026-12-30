"""Shared adapter for a single bounded, synchronous file rename."""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from idemify import Registry
from idemify_cps import Client, CpsError, retry_key

registry = Registry.load(os.environ.get("IDEMIFY_REGISTRY", "registry.json"))


def identity(file_id, drive_id=None):
    if drive_id is None:
        return registry.identify("file", "google.com", "item", {"file_id": file_id})
    return registry.identify(
        "file", "microsoft.com", "item", {"drive_id": drive_id, "item_id": file_id}
    )


def guarded(key, write):
    client = Client(*(os.environ[k] for k in ("CPS_URL", "CPS_NAMESPACE", "CPS_TOKEN")))
    attempt = retry_key()
    try:
        grant = client.acquire(key, 120, attempt)
    except CpsError as error:
        if error.status == 409:
            return "conflict"
        raise
    # Stop on an ambiguous result. Never replay the external action automatically.
    expiry = datetime.fromisoformat(
        grant["record"]["expires_at"].replace("Z", "+00:00")
    )
    if (expiry - datetime.now(timezone.utc)).total_seconds() < 60:
        raise TimeoutError("insufficient time to write")
    write()
    client.release(grant, retry_key())
    return "written"


def rename(file_id, name, *, drive_id=None, action=None):
    key = identity(file_id, drive_id)
    folder = Path(os.environ["DEMO_DIR"])

    def write():
        if action is not None:
            action()
        with (folder / "writes.jsonl").open("a", encoding="utf8") as log:
            log.write(json.dumps({"key": key, "name": name}) + "\n")
        if os.environ.get("DEMO_HOLD") == "1":
            # Hold the grant after committing the synthetic edit until peers finish.
            (folder / "ready").touch()
            for _ in range(900):
                if (folder / "done").exists():
                    return
                time.sleep(0.1)
            raise TimeoutError("demo gate")

    if os.environ.get("DEMO_BASELINE") == "1" and action is None:
        write()
        return "unguarded"
    return guarded(key, write)
