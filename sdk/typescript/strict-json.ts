// Native parsing validates syntax. Walk the original text to catch duplicate
// keys (including escaped spellings) before relying on the resulting object.
export function strictJSON(data: string): any {
  const result = JSON.parse(data);
  const scopes: (Set<string> | null)[] = [];
  let i = 0;
  while (i < data.length) {
    const c = data[i++];
    if (c === "}" || c === "]") {
      scopes.pop();
      continue;
    }
    if (" \n\r\t,:".includes(c)) continue;
    if (scopes.length > 64) throw Error("JSON nesting limit");
    if (c === "{") scopes.push(new Set());
    else if (c === "[") scopes.push(null);
    else if (c === '"') {
      const start = i - 1;
      // Syntax is valid, so every escape and closing quote is present.
      while (data[i] !== '"') {
        if (data[i] === "\\") i++;
        i++;
      }
      const s: string = JSON.parse(data.slice(start, ++i));
      for (const ch of s) {
        const code = ch.codePointAt(0)!;
        if (code >= 0xd800 && code <= 0xdfff) throw Error("unpaired surrogate");
      }
      while (i < data.length && " \n\r\t".includes(data[i])) i++;
      if (data[i] === ":") {
        const keys = scopes[scopes.length - 1]!;
        if (keys.has(s)) throw Error("duplicate key");
        keys.add(s);
      }
    }
  }
  return result;
}
