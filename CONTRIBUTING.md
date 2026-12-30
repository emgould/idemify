# Contributing to Idemify

Use synthetic resources and remove tokens, account identifiers, chat content and private logs from examples. Follow [the security guide](SECURITY.md) for confidential reports.

1. For routine work, open a pull request directly. For changes to shared standards, the top-level taxonomy, governance or existing identities, first open an issue describing the problem, affected clients and expected result. For a definition, follow the [registry guide](registry/CONTRIBUTING.md).
2. Make changes on a branch. Add a failing example for a bug and a shared positive and negative case for behavior common to SDKs. Document changes to identity, compatibility and recovery. Record architectural decisions in [the decision log](decisions/DECISIONS.md).
3. Run the [SDK checks](sdk/README.md) for affected languages and [interoperability tests](sdk/CPS.md) for coordination changes. Submit a pull request with the behavior, tests and any unverified assumptions. Request approval from the relevant [maintainer](GOVERNANCE.md#maintainers) or [Provider Steward](GOVERNANCE.md#provider-stewardship). For shared changes, follow the [public discussion process](GOVERNANCE.md#how-decisions-are-made).

Contribute only material you have the right to offer under the [MIT license](LICENSE).

## Quality checks

Run the affected SDK tests and address compiler and static analysis warnings
before merging. For TypeScript, run `npm ci && npm test` in `sdk/typescript`.
For Go, run `go vet ./...` and `go test ./...` in `sdk/go` after exporting
the registry and vectors. Explain any justified exception next to the code.

If a static or dynamic analysis tool reports a potential vulnerability, follow
[SECURITY.md](SECURITY.md). Prioritize confirmed medium or higher severity
issues, add regression tests, and resolve them before releasing affected code.
