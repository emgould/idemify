import assert from "node:assert/strict";
import {Client, CpsError, retryKey} from "../../sdk/typescript/dist/cps.js";

const {CPS_URL, CPS_NAMESPACE, CPS_TOKEN, CPS_KEY: key} = process.env;
const c = new Client(CPS_URL, CPS_NAMESPACE, CPS_TOKEN);
await assert.rejects(c.acquire(key, 60, retryKey()), e => e instanceof CpsError && e.status === 409);
const retry = retryKey();
const activity = await c.declare(key, 60, retry);
assert.deepEqual(await c.declare(key, 60, retry), activity);
assert.equal((await c.inspect(key)).records.length, 2);
assert.equal((await c.update(activity, "review", retryKey())).payload, "review");
assert.ok((await c.renew(activity, 45, retryKey())).expires_at);
let events = 0;
for await (const snapshot of c.watch(key, AbortSignal.timeout(8000))) {
  assert.equal(snapshot.records.length, 2 - events);
  if (++events === 2) break;
  await c.release(activity, retryKey());
}
assert.equal(events, 2);
const a = await c.acquire("ts", 30, retryKey());
await c.release(a, retryKey());
const keys = ["ts","ts2"], batch = retryKey();
const [first,second] = await c.acquireMany(keys, 30, batch);
await c.release(first, retryKey());
await assert.rejects(c.acquireMany(keys, 30, batch), e =>
  e.status === 410 && e.survivors.length === 1 && e.survivors[0].record.record_id === second.record.record_id);
await c.release(second, retryKey());
