"""Two independent clients contend for the same synthetic Google Drive item."""
import json
import os
import secrets
import urllib.error
import urllib.request
import uuid

namespace = str(uuid.UUID(os.environ["CPS_NAMESPACE"]))
port = int(os.environ.get("CPS_DEMO_PORT", "8080"))
base = f"http://127.0.0.1:{port}/v0/namespaces/{namespace}/"
key = "idemify:file/google.com/items/abc"


def post(route, expected, body=None, owner=None):
    headers = {"Authorization": "Bearer " + os.environ["CPS_TOKEN"],
               "Content-Type": "application/json"}
    if route != "inspect":
        headers["Idempotency-Key"] = secrets.token_hex(32)
    if owner:
        headers["Ownership-Token"] = owner
    data = json.dumps(body).encode() if body is not None else b""
    req = urllib.request.Request(base + route, data, headers)
    try:
        response = urllib.request.urlopen(req, timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        if response.status != expected:
            raise RuntimeError(f"{route} returned {response.status}, expected {expected}")
        raw = response.read()
        return json.loads(raw) if raw else None


def release(grant):
    rid = grant["record"]["record_id"]
    post(f"records/{rid}/release", 204, owner=grant["ownership_token"])


if __name__ == "__main__":
    request = {"key": key, "ttl_seconds": 30, "payload": None}
    first = post("locks", 201, request)
    print("A acquired", key)
    try:
        post("locks", 409, request)
        print("B received 409 and stopped its write.")
        activity = post("activities", 201, dict(request, payload="B is reviewing"))
        try:
            snapshot = post("inspect", 200, {"key": key})
            print("Visible records:", sorted(r["kind"] for r in snapshot["records"]))
        finally:
            release(activity)
    finally:
        release(first)
    second = post("locks", 201, request)
    print("B acquired the same key after A released it.")
    release(second)
