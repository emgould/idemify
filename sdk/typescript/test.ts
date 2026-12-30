import {strictJSON} from "./strict-json.js";
import {readFileSync, readdirSync} from "node:fs";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
import {identify, Registry, RisError} from "./index.js";
const root=new URL("../../../",import.meta.url);
const registry=Registry.load(fileURLToPath(new URL("registry.json",root)));
const dir=new URL("registry-vectors/",root);
for(const file of readdirSync(dir).filter(x=>x.endsWith(".json"))){
const suite=JSON.parse(readFileSync(new URL(file,dir),"utf8"));
const s=suite.selector;
const d=registry.definition(s.taxonomy,s.provider??null,s.node);
for(const c of suite.cases){
  if(c.error){assert.throws(()=>registry.identify(s.taxonomy,s.provider??null,s.node,c.attributes));assert.throws(()=>d.identify(c.attributes),e=>e instanceof RisError&&e.code==="invalid_attributes");}
  else {assert.equal(registry.identify(s.taxonomy,s.provider??null,s.node,c.attributes),c.expected);assert.equal(d.identify(c.attributes),c.expected);}
}
}
console.log("All registry construction vectors passed");


assert.equal(registry.identify("file","google.com","item",{file_id:"abc"}),"idemify:file/google.com/items/abc");
assert.throws(()=>registry.identify("unknown",null,"item",{}));

for(const c of JSON.parse(readFileSync(new URL("conformance/snapshot-validation.json",root),"utf8"))){
 if(c.error) assert.throws(()=>Registry.fromJSON(JSON.stringify(c.snapshot)),c.name);
 else {const r=Registry.fromJSON(JSON.stringify(c.snapshot));assert.deepEqual(r.selectors(),[["test",null,"item"]]);const d=r.definition("test",null,"item");assert.equal(d.description,c.snapshot.definitions[0].description);assert.ok(Object.isFrozen(d.attributes));assert.ok(Object.isFrozen(d.attributes.id));assert.equal(d.identify({id:"a/b"}),"idemify:test/items/a%2Fb");assert.equal(r.identify("test",null,"item",{id:"a/b"}),"idemify:test/items/a%2Fb");}
}

for(const c of JSON.parse(readFileSync(new URL("conformance/snapshot-json.json",root),"utf8"))){if(c.error)assert.throws(()=>Registry.fromJSON(c.json),c.name);else Registry.fromJSON(c.json);}

assert.throws(()=>Registry.fromJSON("{}"),e=>e instanceof RisError&&e.code==="invalid_snapshot");
assert.throws(()=>registry.definition("unknown",null,"item"),e=>e instanceof RisError&&e.code==="unknown_definition");
assert.throws(()=>registry.identify("file","google.com","item",{}),e=>e instanceof RisError&&e.code==="invalid_attributes");

const escaped = String.raw`[{"a\"b" : "},]\"\\😀"}, {"a\"b": -1.25e+2}, null, true]`;
assert.deepEqual(strictJSON(escaped), JSON.parse(escaped));
assert.throws(() => strictJSON('{"a":1,"\\u0061":2}'), /duplicate key/);
assert.throws(() => strictJSON('["\\ud800"]'), /unpaired surrogate/);
assert.throws(() => strictJSON('{"\\udfff":true}'), /unpaired surrogate/);
assert.throws(() => strictJSON('"\\q"'), SyntaxError);
const nested = (n: number) => "[".repeat(n) + "0" + "]".repeat(n);
assert.doesNotThrow(() => strictJSON(nested(64)));
assert.throws(() => strictJSON(nested(65)), /nesting limit/);
