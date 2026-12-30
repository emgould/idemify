"""Synchronous draft CPS client. Mutations require a caller-retained retry key."""
from contextlib import contextmanager
import http.client
import json
import re
import secrets
from urllib.parse import urlsplit
from uuid import UUID


def retry_key():
    return secrets.token_hex(32)


class CpsError(Exception):
    def __init__(self, status, data):
        self.status = status
        self.code = data.get("code", "unexpected_response")
        self.survivors = data.get("survivors", [])
        super().__init__(f"CPS HTTP {status}")


class Client:
    def __init__(self, endpoint, namespace, token, timeout=15):
        url = urlsplit(endpoint)
        if (not url.hostname or url.username is not None or url.query or url.fragment
                or url.path not in ("", "/") or not token or str(UUID(namespace)) != namespace):
            raise ValueError("invalid CPS configuration")
        if url.scheme == "https":
            self._transport = http.client.HTTPSConnection
        elif url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1"):
            self._transport = http.client.HTTPConnection
        else:
            raise ValueError("HTTPS required outside loopback")
        self._url, self._token, self._timeout = url, token, timeout
        self._path = f"/v0/namespaces/{namespace}/"

    @contextmanager
    def _send(self, route, body, expected, retry=None, grant=None):
        headers = {"Authorization": "Bearer " + self._token, "Content-Type": "application/json"}
        if route not in ("inspect", "watch"):
            if not re.fullmatch("[a-f0-9]{64}", retry or ""):
                raise ValueError("invalid retry key")
            headers["Idempotency-Key"] = retry
        if grant is not None:
            rid = str(UUID(grant["record"]["record_id"]))
            route = f"records/{rid}/{route}"
            headers["Ownership-Token"] = grant["ownership_token"]
        conn = self._transport(self._url.hostname, self._url.port,
                               timeout=max(45, self._timeout) if route == "watch" else self._timeout)
        try:
            conn.request("POST", self._path + route,
                         json.dumps(body).encode() if body is not None else None, headers)
            with conn.getresponse() as response:
                if response.status != expected:
                    raise CpsError(response.status, json.load(response))
                yield response
        finally:
            conn.close()

    def _call(self, route, body, expected, retry=None, grant=None):
        with self._send(route, body, expected, retry, grant) as response:
            result = None if expected == 204 else json.load(response)
            if expected == 201:
                batch = route == "lock-batches"
                keys = body["keys"] if batch else [body["key"]]
                grants = result["grants"] if batch else [result]
                kind = "activity" if route == "activities" else "exclusive"
                if len(grants) != len(keys):
                    raise ValueError("incomplete grant response")
                for key, item in zip(keys, grants):
                    record = item["record"]
                    if (record["key"] != key or record["kind"] != kind
                            or str(UUID(record["record_id"])) != record["record_id"]
                            or not re.fullmatch("[a-f0-9]{64}", item["ownership_token"])):
                        raise ValueError("invalid grant response")
            return result

    def acquire(self, key, ttl_seconds, retry, payload=None):
        return self._call("locks", dict(key=key, ttl_seconds=ttl_seconds, payload=payload), 201, retry)

    def acquire_many(self, keys, ttl_seconds, retry, payload=None):
        body = dict(keys=keys, ttl_seconds=ttl_seconds, payload=payload)
        return self._call("lock-batches", body, 201, retry)["grants"]

    def declare(self, key, ttl_seconds, retry, payload=None):
        return self._call("activities", dict(key=key, ttl_seconds=ttl_seconds, payload=payload), 201, retry)

    def renew(self, grant, ttl_seconds, retry):
        return self._call("renew", dict(ttl_seconds=ttl_seconds), 200, retry, grant)

    def update(self, grant, payload, retry):
        return self._call("payload", dict(payload=payload), 200, retry, grant)

    def release(self, grant, retry):
        self._call("release", None, 204, retry, grant)

    def inspect(self, key):
        return self._call("inspect", dict(key=key), 200)

    @contextmanager
    def watch(self, key):
        with self._send("watch", dict(key=key), 200) as response:
            if response.headers.get_content_type() != "text/event-stream":
                raise ValueError("expected SSE")
            yield _snapshots(response)


def _snapshots(response):
    event, data = b"", []
    for raw in response:
        line = raw.rstrip(b"\r\n")
        if line.startswith(b"event:"):
            event = line[6:].strip()
        elif line.startswith(b"data:"):
            data.append(line[5:].lstrip())
        elif not line:
            if event == b"snapshot":
                yield json.loads(b"\n".join(data))
            event, data = b"", []
    raise EOFError("watch disconnected")
