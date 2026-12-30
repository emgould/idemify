use idemify_ris::Registry;
use std::path::Path;
fn main()->Result<(),Box<dyn std::error::Error>>{
 let path=std::env::args().nth(1).ok_or("snapshot path required")?;
 let r=Registry::load(Path::new(&path))?;
 let d=r.definition("file",Some("google.com"),"item")?;
 println!("{}",d.identify(&serde_json::json!({"file_id":"abc"}))?);
 Ok(())
}
