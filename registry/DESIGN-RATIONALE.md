# Registry design rationale

Working design with an implemented draft schema, not a released standard. This document explains both inclusions and exclusions. The RIS specification defines normative behavior when finalized; this document records why. See [founding decisions](../decisions/DECISIONS.md).

## Decision filter

Standardize only what independent participants must agree on to construct the same resource identifier. Before proposing a field or feature, identify the concrete interoperability problem, check prior decisions, consider existing standards, assign responsibility, and choose the smallest sufficient solution. Defer hypothetical requirements. Document alternatives and tradeoffs, including rejected proposals. Use ADRs for architectural commitments, specification text for technical contracts, and implementation notes for local choices.

## Resource definition fields

| Field | Status | Why |
|---|---|---|
| taxonomy | Required | Names the functional domain and supplies the first URI path segment. |
| provider | Optional | Helps discover provider-specific definitions; provider-independent resources need no artificial provider. Its presence does not dictate URI structure. |
| node | Required | Identifies the kind of resource the definition describes; not a locking relationship. |
| description | Required | Explains resource meaning and identity scope to consumers without making prose part of construction. |
| attributes | Required mapping | Declares the authoritative inputs needed for deterministic construction. All declared identity attributes are required initially. Whether zero-attribute definitions are valid remains open. |
| attributes.*.description | Required | Explains the authoritative value expected, including scope or alias pitfalls; does not prescribe API calls. |
| attributes.*.normalization | Optional | Declares ordered, standardized semantic transformations only when needed. Omission means identity transformation. |
| template | Required | Defines canonical construction using a restricted RFC 6570 profile rather than a custom language. |
| references | Optional | Documents authoritative sources without requiring network access or provider endorsement. |

This is the minimum field set in the draft JSON Schema. Use strings for resolved attributes initially, including provider-issued numeric IDs represented as strings, to avoid cross-language coercion and numeric precision differences. Validate raw input and template consistency separately from structural schema validation. Exact template profile and transformation vocabulary remain open.

## Exclusions

| Excluded | Why / responsibility |
|---|---|
| Per-attribute required flag and type | All initial identity attributes are required strings; flags with only one meaningful value add complexity. Revisit only with concrete examples. |
| Empty normalization lists | Omission already expresses no transformation. |
| Separate identity scope object | Attributes, template and descriptions express the initial scope; add structured scope only if a demonstrated machine-readable need arises. |
| Resource relationships, inheritance, graph, conflict rules | Resource modeling is not resource identification. URI hierarchy does not imply locking hierarchy. Participants decide what to protect. An earlier relationship proposal was rejected; [ADR-027](../decisions/ADR-027.md) instead records activity awareness. |
| Mandatory provider segment | Not all resources have a provider; taxonomy determines the path ([ADR-024](../decisions/ADR-024.md)). |
| Provider registration or endorsement | Dynamic providers and private definitions must work without approval ([ADR-007](../decisions/ADR-007.md)). |
| Executable scripts, provider APIs, connector mappings, discovery, authentication | Harness resolves authoritative attributes; registry remains declarative, portable and offline ([ADR-008](../decisions/ADR-008.md), [ADR-009](../decisions/ADR-009.md), [ADR-015](../decisions/ADR-015.md), [ADR-022](../decisions/ADR-022.md)). |
| Implicit case folding, Unicode normalization, percent decoding | Could collapse distinct opaque provider IDs. Only declared semantic transformations apply; RIS owns encoding ([ADR-025](../decisions/ADR-025.md)). |
| Agent identity, coordination namespace, endpoint, credentials, lock duration | These describe participants or coordination, not underlying resource identity. RIS and CPS are independent ([ADR-018](../decisions/ADR-018.md)). |
| Central registry enforcement, mandatory compatibility checks or version negotiation | Participants choose definitions and coordination arrangements; forks are first-class ([ADR-016](../decisions/ADR-016.md), [ADR-017](../decisions/ADR-017.md)). |
| Identifier confidentiality algorithm | Participants may agree on transformations; neither registry nor coordination provider mandates one ([ADR-019](../decisions/ADR-019.md)). |
| Locking, persistence, notifications, consensus | CPS and conforming providers own coordination; RIS must be usable independently. |
| Semantic inference of equivalent resources | Authoritative or explicitly shared identity is required; similarity is not identity ([ADR-014](../decisions/ADR-014.md)). |

