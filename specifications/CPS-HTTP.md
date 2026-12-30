# CPS over HTTP · proposed 0.1 binding

This is a review draft for [CPS](COORDINATION-PROTOCOL.md). The [OpenAPI document](cps.openapi.yaml) defines message shapes. No running service or provider certification is implied.

## A first integration

Send JSON over HTTPS to a configured authority. All operations use POST under `/v0/namespaces/{namespace}/`. Use a canonical lowercase UUID. A namespace bearer capability authorizes every operation. Supply a fresh, secret Idempotency-Key for every new mutation. Both that key and provider-issued ownership tokens are 32 random bytes encoded as 64 lowercase hex characters. Redact all credentials, request bodies and grant responses from logs. Responses use Cache-Control: no-store.

For example, two clients independently send this body to `locks` with different idempotency keys.

```json
{"key":"idemify:file/google.com/items/abc","ttl_seconds":60,"payload":null}
```

With no current lock and no intervening release or expiry, one receives 201 with a record and private ownership token. The other receives 409 with `{"code":"conflict"}`. Either can still declare activity. For the owner to release, POST to `records/{record_id}/release` with the namespace credential, Ownership-Token and a new Idempotency-Key, with no body. Success is 204.

## Transactions

| Route | Rule at authoritative commit |
|---|---|
| locks | Grant one exclusive record only if no active exclusive record exists for that key. |
| lock-batches | Require 1–64 distinct keys. Check and commit all in one transaction. Return independent grants in input order with a common start time. Conflict leaves every key unchanged. |
| activities | Always create an independent activity subject to authorization and limits. Neither record kind blocks activity. |
| records/{record_id}/renew | Replace expiry relative to commit time, retaining identity, payload and ownership. |
| records/{record_id}/payload | Replace the entire opaque text value or clear with null. Preserve expiry. |
| records/{record_id}/release | Remove only the specified active record. |
| inspect | Read a consistent snapshot of all active records on one key. |
| watch | Stream snapshots for one key over a streaming POST response. |

Compare decoded keys by exact UTF-8 bytes. Reject duplicate JSON names, invalid Unicode, unknown fields and invalid request shapes before mutation. Key and payload bounds count Unicode scalar values. Payload and TTL are explicit, including null. Null TTL retains indefinitely. Otherwise expiry occurs at commit time plus 1–86400 seconds, including across restart. Times are UTC RFC 3339. A record is inactive at or after expiry, even before cleanup. Never reuse a record ID. Recheck authority, ownership and expiry inside the mutation transaction. Missing or expired records return 404, wrong owner returns 403. No stale credential can modify a successor.

## Retries and lost responses

Scope the idempotency key to the namespace and the exact namespace capability. Authenticate on every attempt, including replays. Bind the key to the operation, path, parsed request and any ownership credential. Ignore JSON member order, preserve array order. A different request with that key returns 422. Serialize concurrent attempts on the same key. Persist the terminal result and mutation atomically for at least 24 hours, including conflicts and release acknowledgments. Protect stored secrets. A replay must never extend a TTL, repeat a mutation or create another declaration.

Replay a grant with its original credentials only while every granted record remains active. Return 410 if any has ended. For a batch replay after any member ended, return 410 with a recovery-only list of the still-active original grants in input order. An empty list means none survived. Never include a successor. The caller can use these credentials to release surviving records but must abandon the batch operation. This is a receipt for an earlier atomic commit, never a partial acquisition. Renew and update replays report the original result, which may be stale. A replayed grant describes the original commit. Confirm current IDs and expiry through inspect before relying on recovered state. A new attempt after a conflict requires a new key.

On timeout, transport failure, unexpected response or 503, assume the outcome is unknown. Retry the identical mutation with its original credentials and key only within 24 hours of the first send. Outside that window reconcile before taking any further action. Never infer ownership from inspection, elapsed time or a stream. If an ownership token and its recovery key are lost, an indefinite record may require operator intervention. A coordination grant cannot guarantee exactly-once external execution.

## Watch and recovery

Return text/event-stream. Start with a full authorized snapshot, including an empty one. Establish the subscription and initial read without a gap. Send a new snapshot on each committed change or expiry. Revisions increase monotonically per namespace and key across restarts. The payload of each event is one Snapshot object, never a Grant.

```text
event: snapshot
data: {"key":"idemify:file/google.com/items/abc","revision":12,"records":[]}

```

Disconnect slow readers instead of silently dropping changes. On disconnect, reconnect and replace local state with the new initial snapshot. Intermediate history is not guaranteed. End streams when access is revoked. Watch confers no rights.

## Decisions for review

The TTL range, 24-hour replay window, batch size and field limits are proposals. Review retention costs and the recovery-only 410 response before freezing the contract. Namespace provisioning, administrative recovery, fencing and durable event history remain outside this draft.
