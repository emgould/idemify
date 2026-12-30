use serde::de::{self, DeserializeSeed, MapAccess, SeqAccess, Visitor};
use serde_json::Value;
use std::fmt;

struct Seed(usize);
impl<'de> DeserializeSeed<'de> for Seed {
 type Value=Value;
 fn deserialize<D:de::Deserializer<'de>>(self,d:D)->Result<Value,D::Error>{
  if self.0>64{return Err(de::Error::custom("JSON nesting limit"))}
  d.deserialize_any(V(self.0))
 }
}
struct V(usize);
impl<'de> Visitor<'de> for V {
 type Value=Value;
 fn expecting(&self,f:&mut fmt::Formatter)->fmt::Result{write!(f,"JSON value")}
 fn visit_bool<E:de::Error>(self,v:bool)->Result<Value,E>{Ok(Value::Bool(v))}
 fn visit_i64<E:de::Error>(self,v:i64)->Result<Value,E>{Ok(v.into())}
 fn visit_u64<E:de::Error>(self,v:u64)->Result<Value,E>{Ok(v.into())}
 fn visit_f64<E:de::Error>(self,v:f64)->Result<Value,E>{serde_json::Number::from_f64(v).map(Value::Number).ok_or_else(||E::custom("invalid number"))}
 fn visit_str<E:de::Error>(self,v:&str)->Result<Value,E>{Ok(v.into())}
 fn visit_unit<E:de::Error>(self)->Result<Value,E>{Ok(Value::Null)}
 fn visit_seq<A:SeqAccess<'de>>(self,mut a:A)->Result<Value,A::Error>{
  let mut v=Vec::new();while let Some(x)=a.next_element_seed(Seed(self.0+1))?{v.push(x)}Ok(Value::Array(v))
 }
 fn visit_map<A:MapAccess<'de>>(self,mut a:A)->Result<Value,A::Error>{
  let mut m=serde_json::Map::new();while let Some(k)=a.next_key::<String>()?{
   if m.contains_key(&k){return Err(de::Error::custom("duplicate key"))}
   m.insert(k,a.next_value_seed(Seed(self.0+1))?);
  }Ok(Value::Object(m))
 }
}
pub fn parse(data:&str)->Result<Value,String>{
 let mut d=serde_json::Deserializer::from_str(data);
 let v=Seed(0).deserialize(&mut d).map_err(|e|e.to_string())?;
 d.end().map_err(|e|e.to_string())?;Ok(v)
}
