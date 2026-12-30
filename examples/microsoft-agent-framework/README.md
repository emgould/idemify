# Microsoft Agent Framework and Graph

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

Install with `bash examples/cross-framework/install.sh microsoft-agent-framework`. The [tool](run.py) receives the source drive and item IDs. It can write while a Google file with the same local ID is locked. A second lock on the exact Microsoft item must block it. This checks Graph identity with synthetic inputs.

```sh
python examples/cross-framework/run.py microsoft-agent-framework
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
