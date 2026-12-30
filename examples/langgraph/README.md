# LangGraph file update

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

The [compiled graph](run.py) routes a blocked update to a defer node. It returns the conflict to the caller, which can re-read the file before a later attempt. No model is needed.

```sh
python examples/cross-framework/run.py langgraph
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
