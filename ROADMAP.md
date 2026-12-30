# Idemify roadmap

The first release target is **v0.1.0-alpha.1**. The developer alpha will let independent teams test resource identity and coordination across tools. APIs and registry definitions can still change.

## Available in source

| Area | What you can verify today |
| --- | --- |
| Resource identification | Browse the [taxonomy catalog](registry/CATALOG.md), export YAML definitions to a deterministic JSON snapshot and construct keys locally. |
| SDKs | [Python, TypeScript, Rust and Go](sdk/README.md) construct identifiers and exercise all eight [coordination operations](sdk/CPS.md) against a shared authority. |
| Corporate governance pilot | [Shared and private actions](examples/governance/README.md) demonstrate host policy. Review fixed definitions and propose the taxonomy publicly before adoption. |
| Outbound mail | [Email allowlist](examples/mail-approval/README.md) checks exact recipient IDs before a simulated send, including hidden copies. |
| Access control and human approval | [MCP elicitation](examples/authorization/README.md) demonstrates host policy with one-time and revocable session approvals for synthetic meetings. |
| Single-server coordination | The [SQLite provider](examples/cps-server/README.md) demonstrates the draft HTTP contract, including batch locks, activity, observation and recovery. |
| Shared exclusive locks | [Two Rust gateways](examples/etcd/README.md) share one etcd member. Sixteen contenders must produce one grant. Tests cover replay, expiry and stale release. The gateway supports finite exclusive locks, inspection and release. |
| Frameworks and workflows | [Cross-framework tests](examples/cross-framework/README.md) exercise MCP, LangGraph, CrewAI, Hermes Agent, Microsoft Agent Framework, the OpenClaw plugin contract, a Google Workspace CLI dry run and an imported n8n workflow. |
| Coding agents | The [coding sandbox](examples/coding-agents/README.md) coordinates two MCP sessions editing one temporary file with a repository-wide key. It includes setup for Claude Code, Codex, Grok CLI and Antigravity. |
| Phanify | The [adapter](examples/phanify/README.md) reserves a Drive file before requesting a rename. Tests use a simulated agent and a real test authority. |

Review [Checks](https://github.com/emgould/idemify/actions/workflows/check.yml) for SDK interoperability, server tests and packaging. [Coordination demos](https://github.com/emgould/idemify/actions/workflows/coordination-demos.yml) reports the outcomes of the synthetic contention scenarios. Only writers using the same key, namespace and authority participate.

## Alpha launch

- Complete the [launch checklist](LAUNCH.md). Verify both workflows against the clean launch commit. Publish the tagged registry snapshot, SDK archives, checksums, reproducible instructions, limitations and a private disclosure channel.
- Publish the getting-started guide, registry explorer, implementation gallery and demo links on idemify.org. Keep the [registry](registry/README.md) and SDK examples in sync with the release.
- Invite maintainers to reproduce an example in their own stack. Record feedback on missing definitions, adoption barriers and conflicting resource identities. Keep independent examples distinct from vendor endorsements.

## Beta criteria

- **Provider identity.** Validate Google and Microsoft IDs with live accounts and disposable resources. Cover aliases, transfers, shared targets, recurring meetings and unrelated objects.
- **Agent behavior.** Run the [Hermes plugin](examples/hermes/README.md) in a model-driven session and the OpenClaw plugin in its host. Verify Phanify results independently against provider state. Track native integration separately.
- **Coding clients.** Test Claude Code, Codex, Grok CLI and Antigravity in pairs. Record client versions, reconnect behavior, lease expiry and edits that bypass MCP. Evaluate finer-grained identity for branches, worktrees and files before adding shared definitions.
- **Provider resilience.** Compare independent implementations under disconnects, restart, lost receipts and stale ownership. Exercise multi-member etcd failover and quorum loss. Document unsupported operations and where downstream systems can reject stale writes.
- **Compatibility.** Stabilize SDK interfaces, registry migration and recovery semantics with adopters. Review [governance](GOVERNANCE.md) and stewardship needs before beta.

## Before 1.0

Publish the compatibility and migration policy, agreed conformance criteria, maintainer responsibilities and operational limits. Review security disclosures, independent implementation evidence and unresolved failure modes before declaring stability.
