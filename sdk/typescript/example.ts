import {Registry} from "./index.js";
const r = Registry.load(process.argv[2]);
const d = r.definition("file", "google.com", "item");
console.log(d.identify({file_id:"abc"}));
