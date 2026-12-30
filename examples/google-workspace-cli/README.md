# Google Workspace CLI dry run

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

Use the community `gws` CLI version 0.22.5 on PATH. The [wrapper](run.py) requests `drive files update --dry-run` with a temporary home and checks the generated PATCH method, resource and body. The CLI can download Google’s public discovery document. It receives no CPS bearer or Google credentials. The edit log records a successful preview.

```sh
python examples/cross-framework/run.py google-workspace-cli
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
