import { randomBytes } from "node:crypto";

export function retryKey(): string { return randomBytes(32).toString("hex"); }
export interface CoordinationRecord {
  record_id: string;
  key: string;
  kind: "exclusive" | "activity";
  created_at: string;
  expires_at: string | null;
  payload: string | null;
}
export interface Grant { record: CoordinationRecord; ownership_token: string }
export interface Snapshot { key: string; revision: number; records: CoordinationRecord[] }
export class CpsError extends Error {
  constructor(readonly status: number, readonly code: string, readonly survivors: Grant[] = []) {
    super("CPS HTTP " + status);
  }
}
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/;
export class Client {
  #base: string;
  #token: string;
  constructor(endpoint: string, namespace: string, token: string) {
    const u = new URL(endpoint);
    const local = u.protocol === "http:" && ["localhost","127.0.0.1","[::1]"].includes(u.hostname);
    if ((!local && u.protocol !== "https:") || u.search || u.hash || u.username || u.password ||
        u.pathname !== "/" || !uuid.test(namespace) || !token) throw Error("invalid CPS configuration");
    this.#base = u.origin + "/v0/namespaces/" + namespace + "/";
    this.#token = token;
  }

  async #send(route: string, body: unknown, status: number, retry?: string, grant?: Grant, signal?: AbortSignal) {
    const headers: Record<string,string> = {Authorization: "Bearer " + this.#token, "Content-Type":"application/json"};
    if (route !== "inspect" && route !== "watch") {
      if (!retry || !/^[a-f0-9]{64}$/.test(retry)) throw Error("invalid retry key");
      headers["Idempotency-Key"] = retry;
    }
    if (grant) {
      if (!uuid.test(grant.record.record_id)) throw Error("invalid record ID");
      route = "records/" + grant.record.record_id + "/" + route;
      headers["Ownership-Token"] = grant.ownership_token;
    }
    const r = await fetch(this.#base + route, {
      method:"POST", headers, body:JSON.stringify(body), redirect:"error",
      signal: signal ?? AbortSignal.timeout(15000)
    });
    if (r.status !== status) {
      const e = await r.json() as {code:string; survivors?:Grant[]};
      throw new CpsError(r.status, e.code, e.survivors);
    }
    return r;
  }

  #grant(grant: Grant, key: string, kind: CoordinationRecord["kind"]): Grant {
    if (grant.record.key !== key || grant.record.kind !== kind || !uuid.test(grant.record.record_id)
        || !/^[a-f0-9]{64}$/.test(grant.ownership_token)) throw Error("invalid grant response");
    return grant;
  }

  async acquire(key:string, ttl_seconds:number|null, retry:string, payload:string|null=null):Promise<Grant> {
    return this.#grant(await (await this.#send("locks",{key,ttl_seconds,payload},201,retry)).json(), key, "exclusive");
  }
  async acquireMany(keys:string[], ttl_seconds:number|null, retry:string, payload:string|null=null):Promise<Grant[]> {
    const r = await this.#send("lock-batches",{keys,ttl_seconds,payload},201,retry);
    const {grants} = await r.json();
    if (!Array.isArray(grants) || grants.length !== keys.length) throw Error("incomplete grant response");
    return grants.map((g,i) => this.#grant(g, keys[i], "exclusive"));
  }
  async declare(key:string, ttl_seconds:number|null, retry:string, payload:string|null=null):Promise<Grant> {
    return this.#grant(await (await this.#send("activities",{key,ttl_seconds,payload},201,retry)).json(), key, "activity");
  }
  async renew(g:Grant, ttl_seconds:number|null, retry:string):Promise<CoordinationRecord> {
    return (await this.#send("renew",{ttl_seconds},200,retry,g)).json();
  }
  async update(g:Grant, payload:string|null, retry:string):Promise<CoordinationRecord> {
    return (await this.#send("payload",{payload},200,retry,g)).json();
  }
  async release(g:Grant, retry:string):Promise<void> {
    await this.#send("release",undefined,204,retry,g);
  }
  async inspect(key:string):Promise<Snapshot> {
    return (await this.#send("inspect",{key},200)).json();
  }
  async *watch(key:string, signal:AbortSignal):AsyncGenerator<Snapshot> {
    const r = await this.#send("watch",{key},200,undefined,undefined,signal);
    if (!r.body || !r.headers.get("content-type")?.startsWith("text/event-stream")) {
      await r.body?.cancel();
      throw Error("expected SSE");
    }
    const reader = r.body.getReader();
    const decoder = new TextDecoder("utf-8",{fatal:true});
    let pending = "", event = "", data:string[] = [];
    try {
      while (true) {
        const part = await reader.read();
        if (part.done) throw Error("watch disconnected");
        pending += decoder.decode(part.value,{stream:true});
        let end;
        while ((end = pending.indexOf("\n")) >= 0) {
          const line = pending.slice(0,end).replace(/\r$/, "");
          pending = pending.slice(end+1);
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
          else if (!line) {
            if (event === "snapshot") yield JSON.parse(data.join("\n"));
            event = ""; data = [];
          }
        }
      }
    } finally { await reader.cancel(); }
  }
}
