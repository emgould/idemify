# One shared lock across two Rust servers

Run from the repository root on Linux or macOS with Python 3.12, stable Rust and an etcd v3 binary on PATH. The [workflow](../../.github/workflows/coordination-demos.yml) uses etcd 3.5.21.

```sh
cargo build --locked --manifest-path examples/etcd/Cargo.toml
PYTHONPATH="$PWD/sdk/python" python examples/etcd/demo.py
```

The script creates one disposable etcd member and two gateway processes on loopback. They share a random namespace and bearer. Each process handles half the requests. The script removes its credentials and data with the temporary environment.

1. Sixteen contenders race for the same opaque file key. The test requires one grant and 15 conflicts.
2. The second server sees the same record. A wrong owner cannot release it. Replaying a successful release returns the original acknowledgement.
3. A retry of an old conflict still conflicts. A fresh request can acquire. A replay through the other gateway returns the same grant. Changing the TTL under the same retry key fails.
4. After lease expiry a successor acquires. Stale release and replay attempts must leave the successor untouched.

## How it works

The [gateway](src/main.rs) uses the etcd v3 JSON API. A transaction checks the lock slot and retry receipt together. A successful acquisition creates the slot and record ID index under one native lease. Release compares both modification revisions before deleting either key. Receipts store request fingerprints and outcomes. The gateway reconstructs ownership tokens with a namespace secret and the original retry key. Neither the bearer nor raw ownership tokens belong in the log.

## Scope

This MIT example implements finite-duration single-key acquire, inspect and release. For batches, activities, renewal, payload changes, watch and indefinite locks use the [SQLite example](../cps-server/README.md). These providers have independent state.

This shows shared exclusion across gateway processes. It does not exercise quorum loss, failover, partition recovery or fencing. The local etcd port has no authentication or TLS. Use an isolated machine and synthetic data. Never expose these ports. Native lease expiry can lag the timestamp estimated before commit. Abandoned transactions can leave unused leases until expiry. The example has no quota controls or provider certification. Do not rely on a lease to cancel an in-flight external write.
