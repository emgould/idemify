---
name: idemify
description: Use when designing or reviewing how independent AI agents, MCP tools or API clients identify the same resource, prevent conflicting writes or test shared lock contention with Idemify.
---

# Coordinate changes to a shared resource

Trace two write paths from tool input to the actual API object. Identify the step at which each path has an authoritative ID. If the problem is a single request being retried, first check the API's own idempotency support.

1. Check for an existing registry snapshot and SDK. Use the same pinned, validated JSON across both paths. If absent, consult the [integration guide](https://github.com/emgould/idemify/blob/main/docs/agent-coordination.md) before proposing a dependency.
2. Find the matching selector, inspect its attributes and resolve raw values through authorized connectors. For Drive, Python's `registry.definition("file", "google.com", "item").identify({"file_id": "abc"})` produces `idemify:file/google.com/items/abc`. Stop on missing or ambiguous identity. Never guess a key.
3. Locate the shared coordination authority and namespace. If exclusion is required and either is missing, report that gap. Require a live grant before issuing the write. On conflict, skip the write. Keep credentials private. Follow the [client contract](https://github.com/emgould/idemify/blob/main/sdk/CPS.md) for retries and release. Reconcile uncertain side effects before attempting another write.
4. Use synthetic data to test that aliases converge, distinct objects stay distinct and simultaneous attempts produce one winner. Test release and expiry. Report bypass paths and whether the target can reject stale writes.

State which connectors participate, how identity is resolved, where acquisition happens and what remains unverified. Do not claim global exclusion across independent authorities or exactly-once delivery.
