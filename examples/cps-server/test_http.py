"""Exercise the compiled server over real localhost sockets. Python 3.10+."""
import concurrent.futures
import http.client
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid

NS, OTHER = str(uuid.uuid4()), str(uuid.uuid4())
TOKEN, SECOND = secrets.token_hex(32), secrets.token_hex(32)
KEY = "idemify:file/google.com/items/abc"


def create(key=KEY, ttl=None):
    return {"key": key, "ttl_seconds": ttl, "payload": None}


def record_path(grant, op):
    return f"records/{grant['record']['record_id']}/{op}"


class Server(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "cps.db")
        self.start()

    def start(self):
        env = dict(os.environ, CPS_DB=self.path, CPS_BIND="127.0.0.1:0",
                   CPS_NAMESPACES=json.dumps({NS: TOKEN, OTHER: SECOND}))
        self.server = subprocess.Popen([os.getenv("CPS_BINARY", "target/debug/idemify-cps-example")],
                                       env=env, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, self.server)
        line = self.server.stdout.readline()
        self.assertTrue(line.startswith("Listening on "), line)
        self.port = int(line.rsplit(":", 1)[1])

    @staticmethod
    def stop(proc):
        proc.kill()
        proc.wait(timeout=5)
        proc.stdout.close()

    def call(self, op, data=None, *, status=201, retry=None, owner=None, ns=NS, auth=TOKEN):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=6)
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = "Bearer " + auth
        if op not in ("inspect", "watch"):
            headers["Idempotency-Key"] = retry or secrets.token_hex(32)
        if owner:
            headers["Ownership-Token"] = owner["ownership_token"]
        body = data if data is None or isinstance(data, bytes) else json.dumps(data)
        conn.request("POST", f"/v0/namespaces/{ns}/{op}", body, headers)
        response = conn.getresponse()
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        if op == "watch" and response.status == 200:
            self.addCleanup(conn.close)
            self.addCleanup(response.close)
            self.assertIn("text/event-stream", response.getheader("Content-Type"))
            return response
        raw = response.read()
        conn.close()
        if status is None:
            return response.status
        self.assertEqual(response.status, status, raw[:100])
        return json.loads(raw) if raw else None

    def inspect(self, key=KEY, **kwargs):
        result = self.call("inspect", {"key": key}, status=200, **kwargs)
        for record in result["records"]:
            self.assertNotIn("ownership_token", record)
        return result

    def test_demo(self):
        env = dict(os.environ, CPS_NAMESPACE=NS, CPS_TOKEN=TOKEN, CPS_DEMO_PORT=str(self.port))
        subprocess.run([sys.executable, "demo.py"], env=env, check=True, timeout=10)
        self.assertEqual(self.inspect()["records"], [])

    def test_same_request_in_parallel(self):
        retry = secrets.token_hex(32)
        def repeat(_):
            return self.call("activities", create(), retry=retry)
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            replies = list(pool.map(repeat, range(8)))
        self.assertTrue(all(reply == replies[0] for reply in replies))
        self.assertEqual(len(self.inspect()["records"]), 1)

    def test_contention_and_namespace(self):
        start = threading.Barrier(16)
        def compete(_):
            start.wait(timeout=5)
            return self.call("locks", create(), status=None)
        with concurrent.futures.ThreadPoolExecutor(16) as pool:
            self.assertCountEqual(pool.map(compete, range(16)), [201] + [409]*15)
        self.call("locks", create(), ns=OTHER, auth=SECOND)
        self.call("inspect", {"key": KEY}, ns=OTHER, status=403)
        self.call("locks", create(), auth=None, status=401)
        self.call("activities", create())
        self.call("activities", create())
        self.assertEqual(len(self.inspect()["records"]), 3)
        self.assertEqual(len(self.inspect(ns=OTHER, auth=SECOND)["records"]), 1)

    def test_replay_and_restart(self):
        retry = secrets.token_hex(32)
        grant = self.call("locks", create(), retry=retry)
        activity = self.call("activities", create())
        conflict = secrets.token_hex(32)
        self.call("locks", create(), retry=conflict, status=409)
        revision = self.inspect()["revision"]
        self.stop(self.server)
        self.start()
        self.assertEqual(self.inspect()["revision"], revision)
        self.assertEqual(len(self.inspect()["records"]), 2)
        self.assertEqual(self.call("locks", dict(reversed(list(create().items()))), retry=retry), grant)
        self.call("locks", create("different"), retry=retry, status=422)
        self.call("activities", create(), retry=retry, status=422)
        self.call(record_path(grant, "release"), owner=activity, status=403)
        release_key = secrets.token_hex(32)
        for _ in range(2):
            self.call(record_path(grant, "release"), owner=grant, status=204, retry=release_key)
        self.call("locks", create(), retry=conflict, status=409)
        self.call("locks", create(), retry=retry, status=410)
        self.call("locks", create())
        self.assertEqual(len(self.inspect()["records"]), 2)

    def test_batch_recovery(self):
        self.call("locks", create())
        data = dict(keys=["first", KEY], ttl_seconds=None, payload=None)
        self.call("lock-batches", data, status=409)
        self.assertEqual(self.inspect("first")["records"], [])
        data["keys"] = ["first", "second"]
        retry = secrets.token_hex(32)
        a, b = self.call("lock-batches", data, retry=retry)["grants"]
        self.assertEqual([a["record"]["key"], b["record"]["key"]], data["keys"])
        self.call(record_path(a, "release"), owner=a, status=204)
        self.call("locks", create("first"))
        receipt = self.call("lock-batches", data, retry=retry, status=410)
        self.assertEqual(receipt, {"code": "replay_expired", "survivors": [b]})
        self.call(record_path(b, "release"), owner=b, status=204)

    def test_watch_and_expiry(self):
        stream = self.call("watch", {"key": KEY})
        def event():
            self.assertEqual(stream.readline().strip(), b"event: snapshot")
            data = json.loads(stream.readline().removeprefix(b"data: "))
            self.assertEqual(stream.readline().strip(), b"")
            self.assertNotIn("ownership_token", json.dumps(data))
            return data
        self.assertEqual(event()["records"], [])
        grant = self.call("locks", create())
        first = event()
        self.assertEqual(first["records"], [grant["record"]])
        self.call(record_path(grant, "payload"), {"payload": "working"}, owner=grant, status=200)
        self.assertEqual(event()["records"][0]["payload"], "working")
        self.call(record_path(grant, "renew"), {"ttl_seconds": 1}, owner=grant, status=200)
        self.assertIsNotNone(event()["records"][0]["expires_at"])
        expired = event()
        self.assertEqual(expired["records"], [])
        self.assertGreater(expired["revision"], first["revision"])
        successor = self.call("locks", create())
        self.call(record_path(grant, "release"), owner=grant, status=404)
        self.call(record_path(successor, "release"), owner=grant, status=403)
        self.assertEqual(self.inspect()["records"], [successor["record"]])

    def test_invalid_inputs_do_not_mutate(self):
        self.call("locks", b"invalid", auth=SECOND, status=403)
        self.call("inspect", [KEY], status=400)
        self.call("inspect", b'{"key":"x"} {}', status=400)
        self.call("lock-batches", dict(keys=list(map(str, range(65))), ttl_seconds=None, payload=None), status=400)
        for data in [dict(create(), payload={}), create(ttl="1"), [KEY, None, None],
                     create(ttl=0), create(ttl=86401), create(""), create("x"*2049),
                     dict(create(), extra=True), dict(create(), payload="x"*4097),
                     {"key": KEY, "payload": None}, {"key": KEY, "ttl_seconds": 1},
                     b'{"key":"a","key":"b","ttl_seconds":null,"payload":null}']:
            self.call("locks", data, status=400)
        self.call("lock-batches", dict(keys=["x","x"], ttl_seconds=None, payload=None), status=400)
        self.assertEqual(self.inspect()["revision"], 0)


if __name__ == "__main__":
    unittest.main()
