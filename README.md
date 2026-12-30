<p align="center">
  <img src="assets/logo.svg" alt="Idemify logo" width="144">
</p>

# Idemify

**[idemify.org](https://idemify.org/)** · [Get started](#try-it-locally) · [Contribute](#help-shape-idemify) · [View releases](https://github.com/emgould/idemify/releases)

**The Open Resource Coordination Standard**

[![Latest release including prereleases](https://img.shields.io/github/v/release/emgould/idemify?include_prereleases)](https://github.com/emgould/idemify/releases)
[![SDKs for Python, TypeScript, Rust and Go](https://img.shields.io/badge/SDKs-Python%20%C2%B7%20TypeScript%20%C2%B7%20Rust%20%C2%B7%20Go-blue)](sdk/README.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

[![Checks](https://github.com/emgould/idemify/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/emgould/idemify/actions/workflows/check.yml)
[![Coordination demos](https://github.com/emgould/idemify/actions/workflows/coordination-demos.yml/badge.svg?branch=main)](https://github.com/emgould/idemify/actions/workflows/coordination-demos.yml)
[![CodeQL](https://github.com/emgould/idemify/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/emgould/idemify/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/emgould/idemify/badge)](https://scorecard.dev/viewer/?uri=github.com/emgould/idemify)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/19093/badge)](https://www.bestpractices.dev/projects/19093)

**Identify. Authorize. Coordinate.**

Idemify gives agents and applications a common way to **identify the same resource or action across different tools**. With a shared identifier, they can check permissions, share what they’re working on, and coordinate changes.

For example, two assistants can recognize the same meeting even when one uses a calendar API and the other uses an MCP connector. Your app can use the meeting’s identifier to [request approval for a single change](examples/authorization/README.md). If both assistants try to reschedule it at once, they can use that same identifier to [take turns](#coordinate).

Our goal is a **free, open, community-driven standard** that works across operating systems, languages, and vendors. Teams can define their own resources and choose their coordination provider. No central Idemify service is required.

**[Explore Examples](#reference-implementations)** · [How to prevent two AI agents from editing the same file](docs/agent-coordination.md) · [Agent instructions](AGENTS.md) · [Portable skill for Codex and Claude Code](.agents/skills/idemify/SKILL.md)

[![Many agents. One language. Four bots use shared Idemify URIs to identify a send action, a file and a calendar event. Watch the film.](assets/idemify-agents.gif)](assets/idemify.mp4)

**[Watch or download the film (MP4)](assets/idemify.mp4)**

The film illustrates possible integrations. Product names and logos belong to their respective owners. Their appearance does not imply endorsement or affiliation.

**Idemify is a founding draft.** You can [try resource identification today](#try-it-locally). For activity sharing and exclusive access, [run the optional Rust example](#try-coordination-locally).

**[Try the interactive demo locally](site/README.md)** · Approve a meeting change, switch agents to test its scope, or watch two agents take turns editing a file. The handoff is a browser simulation. For a real lock with competing writers, [run the etcd example](examples/etcd/README.md).

## How agents coordinate across tools

An agent using an API and a bot using an MCP connector can work on the same file, task, or calendar event. How do they know when their changes might conflict?

Suppose your meeting starts at 10 AM. One assistant wants to move it to 11 AM. Another wants noon. Both have permission to edit the event, and each could overwrite the other’s change.

### Identify

One assistant uses a calendar API. The other uses an MCP connector. Both look up the calendar ID and event ID, then apply the same [event definition](registry/taxonomies/calendar/google.com/event.yaml). Each independently constructs the same key, even if the meeting title or time changes.

### Authorize

The host can allow reading, ask before rescheduling and deny deletion. A user can approve the exact change once or allow the same agent to reschedule that event for the session. Another meeting or another agent requires a separate decision. Idemify supplies the resource ID. The host enforces the rule and the calendar provider still checks its own permissions.

### Observe

An assistant can declare what it plans to do under that key. The other can see the declaration and reconsider its plan. Both can keep working. For example, two coding agents can share activity on a repository while one changes sign-in and the other writes tests.

### Coordinate

When changes must happen one at a time, both assistants request exclusive access to the meeting key. Suppose the first gets the lock and moves the meeting to 11 AM. The second sees that the key is busy. It can reread the calendar and decide whether noon still makes sense.

The assistants decide what to do. The coordination provider decides who holds the lock. An activity declaration alone never blocks a change.

## Define your own resources

A film studio’s booking system calls a camera “Camera 7.” Its inventory app scans a barcode. The studio can define equipment by company ID and inventory number. Once both apps resolve those values, they can identify the same camera.

The studio can keep that definition private, share it with partners, or propose it for the community registry. Teams can use agreed definitions offline without waiting for central approval.

[Browse 32 draft definitions across six taxonomies](registry/CATALOG.md) · [Explore more use cases](USE-CASES.md)

## How it fits together

The two specifications can be adopted independently.

| Component | What it does |
|---|---|
| [Resource Identification Specification (RIS)](specifications/RESOURCE-IDENTIFICATION.md) | Describes how to turn authoritative attributes into a stable key using a [registry](registry/README.md) definition. This works locally. |
| [Coordination Protocol Specification (CPS)](specifications/COORDINATION-PROTOCOL.md) | Describes how participants can declare activity, watch a key, or request exclusive access. Participants can also supply their own agreed keys. |

For coordination, participants must agree on the key, the namespace, and the same authoritative provider. They can operate that provider themselves or choose a shared operator. Each application still reads and updates the underlying resource through its own connector.

Only cooperating participants honor a lock. Outside writers can still make changes, and a lock cannot guarantee that an external action happens exactly once. See the [architecture](ARCHITECTURE.md) and [security model](SECURITY.md).

## Reference implementations

**[Run MCP and LangGraph against one lock](examples/cross-framework/README.md)** · [View automated test results](https://github.com/emgould/idemify/actions/workflows/coordination-demos.yml)

Without coordination, both tools rename the same synthetic file. With coordination, MCP holds the lock and LangGraph gets a conflict before it can write. A fresh attempt succeeds after release.

### Coordination providers

| Provider | What to try |
| --- | --- |
| [Rust + SQLite](examples/cps-server/README.md) | Run one server with Cargo or Docker. Watch a second client declare activity while the first holds a lock. |
| [Rust + etcd](examples/etcd/README.md) | Race 16 requests through two independent gateways sharing one etcd member. Check that exactly one wins, then test expiry and recovery. |

Both providers demonstrate the [draft HTTP binding](specifications/CPS-HTTP.md). The etcd example supports time-limited exclusive locks, inspection and release. Neither example demonstrates distributed failover or carries production certification.

### Framework and tool integrations

Idemify maintains these examples independently. Inclusion does not imply vendor endorsement. Automated tests use synthetic edits.

| Integration | Language or format | What it demonstrates |
| --- | --- | --- |
| [Corporate governance](examples/governance/README.md) | Python | Compare three roles across shared and company-specific actions using an experimental taxonomy. |
| [Email allowlist](examples/mail-approval/README.md) | Python + MCP | Check To, Cc and Bcc. Ask once or block the whole message when anyone is unlisted. |
| [Access control and elicitation](examples/authorization/README.md) | Python + MCP | Ask for one change or remember a decision scoped to the agent, action and event. |
| [MCP](examples/mcp/README.md) | Python | Check the lock inside a tool served over stdio. |
| [LangGraph](examples/langgraph/README.md) | Python | Route a conflicting edit to a separate graph branch. |
| [CrewAI](examples/crewai/README.md) | Python | Guard a tool call without running a model. |
| [Hermes Agent](examples/hermes/README.md) | Python | Load a Hermes plugin and dispatch a guarded rename while MCP holds the file lock. |
| [Coding agents](examples/coding-agents/README.md) | MCP over stdio | Try a shared edit with Claude Code, Codex, Grok CLI or Antigravity. CI tests two MCP sessions independently of the branded clients. |
| [OpenClaw](examples/openclaw/README.md) | JavaScript | Register and invoke a plugin tool in a test harness. |
| [Microsoft Agent Framework](examples/microsoft-agent-framework/README.md) | Python | Distinguish a Graph DriveItem from a Google file with the same local ID. |
| [Google Workspace CLI](examples/google-workspace-cli/README.md) | Python | Preview a Drive update with `gws --dry-run` after acquiring a lock. |
| [n8n](examples/n8n/README.md) | Workflow JSON + Python | Import a workflow and run a guarded rename through a local HTTP bridge. |
| [Phanify](examples/phanify/README.md) | Python | Reserve a Drive file before starting an agent chat over MCP. |

In the [governance example](examples/governance/README.md), the Gmail and Microsoft Graph connectors use different commands to send email. Both map to `idemify:action/mail/send`, so one policy can cover both tools.

## Try it locally

**Developer alpha.** [Install from a release bundle](RELEASE.md) when available, or start from a checkout with Python 3.10+ and a virtual environment. The steps below use no provider credentials.

Experimental [SDKs for Rust, Python, TypeScript, and Go](sdk/README.md) build identifiers from the same JSON snapshot. To try Python, run these commands from the repository root in a virtual environment.

```sh
python -m pip install -e tools/registry
idemify registry export --output registry.json
PYTHONPATH=sdk/python python - <<'PY'
from idemify import Registry

registry = Registry.load("registry.json")
key = registry.identify(
    "calendar", "google.com", "event",
    {"calendar_id": "alice@example.com", "event_id": "abc123"},
)
print(key)
PY
```

Both connectors would produce this key from the same sample IDs.

```text
idemify:calendar/google.com/collections/alice%40example.com/events/abc123
```

This example runs locally with synthetic values. It does not access Google Calendar or acquire a lock. See the [registry CLI](tools/registry/README.md) for validation and testing.

[Use a coordination client](sdk/CPS.md) in Python, Go, Rust or TypeScript to acquire a lock, declare activity or watch a key. Start with the [local SQLite server](examples/cps-server/README.md) to try all three.

## Help shape Idemify

Start with the [contribution guide](CONTRIBUTING.md) or [browse open issues](https://github.com/emgould/idemify/issues). You can help without writing code.

- **Report a bug or share a use case.** [Open an issue](https://github.com/emgould/idemify/issues/new) with a small example, what you expected and what happened. Use synthetic data. [Report security concerns privately](SECURITY.md).
- **Fix a bug, improve the docs or add a test.** Fork the repository, make the change on a branch and open a pull request. Routine fixes can go straight to review.
- **Propose a change to the standard.** [Start a discussion in an issue](https://github.com/emgould/idemify/issues/new) before changing shared rules, top-level taxonomies, existing identifiers or governance. Explain which clients would be affected.

### Contribute to the registry and SDKs

**What resource should two independent tools be able to recognize?** Start with a real example of how each tool refers to it. Use synthetic data when sharing examples.

- [Become a Provider Steward](GOVERNANCE.md#how-to-participate) to approve compatible changes for your own API. Community contributions are welcome whether or not a provider participates.
- [Propose a definition](registry/CONTRIBUTING.md) and include cases that should produce the same key and cases that must stay distinct.
- [Test an SDK](sdk/README.md) against the shared examples and report any differences across languages.
- [Review the provider requirements](specifications/PROVIDER-CONFORMANCE.md) and suggest how to test contention, expiry, or recovery after a failure.

[Eric Gould](https://github.com/emgould) founded Idemify and serves as its [Founding Steward](GOVERNANCE.md).

Idemify is designed to be vendor-neutral. The code, registry and specifications are [MIT licensed](LICENSE). See the [release checklist](LAUNCH.md) for open work.

[Founding manifesto](MANIFESTO.md) · [Roadmap](ROADMAP.md) · [Governance](GOVERNANCE.md) · [Design decisions](decisions/DECISIONS.md) · [Related work](RELATED-WORK.md)
