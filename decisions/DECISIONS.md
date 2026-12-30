# Architecture decision records

These records explain the founding design of Idemify. The [specifications](../specifications/) describe the contracts and the [governance policy](../GOVERNANCE.md) defines who can change them.

The first 26 records expand the original summaries. Their rationale, examples and alternatives are editorial analysis of the design. Only the last three had extended founding notes. “Founding draft” identifies a recorded design choice without implying a formal acceptance vote or implementation certification.

| Record | Decision | Status |
| --- | --- | --- |
| [ADR-001](ADR-001.md) | [Federated coordination without a central operator](ADR-001.md) | Founding draft |
| [ADR-002](ADR-002.md) | [Authorize namespace access with capabilities](ADR-002.md) | Founding draft |
| [ADR-003](ADR-003.md) | [Use UUIDs to name coordination namespaces](ADR-003.md) | Founding draft |
| [ADR-004](ADR-004.md) | [Treat each resource key independently](ADR-004.md) | Founding draft |
| [ADR-005](ADR-005.md) | [Construct identifiers deterministically across languages](ADR-005.md) | Founding draft |
| [ADR-006](ADR-006.md) | [Public definitions and independent extensions](ADR-006.md) | Superseded by [ADR-016](ADR-016.md) and [ADR-017](ADR-017.md) |
| [ADR-007](ADR-007.md) | [Support providers without prior registration](ADR-007.md) | Founding draft |
| [ADR-008](ADR-008.md) | [Return an explicit unresolved outcome](ADR-008.md) | Founding draft |
| [ADR-009](ADR-009.md) | [Map tool calls in the host](ADR-009.md) | Founding draft |
| [ADR-010](ADR-010.md) | [Use a durable exclusive lock with configurable retention](ADR-010.md) | Extended by [ADR-027](ADR-027.md) |
| [ADR-011](ADR-011.md) | [Attach optional opaque payloads to records](ADR-011.md) | Founding draft |
| [ADR-012](ADR-012.md) | [Reuse established coordination infrastructure](ADR-012.md) | Founding draft |
| [ADR-013](ADR-013.md) | [Prefer stable identifiers and allow authoritative addresses](ADR-013.md) | Founding draft |
| [ADR-014](ADR-014.md) | [Keep physical and logical identities separate](ADR-014.md) | Founding draft |
| [ADR-015](ADR-015.md) | [Keep provider lookups in the harness](ADR-015.md) | Founding draft |
| [ADR-016](ADR-016.md) | [Maintain a public registry that participants can fork](ADR-016.md) | Founding draft |
| [ADR-017](ADR-017.md) | [Put participants in charge of interoperability](ADR-017.md) | Founding draft |
| [ADR-018](ADR-018.md) | [Allow independent adoption of RIS and CPS](ADR-018.md) | Founding draft |
| [ADR-019](ADR-019.md) | [Let participants control identifier confidentiality](ADR-019.md) | Founding draft |
| [ADR-020](ADR-020.md) | [Acquire multiple keys atomically within one namespace](ADR-020.md) | Founding draft |
| [ADR-021](ADR-021.md) | [Define provider conformance by observable behavior](ADR-021.md) | Founding draft |
| [ADR-022](ADR-022.md) | [Restrict registry definitions to declarative data](ADR-022.md) | Founding draft |
| [ADR-023](ADR-023.md) | [Use taxonomy-first URIs without an authority](ADR-023.md) | Refined by [ADR-024](ADR-024.md) |
| [ADR-024](ADR-024.md) | [Let each taxonomy define its path](ADR-024.md) | Founding draft |
| [ADR-025](ADR-025.md) | [Separate semantic normalization from URI encoding](ADR-025.md) | Working agreement |
| [ADR-026](ADR-026.md) | [Separate resource meaning from construction rules](ADR-026.md) | Founding draft |
| [ADR-027](ADR-027.md) | [Resource awareness without exclusion](ADR-027.md) | Accepted |
| [ADR-028](ADR-028.md) | [Separate registry authoring from portable distribution](ADR-028.md) | Accepted |
| [ADR-029](ADR-029.md) | [Delegate approval of provider definitions](ADR-029.md) | Founding policy |

## Maintaining the log

Use the next unused number and a stable filename such as `ADR-NNN.md`. Record status, context, decision, rationale, alternatives, consequences and sources. Link the new entry here and from the relevant specification. Keep prior numbers and link superseded decisions to their successors.

## Founding scope

Earlier proposals for mandatory identity, central registration and separate claim primitives were superseded. Open questions at founding included wire and encoding details, discovery, migration, administrative lifecycle, governance succession, live validation and conformance. See the [roadmap](../ROADMAP.md) for current priorities.

## [ADR-027](ADR-027.md) — Resource awareness without exclusion

Activity declarations can coexist with an exclusive lock.

## [ADR-028](ADR-028.md) — Separate registry authoring from portable distribution

Contributors maintain YAML definitions and SDKs consume generated JSON snapshots.

## [ADR-029](ADR-029.md) — Delegate approval of provider definitions

Provider stewards can approve compatible changes within their recorded scope.
