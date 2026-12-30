"""One real server, one namespace, four independent clients."""
import os
import subprocess
import secrets
import tempfile
import uuid
from pathlib import Path

from idemify_cps import Client, CpsError, retry_key

ROOT = Path(__file__).resolve().parents[2]
KEY = "idemify:file/google.com/items/abc"


def exercise(client):
    retry = retry_key()
    lock = client.acquire(KEY, None, retry)
    assert client.acquire(KEY, None, retry) == lock
    try:
        client.acquire(KEY, 30, retry)
    except CpsError as e:
        assert e.status == 422
    else:
        raise AssertionError("retry mismatch was accepted")
    with client.watch(KEY) as events:
        assert next(events)["records"] == [lock["record"]]
        activity = client.declare(KEY, 60, retry_key())
        assert len(next(events)["records"]) == 2
        assert client.update(activity, "reviewing", retry_key())["payload"] == "reviewing"
        assert client.renew(activity, 30, retry_key())["expires_at"]
        client.release(activity, retry_key())
    keys = ["one", "two"]
    batch_retry = retry_key()
    a, b = client.acquire_many(keys, 30, batch_retry)
    client.release(a, retry_key())
    try:
        client.acquire_many(keys, 30, batch_retry)
    except CpsError as e:
        assert e.status == 410 and e.survivors == [b]
        client.release(e.survivors[0], retry_key())
    else:
        raise AssertionError("partial recovery was reported as success")
    return lock


def run(db):
    namespace, token = str(uuid.uuid4()), secrets.token_hex(32)
    env = dict(os.environ, CPS_NAMESPACES='{"%s":"%s"}' % (namespace, token),
               CPS_DB=str(db), CPS_BIND="127.0.0.1:0")
    server = subprocess.Popen([ROOT / "examples/cps-server/target/debug/idemify-cps-example"],
                              env=env, stdout=subprocess.PIPE, text=True)
    try:
        endpoint = "http://" + server.stdout.readline().strip().split()[-1]
        client = Client(endpoint, namespace, token)
        lock = exercise(client)
        env = dict(os.environ, IDEMIFY_INTEROP="1", CPS_URL=endpoint, CPS_NAMESPACE=namespace, CPS_TOKEN=token, CPS_KEY=KEY)
        for command, cwd in [
            (["node", "conformance/cps/typescript.mjs"], ROOT),
            (["go", "test", "-count=1", "-v", "./cps"], ROOT / "sdk/go"),
            (["target/debug/examples/interop"], ROOT / "sdk/rust/cps"),
        ]:
            subprocess.run(command, cwd=cwd, env=env, check=True, timeout=90)
            assert client.inspect(KEY)["records"] == [lock["record"]]
            print(command[0], "respected the Python lock and released its activity")
        client.release(lock, retry_key())
        assert not client.inspect(KEY)["records"]
    finally:
        server.kill()
        server.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp) / "cps.db")
