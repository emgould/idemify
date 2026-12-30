// Exercise the plugin contract without starting a gateway or model.
import plugin from "./index.mjs";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const manifest = JSON.parse(readFileSync(new URL("./openclaw.plugin.json", import.meta.url)));
let tool;
plugin.register({registerTool(t) { tool = t; }});
assert.equal(plugin.id, manifest.id);
assert.deepEqual([tool.name], manifest.tools);
const response = await tool.execute("synthetic", {file_id: "abc", name: "OpenClaw budget"});
console.log(response.details.status);
