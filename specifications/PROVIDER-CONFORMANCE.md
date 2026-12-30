# Coordination provider conformance
Founding draft 0.1

A provider or adapter must expose the common CPS interface and satisfy observable guarantees. Internal algorithms, consensus, storage and transactions are implementation choices.

Required behaviors (both record types are mandatory): atomic exclusive single-key and all-or-nothing multi-key acquisition within a namespace; multiple independent non-exclusive activity declarations per key; no mutual contention between activity and exclusive locks; durable state for both record types; TTL and indefinite retention; conditional ownership-protected renewal, release and payload updates; namespace isolation and token authorization; opaque keys and optional payload; authorized inspection and watch; consistent grants and explicit failure/unknown outcomes.

Candidate backend: etcd transactions, leases, persistent keys and watch. ZooKeeper and Consul are other established technologies to evaluate. The [Rust and SQLite example](../examples/cps-server/README.md) exercises the HTTP binding on one authority. It has no provider certification.

Conformance scenarios: simultaneous acquisition has at most one winner; disjoint namespaces do not conflict; parent and child keys are independent; conflicting batch leaves no partial grants; restart preserves unexpired durable locks; expired ownership cannot release a successor; unauthorized access fails; payload updates are atomic; notifications do not confer ownership; partitions cannot produce competing confirmed grants. Exact test harness, timing tolerances, recovery and fencing requirements remain to be specified.

## Activity conformance
- Concurrent declarations on the same key coexist with distinct record IDs and ownership credentials.
- Declare succeeds despite an existing lock, and acquire succeeds despite declarations (subject to ordinary authorization, validity, limits and availability).
- A competing lock still fails; batch acquisition ignores activities and remains atomic.
- Renew, update, release and expiry affect only the intended record; stale or unrelated credentials cannot modify another record.
- Authorized inspection and watch expose both types without ownership credentials; namespace isolation applies equally.
- Restart preserves unexpired durable declarations; expired records are not active.
- Failure or timeout does not imply successful declaration; retry and watch recovery semantics remain open.

Existing backends may use separate lock and activity keyspaces, with independent record IDs, leases and watches. This is an implementation option, not a mandated storage layout. No adapter has been validated.
