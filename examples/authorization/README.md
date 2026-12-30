# Approve a meeting change over MCP

Can an assistant move one meeting without getting permission to edit your whole calendar? Run a real MCP client and server over stdio with a synthetic calendar. No model, cloud account, CPS provider or external write is involved.

## Try it

From the repository root in a Python 3.12 virtual environment, run the following in a POSIX shell.

```sh
python -m pip install -e tools/registry -r examples/mcp/requirements.txt
idemify registry export --output registry.json
python examples/authorization/run.py --interactive
```

Enter **once** to move Quarterly Board Review from 10:00 to 11:00 UTC. A second move to 12:00 requires a new decision. Alternatively, choose **session** on the first request. The second move then proceeds without another prompt. Team Planning still requires its own decision. Choose **deny** or **cancel** to leave it unchanged. Deletion is always blocked.

## What the host enforces

[The server](server.py) binds this single trusted client to Agent A. [The policy](policy.py) resolves a known synthetic event through the Python SDK using its calendar ID and event ID. It never accepts an agent name, grant or URI from the tool call.

| Action | Rule |
| --- | --- |
| Read a known meeting | Return its current time to a recognized agent. |
| Reschedule | Ask through MCP unless an exact session grant exists. |
| Delete, unknown action or unknown target | Deny without prompting. |

For the board meeting the session key is the tuple of Agent A, reschedule and `idemify:calendar/google.com/collections/work/events/board`. Changing any element prevents reuse. A one-time choice applies only to the immutable pending proposal. It produces no reusable token. The server checks the event revision and revocation counter again after the prompt. On a stale request, the caller must start over. The revoke tool clears all grants for this process. Exiting the process clears the calendar and all decisions.

The [client](run.py) returns an MCP form response. Only explicit acceptance with a recognized scope permits a move. A missing callback, invalid response, timeout, cancellation or decline cannot authorize a write. The scripted client is a test fixture. Use a trusted host UI in production and keep that decision out of model control.

## Test it

```sh
PYTHONPATH=sdk/python python -m unittest discover -s examples/authorization -v
python examples/authorization/run.py
```

The tests cover two trusted identities, revocation while a prompt is open, changed events and invalid responses. The scripted MCP session also reads back the synthetic state after rejection. The [site](../../site/README.md) illustrates the same decisions locally with two selectable agents.

## Boundaries

RIS names the resource. The application owns the policy and the user interaction. Nothing here changes the registry or the coordination protocol. URI prefixes grant no inherited rights. A lock cannot authorize an operation.

A real integration must authenticate the principal, isolate tenants and connections, confirm provider permissions, and use conditional writes against the reviewed version. If a shared lock is needed, acquire it after approval, revalidate state and permissions, then release after the write. Other tools that bypass this host remain outside its control. This demo has one process and one event loop. It does not enforce permissions across independent clients.
