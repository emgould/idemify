# Run two clients against one CPS provider

This optional Rust example implements the [draft HTTP binding](../../specifications/CPS-HTTP.md) with Axum and SQLite. It accepts opaque keys. Participants can load an Idemify registry from GitHub or agree on their own identifiers. Only the participants that want to coordinate need a shared authority.

## Start locally

From this directory, create disposable credentials and a private data folder. Use a current stable Rust toolchain and Python 3.10+. The demo uses a synthetic file ID and never contacts Google.

```bash
umask 077
mkdir -p data
export CPS_NAMESPACE=$(python3 -c 'import uuid; print(uuid.uuid4())')
export CPS_TOKEN=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
export CPS_NAMESPACES=$(python3 -c 'import json,os; print(json.dumps({os.environ["CPS_NAMESPACE"]:os.environ["CPS_TOKEN"]}))')
export CPS_DB="$PWD/data/cps.db"
cargo build --locked
./target/debug/idemify-cps-example &
server_pid=$!
```

Once the server prints its listening address, use the same shell.

```bash
python3 demo.py
kill "$server_pid"
```

The first client acquires a 30-second lock. The second receives HTTP 409 but can declare activity. Inspection shows both records. After release the second client acquires the same key. The demo releases its records and prints no credentials.

## Run in Docker

Use the same exported variables. Stop the native server first. Docker uses its own named volume. Keep the same credentials when restarting a container.

```bash
docker build -t idemify-cps .
docker run -d --rm --name idemify-demo -p 127.0.0.1:8080:8080 \
  -e CPS_NAMESPACES -v idemify-state:/data idemify-cps
python3 demo.py
docker stop idemify-demo
```

## Behavior and boundaries

- One process holds an exclusive SQLite file lock on local disk. A single synchronized connection serializes requests, expiry and watch registration. Atomic batches check all keys before insertion. An additional unique index prevents a second exclusive record.
- CPS_NAMESPACES is a JSON map of lowercase namespace UUIDs to independent 64-character lowercase hex secrets. One bearer per namespace is loaded at startup. Change configuration and restart to revoke access, which ends all streams. Changing the bearer also changes the retry scope.
- Supply a new random 32-byte hex Idempotency-Key for each mutation. Keep it secret. Repeat that key only for the identical request within 24 hours. Mutation and receipt commit together. The server derives each ownership token from the secret retry key, namespace and record ID using HMAC-SHA256. The database holds verifiers, public records and replay data. Protect the database and backups because keys and payloads are readable. Keep ownership tokens and recovery keys outside logs.
- Review the [recovery rules](../../specifications/CPS-HTTP.md#retries-and-lost-responses) before retrying a lost grant. A 410 batch receipt permits cleanup only. Use finite TTLs during development. There is no administrative unlock for a lost indefinite credential.
- The host clock governs TTLs. Expiry runs before each operation and every 100 ms while idle. Expirations due together on one key produce one current snapshot. Watches begin with a full snapshot, use a bounded 16-snapshot queue and close on overflow. Reconnect for current state. Revisions persist even after release.
- Local HTTP is for loopback demonstrations. Keep the Docker network private. For remote use, provide authenticated HTTPS termination, disable buffering for streaming responses and redact credentials and bodies. Do not expose the example directly to the internet.
- This example has no distributed failover, fencing, quota enforcement, clock rollback protection or production certification. External systems can still accept writes from stale or nonparticipating clients. A separate etcd adapter could implement the same wire contract.

## Verification

Run `cargo build --locked && python3 test_http.py -v` for isolated live HTTP tests on ephemeral ports. Run `python3 test_docker.py` after building the image to test container replacement with a disposable named volume on localhost port 18080.
