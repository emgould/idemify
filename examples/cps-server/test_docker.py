"""Confirm that two independent containers see the same durable lock."""
import json
import os
import secrets
import subprocess
import time
import urllib.error
import urllib.request
import uuid

namespace = str(uuid.uuid4())
secret = secrets.token_hex(32)
env = dict(os.environ, CPS_NAMESPACES=json.dumps({namespace: secret}))
volume = "cps-" + namespace
url = f"http://127.0.0.1:18080/v0/namespaces/{namespace}/locks"


def docker(*args):
    return subprocess.check_output(["docker", *args], env=env, text=True).strip()


def acquire():
    cid = docker("run", "-d", "-e", "CPS_NAMESPACES",
                 "-v", volume + ":/data", "-p", "127.0.0.1:18080:8080", "idemify-cps")
    try:
        request = urllib.request.Request(url, b'{"key":"demo","ttl_seconds":null,"payload":null}',
                                         {"Authorization": "Bearer " + secret,
                                          "Content-Type": "application/json",
                                          "Idempotency-Key": secrets.token_hex(32)})
        for _ in range(50):
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    return response.status
            except urllib.error.HTTPError as exc:
                return exc.code
            except (urllib.error.URLError, ConnectionResetError):
                time.sleep(0.1)
        raise RuntimeError("Container did not respond")
    finally:
        # Wait for removal so the volume is detached before reuse or cleanup.
        docker("rm", "-f", cid)


if __name__ == "__main__":
    docker("volume", "create", volume)
    try:
        assert acquire() == 201
        assert acquire() == 409
        print("A replacement container respected the existing lock.")
    finally:
        docker("volume", "rm", volume)
