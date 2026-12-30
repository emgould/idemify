# Resource Identification Specification (RIS)
Founding draft 0.1 — not yet a wire-format standard

## Contract
A taxonomy defines independently addressable node types, required authoritative attributes, their identity semantics, deterministic normalization and a canonical construction template. Providers are dynamic; no central approval or instance registration is required.

The harness maps its own tool calls to resolved descriptors. It obtains authoritative attributes using its own connector and authentication mechanisms. An LLM may select the intended resource but must not invent its canonical identity. Unresolved attributes produce an explicit unresolved outcome.

A constructor must produce identical output for identical valid inputs and definitions across languages and operating systems. Registry definitions are declarative and non-executable: no scripts, network calls or discovery procedures. The standardized transformation vocabulary is intentionally small and evolves with the specification.

## Canonical URI representation ([ADR-023](../decisions/ADR-023.md))
The accepted general form is `idemify:{taxonomy}/{taxonomy-defined-path}` ([ADR-024](../decisions/ADR-024.md) refines [ADR-023](../decisions/ADR-023.md)), based on [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986). Use a restricted profile of [RFC 6570](https://www.rfc-editor.org/rfc/rfc6570) URI Templates for deterministic construction. The URI has no URI authority component. Only the scheme and taxonomy are universally required. The taxonomy defines the remaining path, including whether a provider segment is required and where it appears. No artificial provider is required for provider-independent resources. Examples: `idemify:dns/domains/example.com` and `idemify:calendar/google.com/collections/{calendar_id}/events/{event_id}`. Canonical output must compare byte-for-byte. URI hierarchy does not imply locking hierarchy. No coordination endpoint, namespace, credential, harness identity or registry release version is included merely for coordination purposes. Formal scheme registration and exact encoding profile remain open.

## Normalization and encoding ([ADR-025](../decisions/ADR-025.md))
Working agreement: semantic normalization is taxonomy-specific; encoding and escaping are universal RIS responsibilities. Attributes enter the constructor as raw, unencoded values. Apply only the semantic transformations explicitly declared by the agreed definition, then encode using UTF-8 and uppercase hexadecimal percent escapes through restricted URI template expansion. Do not implicitly lowercase, Unicode-normalize or percent-decode attribute values. Compare canonical outputs by exact byte equality. Avoid double encoding. For the developer alpha, use the [snapshot profile](../registry/SNAPSHOT.md). Supply exactly the declared attributes. Reject non-string values, empty strings and the complete values `.` and `..`. Encode each attribute separately. Only ASCII letters, digits, hyphen, period, underscore and tilde pass through unchanged. For example, raw `a/b%20` becomes `a%2Fb%2520`. Preserve literal template separators. Normalization directives are unsupported in this profile.

## Registry semantics ([ADR-026](../decisions/ADR-026.md))
Definitions serve both deterministic constructors and consumers discovering resource meaning. Include descriptive metadata for the node, authoritative attributes, identity scope and semantics, and supporting references where available. Keep descriptive metadata separate from normative construction inputs, validation, transformations and templates. Descriptive metadata does not change the canonical output or impose runtime enforcement. The exact metadata fields and requiredness remain schema design work.

## Identity
Prefer authoritative stable IDs; support authoritative addresses where stable IDs are unavailable. Physical resource identity and logical shared identity are distinct independently lockable nodes. Logical equivalence requires authoritative or explicitly shared identity, not semantic guessing. Participants select the granularity and agree on definitions, versions and any confidentiality transformation. No registry or provider enforces those agreements.

## Illustrative calendar descriptors
Google calendar collection: provider google.com, calendar_id resolved from API; event: calendar_id plus event_id.
Microsoft calendar collection: provider microsoft.com, mailbox_id plus calendar_id; event: mailbox_id plus immutable_event_id, independent of calendar container to preserve identity across moves within a mailbox.

Provisional examples: idemify:calendar/google.com/collections/{calendar_id}/events/{event_id}; idemify:calendar/microsoft.com/mailboxes/{mailbox_id}/events/{immutable_event_id}. These are not normative encodings.

## Open specification work
Formal descriptor schema, provider authority naming and private instances, canonical encoding and escaping, Unicode and case handling, transformation ordering, missing attributes, alias resolution, versioned test vectors. Cross-provider logical meeting identity and recurring events require careful validation. No live API tests have been run.

## Implemented draft validation profile (not yet normative)

The registry CLI uses JSON Schema 2020-12 and a restricted string-only YAML subset, exact attribute/template variable matching, taxonomy prefix validation, whole-segment simple variables, unreserved literal segments and raw UTF-8 percent encoding. Empty and dot-only attributes are rejected provisionally. Normalization declarations are rejected until the transformation vocabulary is implemented. See registry design rationale for reasons and open decisions. No live API validation or final RIS conformance is claimed.

## Registry distribution ([ADR-028](../decisions/ADR-028.md))

The founding registry uses restricted YAML for authoring and validated deterministic JSON snapshots for SDK consumption. Alternative authoring formats are permitted when they produce conforming JSON data. Export preserves definition semantics; comments and formatting are not semantic inputs. No snapshot version, provenance or distribution metadata changes canonical identifiers. The draft snapshot envelope and deterministic serialization are documented in registry/SNAPSHOT.md; strict parsing parity remains open. No network, central registry service or YAML parser is required at SDK runtime.

[ADR-028](../decisions/ADR-028.md) implementation: conventional YAML sources, offline `idemify registry export --output registry.json`, JSON snapshot SDK loaders and shared CI artifact are implemented in draft. To run SDK conformance locally, export with `--vectors-output registry-vectors` as well. See [snapshot contract](../registry/SNAPSHOT.md). Strict SDK validation parity and permanent release publishing remain pending.
