# Registry contribution workflow

The public registry is intended to be distributed through GitHub releases and Git snapshots, initially in this repository. Use local copies, mirrors or private forks offline; no central approval is needed to use a definition. The registry uses the [MIT license](../LICENSE). See [governance](../GOVERNANCE.md) for the founding process.

1. Clone or fork the registry and pin the starting commit.
2. Add or edit a standalone definition. Explain the authoritative identity attributes, scope, aliases and provider documentation. Do not include credentials or actual private resource data.
3. Add positive and negative test vectors. Validate schema and deterministic construction when tooling is available; distinguish synthetic tests from live provider evidence.
4. Adopt the local definition immediately if appropriate. Participants must agree on keys before relying on coordination; changes to identity rules can change keys.
5. To contribute upstream, submit the definition, vectors and rationale in a pull request. Start with a [public issue](../GOVERNANCE.md#how-decisions-are-made) for a new top-level taxonomy or a change to existing identities.

## Who approves a registry change

Check the [active delegations](../GOVERNANCE.md#how-to-participate). Name the affected selectors in the pull request and show whether any existing keys change. Within an active delegation, the Provider Steward can approve compatible changes directly. Otherwise request a registry maintainer. Anyone may contribute in either case.

If a change alters which resources share a key, follow the [identity migration safeguards](../GOVERNANCE.md#protecting-existing-identities) even when the provider supplied the correction. Include a pair of previously equivalent or distinct inputs and their expected keys before and after migration. Keep stewardship claims out of the YAML and snapshot.

## Tools

Developer-preview CLI: registry clone, new, validate, test, diff, contribute. See [commands](../tools/registry/README.md). Contribute validates and prepares a manual issue or PR; it does not submit one. Contribution must be explicit and authorized; never upload private definitions or data automatically. No registry server or runtime dependency is required.

[ADR-028](../decisions/ADR-028.md) implementation: conventional YAML sources, offline `idemify registry export --output registry.json`, JSON snapshot SDK loaders and shared CI artifact are implemented in draft. To run SDK conformance locally, export with `--vectors-output registry-vectors` as well. See [snapshot contract](SNAPSHOT.md). See the [release guide](../RELEASE.md) for snapshot distribution.

After adding, changing or removing definitions, regenerate the catalog with `idemify registry catalog --markdown > registry/CATALOG.md`. CI checks it against validated source definitions. The catalog is a derived view, never an identity input.
