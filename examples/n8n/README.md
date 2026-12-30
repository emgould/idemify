# n8n workflow

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

Use the n8n 2.21.0 CLI on PATH. The [runner](run.py) imports [workflow.json](workflow.json) into a disposable profile and executes it with a random loopback port. A manual trigger calls a [local bridge](bridge.py) that accepts only the sample input. The response contains just the outcome, keeping grants out of execution history. The workflow file defaults to port 8787 for a local bridge. The automated run supplies the shared snapshot and temporary credentials. Only run this on an isolated host.

```sh
python examples/cross-framework/run.py n8n
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).

## Keeping the CLI reproducible

CI copies the [manifest](ci/package.json) and lockfile to an empty directory and runs `npm ci --ignore-scripts --legacy-peer-deps --no-audit --no-fund`. It installs the SQLite native binding separately. This keeps the workflow and the CLI dependency tree independent of the consuming project's packages. For updates, regenerate the lockfile with the same peer dependency setting and run the import, conflict and release checks before committing both files.
