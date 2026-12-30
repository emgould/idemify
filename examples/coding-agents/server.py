"""One stdio process per editor. Only the disposable fixture can be edited."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from mcp.server.fastmcp import FastMCP

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sdk/python"))
from idemify import Registry
from idemify_cps import Client, CpsError, retry_key

server = FastMCP("Idemify coding sandbox")
folder = Path(sys.argv[1])
peer = json.loads((folder / "gateway.json").read_text())
client = Client(peer["CPS_URL"], peer["CPS_NAMESPACE"], peer["CPS_TOKEN"])
source = folder.parent / "greeting.py"
key = Registry.load(str(ROOT / "registry.json")).identify(
    "source-control", "github.com", "repository", {"repository_id": "123456"}
)
mutex = Lock()
grant = None
original = None


def current():
    if grant is None:
        return False
    record = grant["record"]
    expiry = datetime.fromisoformat(record["expires_at"].replace("Z", "+00:00"))
    return (expiry - datetime.now(timezone.utc)).total_seconds() > 3 and any(
        row["record_id"] == record["record_id"]
        for row in client.inspect(key)["records"]
    )


@server.tool()
def begin_edit() -> dict:
    """Reserve the demo repository for 120 seconds and read greeting.py."""
    global grant, original
    with mutex:
        if current():
            return {"status": "already_held", "source": original}
        grant = None
        try:
            grant = client.acquire(key, 120, retry_key())
        except CpsError as exc:
            if exc.status == 409:
                return {"status": "conflict"}
            raise
        original = source.read_text()
        return {"status": "reserved", "source": original}


@server.tool()
def finish_edit(replacement: str | None = None) -> dict:
    """Save the entire demo file and release. Omit replacement to cancel."""
    global grant
    with mutex:
        if not current():
            grant = None
            return {"status": "no_current_grant"}
        status = "cancelled"
        if replacement is not None:
            if len(replacement) > 4096:
                return {"status": "too_large"}
            if source.read_text() != original:
                status = "changed"
            else:
                stage = folder / "next.py"
                stage.write_text(replacement)
                stage.replace(source)
                status = "saved"
        previous, grant = grant, None
        client.release(previous, retry_key())
        return {"status": status}


if __name__ == "__main__":
    server.run(transport="stdio")
