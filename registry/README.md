# Idemify Registry
Draft 0.1

**[Browse the taxonomy catalog](CATALOG.md)** — all supported resource definitions, grouped by taxonomy and provider. Run `idemify registry catalog` for a local tree view.

The registry is a community-maintained collection of declarative taxonomy definitions, provider identity rules and conformance vectors. Anyone may fork, extend or maintain private definitions under the [MIT license](../LICENSE). No central approval or runtime dependency is required.

Definitions describe node types, authoritative attributes, identity semantics, normalization and canonical construction. They do not prescribe provider APIs, authentication, connector mappings or executable resolution. Harnesses obtain attributes; constructors transform them deterministically.

Each node is independently addressable. Registry compatibility and version selection are agreements among participants, not enforcement responsibilities of the registry or lock provider.

The active standalone definitions are draft, not normative. A draft schema and CLI exist; transformation vocabulary remains open. Cache definitions locally and pin agreed versions. See the [contribution workflow](CONTRIBUTING.md).

See the [registry design rationale](DESIGN-RATIONALE.md) for the proposed field set, deliberate exclusions, standalone definition layout, versioning and reasons for each choice.

See [contribution workflow](CONTRIBUTING.md) for local edits, private forks, issues and pull requests. See [developer CLI](../tools/registry/README.md) for validation and contribution preparation. 

See [workspace acceptance exercise](WORKSPACE-VALIDATION.md) for draft Google and Microsoft coverage and unresolved identity semantics.

## Authoring and distribution

[ADR-028](../decisions/DECISIONS.md#adr-028--separate-registry-authoring-from-portable-distribution) establishes restricted YAML source definitions and validated deterministic JSON snapshots for SDK consumption. Local and private registries can export offline; no central service is required. Export tooling and snapshot-based SDK loading are implemented in draft.

ADR-028 implementation: conventional YAML sources, offline `idemify registry export --output registry.json`, JSON snapshot SDK loaders and shared CI artifact are implemented in draft. To run SDK conformance locally, export with `--vectors-output registry-vectors` as well. See [snapshot contract](SNAPSHOT.md). See [release assets](../RELEASE.md) for versioned snapshots and checksums.
