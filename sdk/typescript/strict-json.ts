// Use the native JSON parser for syntax; inspect tokens before duplicate keys disappear.
export function strictJSON(data:string):any {
 const result=JSON.parse(data);
 const tokens=data.match(/"(?:\\.|[^"\\])*"|[{}\[\]:,]|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null/g)??[];
 let i=0;
 function string(token:string):string {
  const s=JSON.parse(token) as string;
  for(let j=0;j<s.length;j++){
   const c=s.charCodeAt(j);
   if(c>=0xD800&&c<=0xDBFF){const n=s.charCodeAt(++j);if(!(n>=0xDC00&&n<=0xDFFF))throw Error("unpaired surrogate");}
   else if(c>=0xDC00&&c<=0xDFFF)throw Error("unpaired surrogate");
  }
  return s;
 }
 function value(depth:number):void {
  if(depth>64)throw Error("JSON nesting limit");
  const t=tokens[i++];
  if(t==="{"){
   const seen=new Set<string>();
   if(tokens[i]!=="}")while(true){
    const k=string(tokens[i++]);if(seen.has(k))throw Error("duplicate key");seen.add(k);i++;value(depth+1);
    if(tokens[i]!==",")break;i++;
   }
   i++;
  }else if(t==="["){
   if(tokens[i]!=="]")while(true){value(depth+1);if(tokens[i]!==",")break;i++;}i++;
  }else if(t.startsWith('"'))string(t);
 }
 value(0);return result;
}
