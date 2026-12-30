# MCP over stdio

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

The [client](run.py) starts a real FastMCP [server](server.py), initializes the session and calls `rename_file`. The caller supplies only a file ID and new name. The server owns the credentials and checks the lock inside the tool. It holds the grant while the other process tries to write.

```sh
python examples/cross-framework/run.py langgraph
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
