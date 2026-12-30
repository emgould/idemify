use idemify_cps::{retry_key, Client, Error};
use std::env::var;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let c = Client::new(&var("CPS_URL")?, &var("CPS_NAMESPACE")?, &var("CPS_TOKEN")?)?;
    let key = var("CPS_KEY")?;
    let ttl = Some(60);
    assert!(matches!(
        c.acquire(&key, ttl, &retry_key(), None),
        Err(Error::Http { status: 409, .. })
    ));
    let retry = retry_key();
    let g = c.declare(&key, ttl, &retry, None)?;
    let again = c.declare(&key, ttl, &retry, None)?;
    assert_eq!(g.record.record_id, again.record.record_id);
    assert_eq!(c.inspect(&key)?.records.len(), 2);
    c.update(&g, Some("review"), &retry_key())?;
    c.renew(&g, ttl, &retry_key())?;
    let mut events = 0;
    c.watch(&key, |snapshot| {
        assert_eq!(snapshot.records.len(), 2 - events);
        events += 1;
        if events == 1 {
            c.release(&g, &retry_key()).unwrap();
        }
        events < 2
    })?;
    let one = c.acquire("rust", ttl, &retry_key(), None)?;
    c.release(&one, &retry_key())?;
    let keys = ["rust", "rust2"];
    let batch = retry_key();
    let grants = c.acquire_many(&keys, ttl, &batch, None)?;
    c.release(&grants[0], &retry_key())?;
    match c.acquire_many(&keys, ttl, &batch, None) {
        Err(Error::Http { status: 410, survivors, .. }) => {
            assert_eq!(survivors.len(), 1);
            c.release(&survivors[0], &retry_key())?;
        }
        _ => panic!("missing recovery receipt"),
    }
    Ok(())
}
