# n8n workflow

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

Use the n8n 2.50.22 CLI on PATH. The [runner](run.py) imports [workflow.json](workflow.json) into a disposable profile and executes it with a random loopback port. A manual trigger calls a [local bridge](bridge.py) that accepts only the sample input. The response contains just the outcome, keeping grants out of execution history. The workflow file defaults to port 8787 for a local bridge. The automated run supplies the shared snapshot and temporary credentials. Only run this on an isolated host.

```sh
python examples/cross-framework/run.py n8n
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).

## Run the CI image on Linux

After the shared setup, run from the repository root on a disposable Linux host with Docker.

```sh
(
  export PATH="$PWD/examples/n8n/ci:$PATH"
  n8n --prepare-demo
  python examples/cross-framework/run.py n8n
)
```

The [CI wrapper](ci/n8n) pulls the official n8n image by digest before MCP takes the lock. It checks the CLI version and uses that same local image for import and execution. Both commands share only the runner's disposable n8n profile. The container runs as the invoking non-root user. It receives no repository mount, Docker socket, or gateway credentials. Linux host networking allows access to the loopback bridge and other host services, so use an isolated runner.

The image contains third-party dependencies. Review upstream security advisories and scan the image when updating the version and digest together. Run both demo assertions before merging an update.
