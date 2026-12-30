# Coordination Protocol Specification (CPS)
Founding draft 0.1 — activity extension adopted; a [proposed HTTP binding](CPS-HTTP.md) and [OpenAPI contract](cps.openapi.yaml) are available for review.

CPS is independent of RIS. The coordination key is an opaque identifier scoped to a UUID namespace. Exact key equality determines exclusive contention.

## Coordination records and coexistence

Within one namespace and opaque resource key, a conforming CPS provider supports zero or one active exclusive lock and zero or many activity declarations. Each record has an independent record ID and ownership credential, lifecycle and optional opaque payload. Activity is informational, not a shared lock or permission to mutate. Support is mandatory for providers; use is optional for participants.

| Existing active records | Acquire exclusive lock | Declare activity |
|---|---|---|
| None | Grant | Create |
| Activity only | Grant | Create |
| Exclusive lock only | Reject | Create |
| Both | Reject | Create |

Assumes valid authorization, valid requests, available authoritative state and sufficient provider limits. Activity never participates in lock contention; locks never prevent declarations. Batch acquisition remains exclusive, all-or-nothing within one namespace, and ignores activity records. No hierarchy or semantic conflict inference.

## Authorization
Namespace identifier is public; access requires a secret capability token. No mandatory agent, human or organization identity. Multiple revocable namespace tokens may be supported. Namespace access and record ownership credentials are distinct; only the current owner may renew, release or modify its record. Ownership credentials are not returned by inspection or watch.

## Operations
- Acquire one key or atomically acquire a set within one namespace; grant all or none. Existing active exclusive locks cause immediate rejection, not server-side queuing.
- Declare activity on one key without acquiring a lock. Conceptual signature: `declare(namespace, resource_key, ttl, payload) -> record_id, ownership_token`. Lifetime can also be indefinite. This is not a wire signature.
- Renew, release and update optional opaque payload for a specific record using current ownership credentials. Stale credentials must not affect a successor or another record.
- Inspect authorized records for a key; watch/subscribe to changes to both types. Expose record type and ID, lifecycle and optional payload, not ownership secrets. Notifications are not grants.
- Durable records survive provider restart subject to expiration; support explicit release, TTL and indefinite retention. Durability and expiry are distinct. Retaining an exclusive lock after action completion can suppress sequential duplicates.

The provider must not infer hierarchy, resource relationships, operation type or semantic conflicts. Participants choose keys, retry strategy, waiting and retention policy. Activity payloads have no required task or identity schema; interpretation is a participant agreement.

## Rationale
Activity awareness is a concrete coordination need even when exclusion is unnecessary. Reuse namespace authorization, opaque keys, ownership, lifecycle and observation rather than introduce a third specification, agent directory, messaging system or shared-lock compatibility matrix. Independent declarations require separate record IDs; putting all activities into one exclusive lock payload would require competing writers to own the same lock or invent a separate synchronization scheme. See [use cases](../USE-CASES.md) and [ADR-027](../decisions/ADR-027.md).

## Failure model
Atomic grants require authoritative consistent state. When a grant cannot be confirmed, clients must not assume success. A timeout may represent an unknown outcome, including for declaration creation. External actions are outside the provider transaction; exactly-once execution cannot be guaranteed. Expired owners may still act externally unless resource-side enforcement exists. Declarations are voluntary, may be stale or inaccurate, and are not proof of live work or completion. Absence of activity is not proof that a resource is idle.

The [draft HTTP binding](CPS-HTTP.md) specifies the alpha transport, retry keys, grant recovery, errors, payload limits and TTL bounds. These choices remain provisional. Durable watch resumption, downstream fencing and administrative lifecycle remain open. No cross-authority atomic batch guarantee.
