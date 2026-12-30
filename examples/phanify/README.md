# Reserve a Drive file before a Phanify chat

Two independent controllers may ask different agents to rename the same file. This example reserves the file before starting a Phanify chat. A competing request stops on HTTP 409 before it can create a chat or send a message. Use the same namespace, authority and registry snapshot in every controller.

This is a client-side example. The agent receives a request in natural language. It may decline, ask for approval or perform a different action. Phanify's own permissions and approvals still apply. Direct chats, native Drive calls and other clients can bypass this adapter. A completed turn confirms a reply only. Check the actual Drive result separately.

## Safe preview

Use Python 3.11+ in a virtual environment. From the repository root run:

```sh
python -m pip install ./sdk/python ./tools/registry -r examples/phanify/requirements.txt
idemify registry export --output registry.json
python examples/phanify/drive.py --agent Fixture --file-id abc --name demo.txt
```

The preview prints `idemify:file/google.com/items/abc` without contacting Phanify, Drive or the coordination server. It uses the Drive item ID, so duplicate names and renames do not affect the key. Supply a trusted snapshot and the authoritative ID of an existing file. This example restricts IDs to letters, numbers, underscore and hyphen.

## Optional live use

1. Start the [CPS example](../cps-server/README.md) and retain CPS_NAMESPACE and CPS_TOKEN in the caller's environment. Set CPS_URL to its origin, such as `http://127.0.0.1:8080` for local testing. The provider sees the key including the file ID. No filename, chat message or agent name is included in the CPS payload.
2. Enable MCP Access in Phanify. Use its multi-agent setup. Set PHANIFY_BINARY to the trusted absolute path to phanify-server, and PHANIFY_AGENT_PORT and PHANIFY_AGENT_TOKEN_FILE to the values from Phanify. Only the adapter launched by Phanify's binary reads that token file. Use an agent with permission to update the intended file. Select its exact list_agents name.
3. Preview with the real values. Adding `--execute` starts a **production chat that can change a real file**, use memory and incur model charges. The filename and file ID are command-line arguments. Avoid sensitive names in shared environments. Use a disposable test file first.

```sh
python examples/phanify/drive.py --agent "$AGENT_NAME" --file-id "$DRIVE_FILE_ID" --name demo.txt --execute
```

## Outcomes

- Exit 0 means preview completed or the agent replied. The adapter prints the unverified reply as a JSON string. A failed release is reported separately.
- Exit 2 means a competing lock prevented the handoff. A failed authority or invalid input also prevents dispatch.
- Exit 1 means the attempt could not be confirmed. Check the chat, file and lock before trying again. A timeout, failed turn, or clarification request after dispatch leaves the lock to expire. There is no automatic resend.
- The adapter polls the same message for up to ten minutes. Browser approvals stay with the user. The lock has a 30-minute TTL and no renewal. A stopped client or an agent working past expiry can leave an uncertain outcome. There is no exactly-once guarantee.

## Verify without credentials

Run the following after the preview setup. The test starts a real Rust server with a temporary database and a simulated stdio MCP agent. A second client tries the same key before, during and after the chat. The test never opens a real Phanify session or uses Drive credentials.

```sh
cargo build --manifest-path examples/cps-server/Cargo.toml --locked
RUN_CPS_SERVER=1 python examples/phanify/test_drive.py -v
```
