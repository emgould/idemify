# Architectural decision record
Consolidated founding decisions. Later decisions supersede earlier exploratory proposals. Titles and summaries are editorial consolidations, not verbatim transcripts.

| ADR | Decision |
|---|---|
| 001 | Federated, self-hostable architecture; no mandatory global operator. |
| 002 | Capability-based namespace authorization; no mandatory principal identity. |
| 003 | UUID namespaces; identifier does not imply routing or consistency. |
| 004 | Taxonomy-independent coordination; every node independently lockable; no inferred hierarchy. |
| 005 | Universal deterministic identifier construction with taxonomy-specific rules. |
| 006 | Public definitions and independent extensions (exploratory; superseded by 016–017). |
| 007 | Dynamic resource providers without registration or participation requirements. |
| 008 | Deterministic resource resolution from authoritative attributes; explicit unresolved outcome. |
| 009 | Harness maps its own tools to standardized descriptors. |
| 010 | One universal durable exclusive lock primitive with configurable lifecycle and retention; extended by ADR-027 to include non-exclusive activity records. |
| 011 | Optional opaque payload with ownership-protected updates. |
| 012 | Reuse established coordination infrastructure; do not invent consensus. |
| 013 | Support authoritative stable IDs and authoritative addresses; prefer stable IDs. |
| 014 | Physical and logical resource identities are independently lockable. |
| 015 | Declarative registry; harness owns provider calls and attribute resolution. |
| 016 | Public community-maintained registry, freely forkable and extensible subject to license. |
| 017 | Participants own interoperability agreements; registry is not an enforcer. |
| 018 | RIS and CPS are independently adoptable specifications. |
| 019 | Participant-owned identifier confidentiality; no mandated transformation. |
| 020 | Atomic multi-key acquisition is a provider requirement within a namespace. |
| 021 | Common coordination-provider interface and behavioral conformance contract. |
| 022 | Strictly declarative non-executable registry with deterministic transformation vocabulary. |
| 023 | Taxonomy-first authority-free URI scheme based on RFC 3986; restricted RFC 6570 templates; exact canonical byte equality. |
| 024 | Only scheme and taxonomy are universally required; remaining path, including any provider segment, is taxonomy-defined. Refines 023. |
| 025 | Working agreement: taxonomy-specific semantic normalization; universal RIS UTF-8 encoding and escaping; raw attribute inputs, uppercase percent escapes, no implicit case or Unicode normalization, exact canonical byte equality. Edge cases pending. |
| 026 | Registry definitions describe resource meaning and identity semantics as well as deterministic construction; descriptive metadata does not affect construction or enforce participant behavior. | 
| 027 | CPS supports multiple non-exclusive activity declarations alongside at most one exclusive lock per key; mandatory provider support, optional participant use. Reuse record lifecycle, authorization, opaque payloads and observation. |

| 028 | Author founding registry definitions in restricted YAML; distribute deterministic validated JSON snapshots for SDK consumption, including offline private registries. |
| 029 | Delegate provider-specific approval while reserving shared semantics and identity migrations to Idemify. |

## ADR-027 — Resource awareness without exclusion
Accepted. Independent agents working on a common codebase need awareness without blocking one another. Exclusive lock payloads cannot express multiple independently owned activities without extra synchronization. A separate messaging or presence subsystem would duplicate resource identity, authorization and lifecycle. Add one record type and one creation operation, extend existing record operations, and keep activity out of lock contention. RIS and the registry remain unchanged. No mandatory agent identity, payload vocabulary, semantic conflict detection or shared-lock compatibility matrix. Consequences: providers must manage multiple records per key, independent ownership, observation and lifecycle; declarations are voluntary and may be stale. Wire details and executable conformance remain open. See [CPS](../specifications/COORDINATION-PROTOCOL.md) and [use cases](../USE-CASES.md).

Additional agreed behavior: immediate contention rejection, watch/subscribe, client-owned waiting and retry; no provider-required queue. Provider participation is optional; advisory protection cannot guarantee external exactly-once actions.

Open items: wire and encoding details, discovery, migration, administrative lifecycle, governance succession, live validation and conformance. Earlier manifesto proposals for mandatory identity, central registration or separate claim primitives are superseded.

## ADR-028 — Separate registry authoring from portable distribution

**Status:** Accepted.

**Context:** The founding registry is intended for human and agent contribution, while independent SDKs in Rust, Python, TypeScript and Go need consistent portable inputs. The prototype CLI accepts restricted YAML but SDKs parse only JSON-form YAML, creating a contract mismatch. This is an architectural distribution boundary, not a change to resource identity.

**Decision:** Maintain standalone restricted YAML definitions as the authoritative source of the founding registry. Distribute validated JSON registry snapshots as the common SDK consumption representation. Prefer one complete snapshot per release or local export; exact envelope, ordering, serialization and provenance fields are specification work. Export must be deterministic for the same validated source and preserve all definition data and construction semantics; authoring comments and formatting are not definition data. Generated snapshots must not be independently maintained. Validate source and exported data, and exercise the same snapshot in every SDK's conformance suite. Public releases should include the generated snapshot; local tooling must allow the same export offline for private registries and forks. No central approval, network call, Python runtime or YAML parser is required by SDK consumers. Alternative registry authors may produce conforming JSON directly. RIS identity semantics, flat definitions, participant-owned version agreement and CPS remain unchanged; snapshot metadata must not enter canonical identifiers.

**Why:** YAML improves human review and permits explanatory comments beside provider identity rules. JSON provides a small, widely supported runtime interchange surface and avoids divergent YAML parser behavior in SDKs. A deterministic export reconciles those needs and permits an atomic distribution unit. This reuses existing YAML, JSON and JSON Schema tooling rather than inventing a format.

**Alternatives:** JSON throughout is viable and simpler, but loses comments and some authoring ergonomics. Native restricted YAML parsing in every SDK avoids export but duplicates parser-profile work and increases cross-language ambiguity. Retaining JSON syntax in YAML files without an explicit boundary is rejected because valid CLI-authored YAML is not necessarily SDK-readable.

**Consequences:** Additional export tooling and release/CI checks are required; local edits must be re-exported before SDK consumption. Snapshots can become stale unless generated from validated source and checked in CI. No separate runtime registry service, mandatory signature scheme, hierarchy, inheritance, or provider-specific executable logic is introduced. Exact snapshot schema, strict JSON parsing, deterministic byte serialization and release packaging remain to be implemented and tested. Existing prototype loaders are transitional, not evidence of compliance.

See [registry rationale](../registry/DESIGN-RATIONALE.md) and [RIS](../specifications/RESOURCE-IDENTIFICATION.md).

## ADR-029 — Delegate approval of provider definitions

**Decision.** A verified provider may voluntarily assume final technical approval for a recorded set of API definitions. Compatible changes need no second Idemify technical sign-off. The [governance policy](../GOVERNANCE.md) defines scope, compatibility safeguards, dispute resolution and return to community maintenance.

**Rationale.** Providers know their APIs and can maintain their definitions directly. Participants depend on stable keys across releases. A unilateral change to the identity of an existing resource can create two independent locks for it. Idemify therefore retains decisions about shared semantics and transitions that change existing keys.

**Consequences.** Authority attaches to an explicit scope, independent of URI layout. Provider participation is optional. No delegation changes a snapshot, implies certification or gives a company rights over the shared standard.

**Founding process.** Use public issues and pull requests at launch. Revisit formal enhancement proposals, fixed review periods, independent appeals and committee oversight as participation grows. These options are outside the founding rules.
