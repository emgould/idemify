# Architecture
Draft 0.1

## Ecosystem: independent agents, common resource identity

```mermaid
flowchart TB
  R["Idemify resource registry<br/>Shared definitions, not a live service"]

  subgraph A["Independent system A"]
    A1["AI agent A<br/>Reschedule meeting"]
    A2["Harness A + RIS constructor<br/>Native Google API"]
    A1 --> A2
  end

  subgraph B["Independent system B"]
    B1["AI agent B<br/>Cancel meeting"]
    B2["Harness B + RIS constructor<br/>MCP connector"]
    B1 --> B2
  end

  R -. "Agreed event definition (local copy)" .-> A2
  R -. "Agreed event definition (local copy)" .-> B2

  A2 -->|"Same canonical event key"| C["Shared CPS coordination provider<br/>Same namespace · atomic acquisition"]
  B2 -->|"Same canonical event key"| C
  C -->|"Grant"| A2
  C -->|"Contention: reject"| B2

  A2 -->|"Direct API access; mutation after grant"| E["Google Calendar<br/>Same underlying event"]
  B2 -->|"Resolve identity; mutation deferred"| E
```

The two agents have different objectives and use different connectors. Their harnesses independently resolve the authoritative calendar and event IDs, using the agreed registry definition to construct the same identifier:

```text
idemify:calendar/google.com/collections/alice%40example.com/events/abc123
```

Neither agent needs to know the other exists. The registry provides the common language for identifying the resource; it does not discover live resources, observe actions or arbitrate conflicts. Each harness can use a locally cached copy of the agreed definition. The coordination provider sees the same opaque key in the same namespace and grants only one competing acquisition. The illustrated winner is arbitrary; either agent could win.

The agents still access Google Calendar through their own connectors. Authoritative identity lookup can occur before acquisition; protected mutations occur only after a confirmed grant. Idemify is not an API proxy, agent orchestrator or mandatory central service. The rejected agent decides whether to wait, retry, reconsider or stop. A subsequent acquisition is possible after release or expiry; the lock alone does not establish whether a later action is appropriate.

## Ecosystem: resource awareness without exclusion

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

## Internal processing within a participating harness

The following diagram shows the internal construction and coordination flow for one harness, rather than the ecosystem topology. Identity lookup may access the external provider before construction; the final external action is subject to participant policy.

```mermaid
flowchart TD
 R[Public or private registry] --> H[Harness resolver]
 T[Tool and connector metadata] --> H
 H --> D[Resolved descriptor]
 D --> C[Deterministic constructor]
 C --> K[Opaque coordination key]
 K --> P[Selected coordination provider]
 P --> S[Consistent storage]
 P --> H
 H --> E[External resource provider]
```

RIS defines the descriptor and deterministic construction. CPS accepts opaque keys and does not depend on RIS. A harness may use either independently.

The harness resolves authoritative attributes, chooses nodes and granularity, optionally transforms keys using participant-agreed confidentiality rules, and selects the namespace and endpoint. The registry does not enforce compatibility or authorization. Each node is independently lockable; there is no implied parent-child conflict or cascading lock.

The coordination provider authenticates namespace capabilities, atomically grants exclusive locks, accepts independent non-exclusive activity declarations and manages lifecycle, payload and observation for both. It does not execute external operations or interpret identifiers. Resource providers remain independent.

Individuals and organizations may self-host, use hosted services or federate voluntarily. A namespace must have a single authoritative consistency mechanism at a time. UUIDs identify namespaces but do not discover or route to authorities. Explicit endpoint configuration is a proposed initial approach; discovery and migration details remain open. Different namespaces do not coordinate merely because their keys match.

When participant policy requires exclusive protection, external mutations occur only after confirmed acquisition. Activity declarations alone grant no protection. A retained lock can suppress later duplicate operations. Expiration, crashes and uncertain external outcomes require harness policy and, where available, resource-side idempotency or fencing.
