# Working with Idemify

Idemify is a draft standard for helping independent tools recognize and coordinate changes to the same resource. Start with [two agents editing one file](docs/agent-coordination.md). The registry works offline. A shared lock requires a coordination provider.

## Integrate the registry

1. Identify the actual object being changed. Check the [catalog](registry/CATALOG.md) and the selectors in the deployed snapshot. Use the same reviewed registry revision across connectors.
2. Load the validated JSON once. Select by taxonomy, provider and node. Inspect the definition's required attributes. Resolve them through the authorized connector before calling the SDK.
3. Pass raw authoritative strings. Preserve case and let the SDK encode once. Never build keys by concatenation, infer identity from a display name or add an agent ID to distinguish writers.
4. If the selector is unknown, inputs are missing or the target is ambiguous, stop the coordinated write. Report the missing information. Propose an uncovered resource through [registry review](registry/CONTRIBUTING.md).

For example, after exporting the snapshot below, use Python with `PYTHONPATH=sdk/python` from the repository root.

```python
from idemify import Registry

registry = Registry.load("registry.json")
item = registry.definition("file", "google.com", "item")
assert set(item.attributes) == {"file_id"}
key = item.identify({"file_id": "abc"})
assert key == "idemify:file/google.com/items/abc"
```

## Coordinate a write

- Verify permission separately. For approval prompts, bind the decision to the authenticated agent, exact action, resolved resource and proposed change. Recheck for stale state after the prompt. See [MCP elicitation](examples/authorization/README.md). For exclusion, every writer must acquire the same key in the same namespace at the same authority. Activity declarations and inspection are advisory.
- Require a confirmed, current grant before writing. On conflict, wait or return the conflict. On an uncertain acquire, follow the [client retry rules](sdk/CPS.md). Never treat a timeout as success.
- Stop initiating work when ownership is uncertain. Release with the ownership token after the write finishes. Reconcile an unknown write outcome before retrying. A lease alone cannot prevent a stale writer or provide exactly-once execution.
- Keep credentials and ownership tokens out of logs, fixtures and prompts. Treat keys as potentially sensitive. Use synthetic IDs for tests and demos.

## Change this repository

Author definitions in `registry/taxonomies/` as YAML. Keep generic semantics vendor-neutral. Review changes to existing key output for migration impact. Test both equivalent and distinct resources.

From the root in a virtual environment, run the relevant checks.

```sh
python -m pip install -e tools/registry
idemify registry export --output registry.json --vectors-output registry-vectors
(cd sdk/python && python -m unittest test_prototype)
```

See [SDK tests](sdk/README.md) for cross-language changes and the [local server](examples/cps-server/README.md) for contention tests. Report what you ran and any untested assumptions. Distinguish draft behavior from verified provider support.
