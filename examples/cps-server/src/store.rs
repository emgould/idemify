use super::*;
use chrono::{DateTime, SecondsFormat, Utc};
use hmac::{Hmac, Mac};
use rusqlite::{params, Connection, OptionalExtension, Transaction};

type Snapshot = (String, String, Value);

pub(super) struct Store {
    pub(super) tokens: HashMap<String, String>,
    db: Connection,
    watchers: HashMap<(String, String), Vec<mpsc::Sender<Value>>>,
}

fn stamp(ms: i64) -> String {
    DateTime::<Utc>::from_timestamp_millis(ms)
        .unwrap()
        .to_rfc3339_opts(SecondsFormat::Millis, true)
}

// A secret, random retry key lets the caller recover a grant after a lost response.
// Persist only the verifier and public record, never either bearer secret.
fn owner(req: &Request, id: &str) -> String {
    let mut mac = Hmac::<Sha256>::new_from_slice(req.retry.as_bytes()).unwrap();
    mac.update(b"idemify/cps/owner/v0");
    mac.update(req.ns.as_bytes());
    mac.update(id.as_bytes());
    hex::encode(mac.finalize().into_bytes())
}

impl Store {
    pub(super) fn open(tokens: HashMap<String, String>, path: &str) -> Result<Self> {
        ensure!(!path.is_empty() && path != ":memory:" && !path.starts_with("file:"));
        let db = Connection::open(path)?;
        // Hold the SQLite file exclusively for this process. Watchers are in memory.
        db.execute_batch(include_str!("schema.sql"))?;
        Ok(Self {
            tokens,
            db,
            watchers: HashMap::new(),
        })
    }

    fn notify(&mut self, changes: Vec<Snapshot>) {
        for (ns, key, snapshot) in changes {
            if let Some(list) = self.watchers.get_mut(&(ns, key)) {
                // A full queue closes this subscription. Reconnect for current state.
                list.retain(|tx| tx.try_send(snapshot.clone()).is_ok());
            }
        }
    }

    pub(super) fn expire(&mut self) -> Result<()> {
        self.expire_at(Utc::now().timestamp_millis())
    }

    fn expire_at(&mut self, now: i64) -> Result<()> {
        self.watchers.retain(|_, list| {
            list.retain(|tx| !tx.is_closed());
            !list.is_empty()
        });
        let tx = self.db.transaction()?;
        let mut changes = Vec::new();
        {
            let mut stmt =
                tx.prepare("SELECT ns,k,id FROM records WHERE expiry <= ? ORDER BY expiry,id")?;
            let due = stmt
                .query_map([now], |r| {
                    Ok((
                        r.get::<_, String>(0)?,
                        r.get::<_, String>(1)?,
                        r.get::<_, String>(2)?,
                    ))
                })?
                .collect::<rusqlite::Result<Vec<_>>>()?;
            let mut touched = HashSet::new();
            for (ns, key, id) in due {
                tx.execute("DELETE FROM records WHERE id=?", [id])?;
                touched.insert((ns, key));
            }
            for (ns, key) in touched {
                changes.push(changed(&tx, &ns, &key)?);
            }
        }
        tx.execute("DELETE FROM receipts WHERE until_ms < ?", [now])?;
        tx.commit()?;
        self.notify(changes);
        Ok(())
    }

    pub(super) fn execute(&mut self, req: Request) -> Result<Output> {
        let now = Utc::now().timestamp_millis();
        self.expire_at(now)?;
        let tx = self.db.transaction()?;
        if req.retry.is_empty() {
            let first = snapshot(&tx, &req.ns, &req.keys[0])?;
            tx.commit()?;
            if req.op == "inspect" {
                return Ok(Output::Json((200, first)));
            }
            // The store mutex spans the initial read, subscription and all writers.
            let (send, recv) = mpsc::channel(16);
            send.try_send(first)?;
            self.watchers
                .entry((req.ns, req.keys[0].clone()))
                .or_default()
                .push(send);
            return Ok(Output::Stream(recv));
        }
        let retry = digest(&req.retry);
        let fingerprint = digest(
            &json!([
                req.op,
                req.id,
                req.keys,
                req.ttl,
                req.payload,
                req.owner_hash
            ])
            .to_string(),
        );
        let existing = tx.query_row(
            "SELECT fingerprint,status,body FROM receipts WHERE ns=? AND capability=? AND retry=?",
            params![req.ns,req.capability_hash,retry],
            |row| Ok((row.get::<_,String>(0)?,row.get::<_,u16>(1)?,row.get::<_,String>(2)?))
        ).optional()?;
        let mut changes = Vec::new();
        let reply = if let Some((prior, status, body)) = existing {
            if prior != fingerprint {
                return Ok(Output::Json(error(422)));
            }
            (status, serde_json::from_str(&body)?)
        } else {
            let result = mutate(&tx, &req, now, &mut changes)?;
            tx.execute(
                "INSERT INTO receipts VALUES(?,?,?,?,?,?,?)",
                params![
                    req.ns,
                    req.capability_hash,
                    retry,
                    fingerprint,
                    result.0,
                    result.1.to_string(),
                    now + 86_400_000
                ],
            )?;
            result
        };
        let result = if reply.0 == 201 {
            grants(&tx, &req, reply.1)?
        } else {
            reply
        };
        tx.commit()?;
        self.notify(changes);
        Ok(Output::Json(result))
    }
}

