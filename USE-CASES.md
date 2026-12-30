# Idemify use cases
Founding draft — illustrative, not implementation claims or exhaustive application inventory.

Idemify supports common identification, resource awareness and exclusive coordination. RIS can be used alone; CPS can use independently agreed opaque keys. The following examples cover the current protocol capabilities.

| Use case | Example | Idemify behavior |
|---|---|---|
| Common identification alone | Two connectors refer to the same calendar event | RIS constructs the same key; CPS is not required. |
| Resource access control | One assistant can reschedule a particular meeting but cannot delete it | The host evaluates the authenticated principal, operation and exact RIS key. |
| Corporate governance | A support agent switches email connectors or requests a refund | Apply [company rules](examples/governance/README.md) to the role, proposed action URI, resource URI and amount. |
| Email recipient allowlist | An agent copies an outside recipient on a team update | Resolve each [destination](registry/taxonomies/mail/recipient.yaml). The [mail host](examples/mail-approval/README.md) asks once or blocks the whole draft. |
| Human approval | A user approves moving a meeting to 11 AM once | The host binds approval to the specific proposed change and checks for stale state. See [MCP elicitation](examples/authorization/README.md). |
| Non-exclusive work awareness | Claude and Codex work on the same repository | Both declare activity and inspect/watch the repository key; neither is blocked. |
| Concurrent mutation protection | One agent reschedules a meeting while another cancels it | Competing exclusive acquisitions on the event key yield at most one active owner. |
| Sequential duplicate suppression | Two scheduled agents attempt the same invoice payment | Retain a lock on an agreed operation identity after completion; reconcile uncertain outcomes. |
| Task ownership | Multiple workers attempt the same job | Acquire the agreed task key; release or retain according to participant policy. |
| Multi-resource protection | A workflow must update two related records | Atomically acquire both keys within one namespace or acquire neither. |
| Temporary reservation | Agents need the same device or deployment slot | Acquire a key with TTL or explicit release; no capacity or scheduling engine is implied. |
| Observe and react | An agent needs to know when another finishes work | Inspect and watch record changes; notifications are not grants or proof of completion. |
| Combined awareness and exclusion | Coding agents share a repository but one needs exclusive access to a migration | Declare repository activity and separately acquire the migration key; no inferred hierarchy. |

### Non-exclusive coding-agent awareness

Two independent harnesses agree on a repository identity (illustrative, not a validated registry leaf):

```text
idemify:source-control/github.com/repositories/987654
```

Claude declares activity with an opaque payload such as `{"activity":"Refactor authentication","files":["src/auth.rs","src/session.rs"],"branch":"feature/auth"}`. Codex declares its own activity on the same key and inspects or watches the records. It can adjust its work based on the declared session-interface changes without waiting for a lock. Both records coexist; neither grants permission or blocks an exclusive acquisition. Payload vocabulary is participant-defined, not a CPS schema. Agent names, if supplied, are unverified metadata. Records are updated or released by their owners and may expire. Absence of a record does not prove absence of work.

```mermaid
flowchart TB
  R["Agreed registry definition"]
  A["Claude harness + RIS"]
  B["Codex harness + RIS"]
  R -.-> A
  R -.-> B
  A <-->|"Declare / inspect / watch"| C["CPS: same namespace and repository key<br/>Activity A + Activity B coexist"]
  B <-->|"Declare / inspect / watch"| C
  A --> E["Same codebase"]
  B --> E
```

Participants must agree on keys, namespace, authority and any payload vocabulary needed to interpret declarations. Idemify does not discover work automatically, infer overlapping files, verify claims, or enforce business decisions.

## Practical coordination flows

### Calendar conflict
Resolve the event ID using each connector, construct the same key, acquire in the shared namespace, mutate only after confirmed grant, then release. The losing agent can reconsider or retry. A later grant does not establish whether the later action is appropriate.

### Duplicate payment or scheduled task
Agree on a stable operation identity before attempting the action. Acquire, perform the external action using resource-side idempotency where available, and retain the lock according to policy. If the external outcome is unknown, reconcile before retrying. TTL expiry can permit a duplicate; no universal exactly-once guarantee.

### Atomic batch
Acquire all selected keys in a single namespace or none. The provider does not discover dependencies or make external updates transactional.

### Reservation and recovery
Acquire a device or deployment-slot key for an agreed lifetime. Observe changes and attempt acquisition when available. Expiry is not proof the prior owner stopped acting; external fencing may be necessary.

### Awareness plus protection
Declare activity at repository scope and separately acquire an agreed file or migration key when needed. A repository declaration does not automatically appear in a file-key query, and a repository lock does not automatically lock descendants. Participants explicitly choose and query the relevant keys.

All examples assume cooperating participants and, for shared CPS state, the same namespace, key and authoritative provider. Resource providers need not participate. Activity does not authorize or protect a mutation. See [CPS](specifications/COORDINATION-PROTOCOL.md) and [RIS](specifications/RESOURCE-IDENTIFICATION.md).
