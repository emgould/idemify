# CrewAI tool

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

Install with `bash examples/cross-framework/install.sh crewai`. The [decorated tool](run.py) uses the same file identity as the MCP server. Calling the tool directly tests the write boundary without an LLM or a crew scheduler.

```sh
python examples/cross-framework/run.py crewai
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