fn snapshot(tx: &Transaction, ns: &str, key: &str) -> Result<Value> {
    let revision: i64 = tx
        .query_row(
            "SELECT rev FROM revisions WHERE ns=? AND k=?",
            params![ns, key],
            |r| r.get(0),
        )
        .optional()?
        .unwrap_or(0);
    let mut stmt = tx.prepare("SELECT body FROM records WHERE ns=? AND k=? ORDER BY id")?;
    let mut records = vec![];
    for body in stmt.query_map(params![ns, key], |r| r.get::<_, String>(0))? {
        records.push(serde_json::from_str::<Value>(&body?)?);
    }
    Ok(json!({"key":key,"revision":revision,"records":records}))
}

fn changed(tx: &Transaction, ns: &str, key: &str) -> Result<Snapshot> {
    tx.execute(
        "INSERT INTO revisions VALUES(?,?,1) ON CONFLICT(ns,k) DO UPDATE SET rev=rev+1",
        params![ns, key],
    )?;
    Ok((ns.into(), key.into(), snapshot(tx, ns, key)?))
}

// Reconstruct only active original grants. A successor never appears in a receipt.
fn grants(tx: &Transaction, req: &Request, data: Value) -> Result<Reply> {
    let records = data
        .as_array()
        .ok_or_else(|| anyhow::anyhow!("invalid receipt"))?;
    let mut active = vec![];
    for record in records {
        let id = record["record_id"].as_str().unwrap();
        if tx.query_row(
            "SELECT EXISTS(SELECT 1 FROM records WHERE ns=? AND id=?)",
            params![req.ns, id],
            |row| row.get::<_, bool>(0),
        )? {
            active.push(json!({"record":record,"ownership_token":owner(req,id)}));
        }
    }
    Ok(if active.len() != records.len() {
        if req.op == "lock-batches" {
            (410, json!({"code":"replay_expired","survivors":active}))
        } else {
            error(410)
        }
    } else if req.op == "lock-batches" {
        (201, json!({"grants":active}))
    } else {
        (201, active.remove(0))
    })
}

fn mutate(tx: &Transaction, req: &Request, now: i64, changes: &mut Vec<Snapshot>) -> Result<Reply> {
    let expiry = req.ttl.map(|s| now + s * 1000);
    if !req.keys.is_empty() {
        let exclusive = req.op != "activities";
        if exclusive {
            for key in &req.keys {
                if tx.query_row(
                    "SELECT EXISTS(SELECT 1 FROM records WHERE ns=? AND k=? AND exclusive_lock=1)",
                    params![req.ns, key],
                    |row| row.get::<_, bool>(0),
                )? {
                    return Ok(error(409));
                }
            }
        }
        let mut records = vec![];
        for key in &req.keys {
            let id = Uuid::new_v4().to_string();
            let kind = if exclusive { "exclusive" } else { "activity" };
            let record = json!({"record_id":id,"key":key,"kind":kind,"created_at":stamp(now),
                "expires_at":expiry.map(stamp),"payload":req.payload});
            tx.execute(
                "INSERT INTO records VALUES(?,?,?,?,?,?,?)",
                params![
                    id,
                    req.ns,
                    key,
                    exclusive,
                    expiry,
                    digest(&owner(req, &id)),
                    record.to_string()
                ],
            )?;
            records.push(record);
            changes.push(changed(tx, &req.ns, key)?);
        }
        return Ok((201, Value::Array(records)));
    }
    let current = tx
        .query_row(
            "SELECT k,verifier,body FROM records WHERE ns=? AND id=?",
            params![req.ns, req.id],
            |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                ))
            },
        )
        .optional()?;
    let Some((key, verifier, body)) = current else {
        return Ok(error(404));
    };
    if !bool::from(verifier.as_bytes().ct_eq(req.owner_hash.as_bytes())) {
        return Ok(error(403));
    }
    let mut record: Value = serde_json::from_str(&body)?;
    let result = match req.op.as_str() {
        "release" => {
            tx.execute("DELETE FROM records WHERE id=?", [&req.id])?;
            (204, Value::Null)
        }
        "renew" => {
            record["expires_at"] = json!(expiry.map(stamp));
            tx.execute(
                "UPDATE records SET expiry=?, body=? WHERE id=?",
                params![expiry, record.to_string(), req.id],
            )?;
            (200, record)
        }
        "payload" => {
            record["payload"] = req.payload.clone();
            tx.execute(
                "UPDATE records SET body=? WHERE id=?",
                params![record.to_string(), req.id],
            )?;
            (200, record)
        }
        _ => anyhow::bail!("invalid operation"),
    };
    changes.push(changed(tx, &req.ns, &key)?);
    Ok(result)
}
