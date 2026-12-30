# Coordinate two clients

Start the [local example server](../examples/cps-server/README.md#start-locally) and keep the same CPS_NAMESPACE and CPS_TOKEN variables. The clients speak the [draft CPS HTTP binding](../specifications/CPS-HTTP.md). They use exact key strings. A registry lookup is optional.

## Python

From the repository root run `python -m pip install ./sdk/python`. The separate module uses the standard library. Run this snippet in two terminals with the same exported credentials. Leave the first at the prompt and the second reports a conflict. Press Enter to release.

```python
import os
from idemify_cps import Client, CpsError, retry_key

c = Client("http://127.0.0.1:8080", os.environ["CPS_NAMESPACE"], os.environ["CPS_TOKEN"])
key = "idemify:file/google.com/items/abc"
attempt = retry_key()
try:
    grant = c.acquire(key, 60, attempt)
except CpsError as error:
    if error.status != 409:
        raise
    print("Another client holds this key.")
else:
    try:
        input("Acquired for 60 seconds. Press Enter to release. ")
    finally:
        c.release(grant, retry_key())
```

## TypeScript

Run `npm install && npm run build` in sdk/typescript. Use the local package subpath `@idemify/ris/cps` from Node 22. The example below works inside that package as an ES module.

```ts
import { Client, retryKey } from "@idemify/ris/cps";
const c = new Client("http://127.0.0.1:8080", process.env.CPS_NAMESPACE!, process.env.CPS_TOKEN!);
const key = "idemify:file/google.com/items/abc";
const grant = await c.declare(key, 30, retryKey(), "reviewing");
try {
  console.log((await c.inspect(key)).records.map(r => r.kind));
} finally {
  await c.release(grant, retryKey());
}
```

## Go and Rust

Go users can import `github.com/emgould/idemify/sdk/go/cps` using a local module replacement. Rust users can add `idemify-cps = { path = "sdk/rust/cps" }` relative to the consuming manifest. This is a separate blocking crate to keep HTTP dependencies out of the RIS crate. Use a blocking worker in an async runtime.

See the executable [Go example](go/cps/client_test.go) and [Rust example](rust/cps/examples/interop.rs). Both expect a running test fixture with an existing lock.

| Operation | Python and Rust | TypeScript | Go |
|---|---|---|---|
| Exclusive grant | acquire | acquire | Acquire |
| Atomic batch | acquire_many | acquireMany | AcquireMany |
| Activity | declare | declare | Declare |
| Replace expiry | renew | renew | Renew |
| Replace payload | update | update | Update |
| End ownership | release | release | Release |
| Read state | inspect | inspect | Inspect |
| Snapshot stream | watch | watch | Watch |

Create a client with endpoint origin, namespace UUID and token. Use HTTPS except on loopback. Go methods take a context first. Creation takes a key or keys, TTL seconds, retry key and optional payload. Explicit null, None or nil TTL means indefinite retention. Prefer a finite TTL. Renew and update take the original grant, new value and a fresh retry key. Release takes the grant and a fresh retry key.

## Failure and recovery

- Generate a new retry key for each mutation with Python or Rust `retry_key()`, Go `RetryKey()` or TypeScript `retryKey()`. Keep it and the request until the outcome is known. Never log grants, retry keys, namespace tokens or recovery receipts.
- HTTP 409 means contention. A new attempt requires a new key. A timeout or invalid response leaves the outcome unknown. Stop protected work. Retry only the exact same mutation with its original credentials and retry key within 24 hours. A changed request can return 422. Confirm recovered record IDs and expiry before proceeding.
- HTTP 410 on a batch retry means the original batch has ended in whole or in part. Use surviving grants only for cleanup. Read Python CpsError.survivors, TypeScript CpsError.survivors, Go *cps.Error.Survivors or Rust Error::Http { survivors, .. }. Never treat these as a successful batch.
- Watch receives an initial snapshot and later changes. In Python use a context manager, in TypeScript pass an AbortSignal to the async generator, and in Go or Rust return false from the callback to stop. On disconnect or timeout reconnect explicitly and replace local state. A snapshot supplies no ownership rights.
- These are preview clients for trusted authorities. There is no background renewal, automatic conflict retry, or implicit release.

## Run the interoperability test

From the repository root with Python 3.12, Node 22, Go 1.22+ and current stable Rust installed, run the following commands. The harness starts a disposable server on loopback, holds a Python lock and checks contention, activity, streaming, replay and partial batch recovery across clients.

```bash
python -m pip install ./sdk/python
(cd sdk/typescript && npm install && npm run build)
cargo build --manifest-path examples/cps-server/Cargo.toml --locked
cargo build --manifest-path sdk/rust/cps/Cargo.toml --example interop
python conformance/cps/interoperability.py
```
