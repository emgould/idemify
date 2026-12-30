import { appendFile } from "node:fs/promises";
import { join } from "node:path";
import { Registry } from "../../sdk/typescript/dist/index.js";
import { Client, CpsError, retryKey } from "../../sdk/typescript/dist/cps.js";

const result = (status) => ({
  content: [{type: "text", text: status}], details: {status},
});

export default {
  id: "idemify-demo",
  name: "Idemify synthetic file tool",
  register(api) {
    api.registerTool({
      name: "idemify_rename",
      label: "Rename demo file",
      description: "Simulate a coordinated rename on a synthetic Drive file",
      parameters: {
        type: "object", additionalProperties: false, required: ["file_id", "name"],
        properties: {file_id: {type: "string"}, name: {type: "string"}},
      },
      async execute(_callId, {file_id, name}) {
        const env = process.env;
        const registry = Registry.load(env.IDEMIFY_REGISTRY ?? "registry.json");
        const key = registry.identify("file", "google.com", "item", {file_id});
        const client = new Client(env.CPS_URL, env.CPS_NAMESPACE, env.CPS_TOKEN);
        const attempt = retryKey();
        let grant;
        try {
          grant = await client.acquire(key, 120, attempt);
        } catch (error) {
          if (error instanceof CpsError && error.status === 409) return result("conflict");
          throw error;
        }
        if (!(Date.parse(grant.record.expires_at) > Date.now() + 5000)) {
          throw new Error("Expired or invalid grant");
        }
        await appendFile(join(env.DEMO_DIR, "writes.jsonl"), JSON.stringify({key, name}) + "\n");
        await client.release(grant, retryKey());
        return result("written");
      },
    }, { optional: true });
  },
};
