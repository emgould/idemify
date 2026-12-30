# Two tools, one file

An MCP server and a LangGraph node each rename the same synthetic Google Drive file. First both unguarded edits reach the write log. Then MCP holds the lock through one Rust gateway while LangGraph tries the other. LangGraph must report a conflict without writing. After MCP releases, a fresh invocation must write exactly once.

[View the GitHub Actions runs](https://github.com/emgould/idemify/actions/workflows/coordination-demos.yml) or [read the workflow](../../.github/workflows/coordination-demos.yml). Each integration runs separately there to make the results easy to inspect.

## Run locally

Use a clean checkout on Linux or macOS with Python 3.12, stable Rust and etcd v3 on PATH. No accounts, model calls or API keys are needed. Run from the repository root in a Python virtual environment. Keep Python assertions enabled.

```sh
python -m pip install ./tools/registry
idemify registry export --output registry.json
cargo build --locked --manifest-path examples/etcd/Cargo.toml
export PYTHONPATH="$PWD/sdk/python:$PWD/examples/etcd:$PWD/examples/cross-framework"
export DEMO_VENVS="$(mktemp -d)"
bash examples/cross-framework/install.sh mcp langgraph
python examples/cross-framework/run.py
```

The [runner](run.py) starts a disposable etcd member, two gateways and independent tool processes. It passes generated credentials only to the test processes that need them. A temporary JSONL log represents committed edits. A gate keeps MCP's grant active while competitors run. Each scenario checks both the returned outcome and the log. A conflict is a handled outcome. The runner issues a new request after release. No client silently retries a write.

## Try another stack

Add the dependencies below and pass one or more names to the runner. Each run requires MCP. The unguarded comparison runs when you select LangGraph.

| Argument | Additional setup | What executes |
| --- | --- | --- |
| [langgraph](../langgraph/README.md) | Included above | Compiled graph with a conflict branch |
| [hermes](../hermes/README.md) | Python 3.14 and `bash examples/hermes/install.sh` | Hermes plugin discovery and tool dispatch |
| [crewai](../crewai/README.md) | `bash examples/cross-framework/install.sh crewai` | Decorated CrewAI tool |
| [microsoft-agent-framework](../microsoft-agent-framework/README.md) | `bash examples/cross-framework/install.sh microsoft-agent-framework` | Graph DriveItem tool and independent identity control |
| [openclaw](../openclaw/README.md) | Build the TypeScript SDK with Node 24 | Plugin registration contract and tool execution |
| [google-workspace-cli](../google-workspace-cli/README.md) | Community gws 0.22.5 on PATH | Validated dry-run PATCH |
| [n8n](../n8n/README.md) | n8n 2.50.22 CLI on PATH or the Linux Docker wrapper | Local workflow import and execution |

```sh
python examples/cross-framework/run.py langgraph hermes crewai openclaw microsoft-agent-framework google-workspace-cli n8n
```

For a pair of interactive editors, try the [coding agent sandbox](../coding-agents/README.md). It uses the same gateways and the repository definition in the registry.

## Adapting the pattern

See the [MCP tool](../mcp/server.py), [shared Python guard](guard.py) and [TypeScript equivalent](../openclaw/index.mjs). Resolve authoritative resource IDs before acquiring. Every writer must agree on the snapshot, key, authority and namespace. A path through an unguarded connector bypasses coordination.

The examples are MIT licensed. They exercise bounded synthetic writes and use no live Drive or Graph mutations. For a real connector, check authorization, re-read the resource after acquiring, validate its version at write time and account for lease expiry. The example stops on uncertain outcomes and leaves the finite grant to expire. For recovery retain retry keys securely, follow [CPS retry rules](../../sdk/CPS.md) and reconcile external effects. This is a demonstration of mutual exclusion among participants, with no exactly-once guarantee.
