# Hermes Agent and MCP

A [Hermes plugin](idemify-demo/__init__.py) registers `idemify_rename`. It uses the same [guard](../cross-framework/guard.py) as the MCP tool. The tool only receives a synthetic Drive ID and name. The controller supplies credentials outside the tool arguments.

Complete the [shared setup](../cross-framework/README.md#run-locally). Keep Python 3.12 for the runner. The installer uses a separate Python 3.14 interpreter for the [Hermes v1.1.2 source](https://github.com/NousResearch/hermes-agent/tree/v1.1.2). Set `HERMES_PYTHON` to its absolute path if `python3.14` is unavailable on PATH.

```sh
bash examples/hermes/install.sh
python examples/cross-framework/run.py hermes
```

The installer verifies the source archive and installs it in editable mode inside the demo environment. The [driver](run.py) copies the plugin into an isolated Hermes home and enables it in that profile. Hermes discovers the tool and dispatches it through its tool registry. No model, existing profile or live Drive account is involved.

1. MCP holds the file lock through gateway A.
2. Hermes tries the same file through gateway B. The tool returns `conflict` and the write log must stay unchanged.
3. After MCP releases, a fresh Hermes invocation returns `written`. The runner checks for exactly one additional edit under the same key.

This example covers only the registered tool. Other Hermes tools can bypass it. For setup details see the [Hermes plugin guide](https://github.com/NousResearch/hermes-agent/blob/v1.1.2/apps/docs/content/en/user-guide/features/plugins.md). The Idemify example is [MIT licensed](../../LICENSE).