## Organization and versioning

- Standalone YAML resource definitions: independently maintainable, discoverable and testable. No inheritance or merge semantics. Standalone leaves are the only active source format; superseded drafts are retained only in Git history.
- JSON Schema for structural validation of YAML parsed into the JSON data model: reuse established tooling. Exact YAML parsing restrictions and cross-field semantic validation still need specification.
- Explicit RIS and CPS specification versions: distinguish changes in construction or coordination contracts from changes in registry content.
- Registry release tags and exact Git commit pins: reproducible snapshots without a separate versioning service. Tags are human-readable release labels, not inherently immutable; pin commits for exact reproducibility.
- Individual leaves: Git file history and content identity initially, no mandatory per-leaf version fields. Git blob IDs identify exact bytes within the relevant Git object format, not semantic equivalence. Participants can also agree on exact definition contents outside Git. A portable content digest convention is not mandated.
- No registry or leaf version embedded in canonical URIs: release changes alone must not change resource identity. Changes to identity attributes, normalization or templates may change keys and require participant coordination. A version label alone neither proves nor enforces compatibility.
- Private forks and extensions: same construction contract where interoperability is desired, without requiring matching whole-registry versions. No central authority decides whether forks are compatible.

## Conformance and unresolved questions

Conformance vectors should accompany definitions (not be identity inputs), including expected canonical outputs and invalid/unresolved cases. This is necessary to detect implementation differences; initial JSON vector format is implemented; final conformance format remains pending. Structural validation cannot prove provider identity semantics; live provider tests are needed.

Open work: formal schema, exact template and escaping profile, standardized normalization vocabulary, definition selection, descriptor validation, test vector format, private provider naming, shared calendars, recurrence and Microsoft mailbox scoping. No live provider validation or complete RIS implementation is claimed; experimental constructors exist.

## Maintenance rule

For every proposed addition or removal, document what changes, the concrete reason, alternatives rejected, responsibility boundary, interoperability impact and validation evidence or remaining uncertainty. Keep this rationale synchronized with the specification and schema. Do not add a new ADR merely to record a field-level detail.

## Draft tooling decisions

Use JSON Schema 2020-12 for structural checks, plus local cross-field checks for taxonomy prefix, exact variable set and duplicate selectors. Reject unknown fields to catch typos, not to enforce public registry membership. Use a string-only YAML subset to avoid cross-language scalar coercion; reject duplicate keys, anchors, aliases, tags and merges to avoid ambiguous or executable definitions. Require at least one identity attribute provisionally; zero-attribute resources remain an open question. Restrict the prototype to whole-segment simple variables and unreserved literal segments, reject empty/dot-only values and encode raw UTF-8 bytes. This avoids URI ambiguity while final profile is reviewed. Normalization is structurally representable but rejected by the current validator until supported. Python is the initial developer CLI implementation for tooling reuse; it is not a normative runtime or SDK dependency. Git handles distribution and contribution; no automatic uploads, central validation service or new ADR is needed. Synthetic vectors test construction, not authoritative provider semantics.

## Authoring and distribution ([ADR-028](../decisions/ADR-028.md))

Restricted standalone YAML is the authoritative founding registry source; deterministic validated JSON snapshots are the SDK consumption representation. Prefer a single complete snapshot for atomic distribution. Comments and formatting support authoring but are not semantic data. Preserve every definition field in export; never independently edit generated snapshots. JSON-only authoring is allowed for alternative registries producing conforming snapshots. Offline local export supports forks and private definitions without approval. SDKs need no YAML parser or CLI runtime. The tradeoff is an explicit export step and freshness checks. See [ADR-028](../decisions/ADR-028.md) for alternatives and rationale. Snapshot schema and serialization are implemented in draft; strict SDK validation parity remains pending.

[ADR-028](../decisions/ADR-028.md) implementation: conventional YAML sources, offline `idemify registry export --output registry.json`, JSON snapshot SDK loaders and shared CI artifact are implemented in draft. To run SDK conformance locally, export with `--vectors-output registry-vectors` as well. See [snapshot contract](SNAPSHOT.md). Strict SDK validation parity and permanent release publishing remain pending.
