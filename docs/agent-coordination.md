# How to prevent two AI agents from editing the same file

An MCP tool renames a Google Drive file while a second agent updates it through the Drive API. Their tool names, paths and request IDs differ. Both connectors can still resolve the same Drive file ID **before** making a change.

Use Idemify when independent writers need a shared resource identity. If you only need to deduplicate retries of one API call, start with that API's idempotency mechanism. For a workflow that needs both protections, use a resource key for contention and a separate operation ID for retries.

## Check identity offline

From the repository root in a Python virtual environment, export the [registry](../registry/SNAPSHOT.md) and run this synthetic example. No Google account, network service or model is involved in the identity check.

```sh
python -m pip install -e tools/registry
idemify registry export --output registry.json
PYTHONPATH=sdk/python python - <<'PY'
from idemify import Registry

registry = Registry.load("registry.json")
item = registry.definition("file", "google.com", "item")
print(list(item.attributes))

mcp = {"name": "Budget", "file_id": "abc"}
api = {"name": "Budget 2027", "id": "abc"}
copy = {"name": "Budget", "id": "xyz"}
a = item.identify({"file_id": mcp["file_id"]})
b = item.identify({"file_id": api["id"]})
c = item.identify({"file_id": copy["id"]})
assert a == b == "idemify:file/google.com/items/abc"
assert a != c
print(a)
PY
```

A rename preserves identity. A same-name copy has a different key. For a shortcut, resolve the target ID when editing the target and use the shortcut ID when editing the shortcut itself. Pass raw strings to the SDK. If lookup raises `RisError` or the target is unclear, stop and surface the error.

For deployment, pin a reviewed snapshot and distribute it to both connectors. Browse the [catalog](../registry/CATALOG.md) or call `registry.selectors()` to find other definitions. See the [SDKs](../sdk/README.md) for Go, Rust, TypeScript and Python.

## Demonstrate contention

Run [Start locally](../examples/cps-server/README.md#start-locally) to launch the Rust and SQLite server and run `python3 demo.py`. The demo uses the literal key printed above. It simulates two writers without changing a real file.

| Step | Result | What the connector should do |
| --- | --- | --- |
| A acquires the key | HTTP 201 | Keep the ownership token private and check grant validity before writing. |
| B requests the same key | HTTP 409 | Skip the write. B may still declare activity. |
| A releases and B acquires again | HTTP 201 | Re-read the file and check that B's proposed edit still makes sense. |

The [HTTP test](../examples/cps-server/test_http.py) also races 16 requests and expects one grant and 15 conflicts. The same key in another namespace can be acquired independently.

**How global is the lock?** All participating writers must use the same authority, namespace and key. A shared registry alone provides no exclusion. The example uses one server. It has no distributed failover. An external editor can bypass the protocol, and an expired lease cannot cancel a write already in flight. Use target-side version checks or fencing where available.

See [coordination clients](../sdk/CPS.md) for acquire, retry and release, and the [MCP adapter](../examples/phanify/README.md) for a guarded rename.

## Bring this into another project

Repository instructions apply where they are loaded. To evaluate Idemify elsewhere, review the [portable skill](../.agents/skills/idemify/SKILL.md) and copy its directory into the consuming project's `.agents/skills/idemify/` for Codex or `.claude/skills/idemify/` for Claude Code. Keep existing instructions intact. Alternatively, give a chat or coding assistant with repository access this prompt.

> Review two paths that can write the same resource in this project. Using https://github.com/emgould/idemify as a draft reference, show how both paths resolve the same key and where each would acquire and release a lock. Identify bypasses and uncertain outcomes. Propose a synthetic contention test. Do not call live APIs or change production data.
