# Coordinate two coding agents over MCP

Two editor sessions share a disposable `greeting.py`. Each starts a separate [stdio server](server.py) and talks to a different Rust gateway. The SDK uses the [GitHub repository definition](../../registry/taxonomies/source-control/github/repository.yaml) with a synthetic repository ID. The lock covers the whole demo repository. It is deliberately coarse. No GitHub account or real checkout is modified.

## Run the protocol test

Complete the [shared setup](../cross-framework/README.md#run-locally) from the repository root. Keep the same shell.

```sh
"$DEMO_VENVS/mcp/bin/python" examples/coding-agents/run.py
```

CI uses two MCP SDK clients. It checks tool discovery, conflict, rejection of a save without a grant, handoff of the updated source, cancellation and detection of an outside change. Branded editor sessions require separate manual verification.

## Try two clients

```sh
"$DEMO_VENVS/mcp/bin/python" examples/coding-agents/run.py --interactive
```

Keep the session open. Choose two different clients on the same machine. The launcher prints complete commands and JSON for editors A and B using absolute paths. Use A for one client and B for the other. Use a disposable profile or workspace with no existing `idemify-demo` entry. Keep the temporary connection files private.

| Client | Use the printed entry for your editor |
| --- | --- |
| [Claude Code](https://code.claude.com/docs/en/mcp) | Run the `claude mcp add idemify-demo -- …` command from the intended project. |
| [Codex](https://developers.openai.com/codex/mcp/) | Run the `codex mcp add idemify-demo -- …` command in a disposable Codex profile. |
| [Grok CLI](https://docs.grok.com/build/features/mcp-servers) | Run the `grok mcp add idemify-demo -- …` command. |
| [Antigravity](https://antigravity.google/docs/mcp/) | Merge the printed `idemify-demo` entry into the existing `mcpServers` map in `mcp_config.json`. |

Reconnect the clients and confirm each lists `begin_edit` and `finish_edit`. Keep each session connected during the exercise. Use the following prompts in order, within 120 seconds of each reservation.

1. **A** — “Call only the idemify-demo begin_edit tool. Show me the source and keep the reservation.”
2. **B** — “Call only begin_edit. If you get a conflict, stop.” Expect `conflict`.
3. **A** — “Use finish_edit to replace the demo source with `message = "hello from A"`. Do not use shell or native file tools.”
4. **B** — “Call begin_edit again. Show me the new source. Call finish_edit without a replacement to cancel.”

Disconnect both clients and remove the temporary server registrations before pressing Enter in the launcher. Paths expire when the launcher exits.

## Boundaries

Only these tools participate. They accept no file path and never run the supplied code. A session keeps its grant in memory. A disconnected owner can leave the lock held until expiry. Re-read after an uncertain result. The comparison before saving detects an already changed file but cannot fence outside writers between the check and replacement. Native editor writes, shell commands and Git operations can bypass coordination.
