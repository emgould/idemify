# OpenClaw plugin contract

Start with the [shared setup](../cross-framework/README.md#run-locally) from the repository root.

With Node 24, run `npm --prefix sdk/typescript install` and `npm --prefix sdk/typescript run build`. The [plugin](index.mjs) registers an optional `idemify_rename` tool listed in the [manifest](openclaw.plugin.json). The [test host](run.mjs) captures registration and invokes the actual handler against the Rust gateway. Loading the plugin in a live OpenClaw host remains unverified. Keep this example inside the checkout for its relative SDK imports.

```sh
python examples/cross-framework/run.py openclaw
```

The test requires zero additional edits on conflict and one successful edit after release. All inputs are synthetic. Covered by the [repository MIT license](../../LICENSE).
