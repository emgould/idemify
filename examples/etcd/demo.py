"""Start one disposable etcd and two independent HTTP gateways on loopback."""

import os
import socket
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Barrier

from idemify_cps import Client, CpsError, retry_key


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def client(env):
    return Client(env["CPS_URL"], env["CPS_NAMESPACE"], env["CPS_TOKEN"])


@contextmanager
def cluster():
    with tempfile.TemporaryDirectory() as directory:
        processes = []
        try:
            ports = set()
            while len(ports) < 4:
                ports.add(port())
            db, peer, a, b = ports
            url = f"http://127.0.0.1:{db}"
            peer_url = f"http://127.0.0.1:{peer}"
            processes.append(
                subprocess.Popen(
                    [
                        "etcd",
                        "--data-dir",
                        directory,
                        "--log-level",
                        "error",
                        "--listen-client-urls",
                        url,
                        "--advertise-client-urls",
                        url,
                        "--listen-peer-urls",
                        peer_url,
                        "--initial-advertise-peer-urls",
                        peer_url,
                        "--initial-cluster",
                        "default=" + peer_url,
                    ],
                    env={"PATH": os.environ["PATH"]},
                )
            )
            common = dict(
                CPS_NAMESPACE=str(uuid.uuid4()),
                CPS_TOKEN=retry_key(),
                ETCD_PORT=str(db),
            )
            binary = Path(__file__).parent / "target/debug/idemify-etcd-demo"
            peers = []
            for p in (a, b):
                env = dict(common, CPS_PORT=str(p), CPS_URL=f"http://127.0.0.1:{p}")
                processes.append(subprocess.Popen([binary], env=env))
                peers.append(env)
            for env in peers:
                for _ in range(100):
                    if any(p.poll() is not None for p in processes):
                        raise RuntimeError("etcd or gateway exited during startup")
                    try:
                        client(env).inspect("ready")
                        break
                    except (OSError, CpsError):
                        time.sleep(0.1)
                else:
                    raise TimeoutError("gateway startup")
            yield peers
        finally:
            for p in reversed(processes):
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()


def expect(status, fn, *args):
    try:
        fn(*args)
    except CpsError as exc:
        assert exc.status == status, (exc.status, status)
    else:
        raise AssertionError(f"expected {status}")


def exercise(peers):
    a, b = map(client, peers)
    key = "idemify:file/google.com/items/abc"
    start = Barrier(16)

    def compete(i):
        start.wait(timeout=10)
        try:
            return (a, b)[i % 2].acquire(key, 60, retry_key())
        except CpsError as exc:
            assert exc.status == 409
            return None

    with ThreadPoolExecutor(16) as pool:
        grants = list(filter(None, pool.map(compete, range(16))))
    assert len(grants) == 1
    first = grants[0]
    assert b.inspect(key)["records"] == [first["record"]]
    print("16 contenders across two servers: 1 grant, 15 conflicts")
    denied = retry_key()
    expect(409, b.acquire, key, 60, denied)
    expect(403, b.release, dict(first, ownership_token=retry_key()), retry_key())
    ack = retry_key()
    a.release(first, ack)
    b.release(first, ack)
    expect(409, a.acquire, key, 60, denied)
    attempt = retry_key()
    second = b.acquire(key, 2, attempt)
    assert a.acquire(key, 2, attempt) == second
    expect(422, a.acquire, key, 3, attempt)
    for _ in range(100):
        if not a.inspect(key)["records"]:
            break
        time.sleep(0.1)
    else:
        raise AssertionError("lease failed to expire")
    third = a.acquire(key, 30, retry_key())
    expect(404, b.release, second, retry_key())
    expect(410, b.acquire, key, 2, attempt)
    assert b.inspect(key)["records"] == [third["record"]]
    b.release(third, retry_key())
    print("Replay, release, expiry and stale-owner checks passed")


if __name__ == "__main__":
    with cluster() as pair:
        exercise(pair)
