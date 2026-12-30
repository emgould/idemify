//! Local, single-namespace CPS lock subset over the etcd v3 JSON gateway.
use anyhow::{anyhow, ensure, Result};
use axum::{
    body::Bytes,
    extract::{DefaultBodyLimit, State},
    http::{HeaderMap, StatusCode, Uri},
    response::{IntoResponse, Response},
    routing::post,
    Json, Router,
};
use base64::{engine::general_purpose::STANDARD as B64, Engine};
use hmac::{Hmac, Mac};
use jiff::{SignedDuration, Timestamp};
use serde::Deserialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{env, time::Duration as Timeout};
use subtle::ConstantTimeEq;
use uuid::Uuid;

#[derive(Clone)]
struct Gateway {
    client: reqwest::Client,
    url: String,
    ns: String,
    token: String,
}

fn digest(s: &str) -> String {
    hex::encode(Sha256::digest(s.as_bytes()))
}
fn valid(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || matches!(b, b'a'..=b'f'))
}
fn equal(a: &str, b: &str) -> bool {
    a.as_bytes().ct_eq(b.as_bytes()).into()
}
fn field<'a>(h: &'a HeaderMap, k: &str) -> Option<&'a str> {
    let mut all = h.get_all(k).iter();
    let v = all.next()?.to_str().ok()?;
    all.next().is_none().then_some(v)
}
fn absent(k: &str) -> Value {
    json!({"key":B64.encode(k),"target":"VERSION","result":"EQUAL","version":"0"})
}
fn unchanged(k: &str, rev: &str) -> Value {
    json!({"key":B64.encode(k),"target":"MOD","result":"EQUAL","mod_revision":rev})
}
fn put(k: &str, v: &Value, lease: &str) -> Value {
    json!({"request_put":{"key":B64.encode(k),"value":B64.encode(v.to_string()),"lease":lease}})
}
fn delete(k: &str) -> Value {
    json!({"request_delete_range":{"key":B64.encode(k)}})
}
type Reply = (u16, Value);
fn err(code: u16) -> Reply {
    let reason = match code {
        400 => "invalid_request",
        401 => "unauthorized",
        403 => "forbidden",
        404 => "inactive_record",
        409 => "conflict",
        410 => "replay_expired",
        422 => "request_mismatch",
        501 => "unsupported",
        _ => "unavailable",
    };
    (code, json!({"code":reason}))
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Lock {
    key: String,
    ttl_seconds: u32,
    #[serde(deserialize_with = "Option::<String>::deserialize")]
    payload: Option<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Inspect {
    key: String,
}
enum Op {
    Acquire(Lock),
    Release(String, String),
    Inspect(String),
}

impl Gateway {
    async fn post(&self, route: &str, body: Value) -> Result<Value> {
        let data: Value = self
            .client
            .post(format!("{}/v3/{}", self.url, route))
            .json(&body)
            .send()
            .await?
            .error_for_status()?
            .json()
            .await?;
        ensure!(data.get("error").is_none());
        Ok(data)
    }
    async fn lease(&self, ttl: u32) -> Result<String> {
        let v = self
            .post("lease/grant", json!({"TTL":ttl.to_string()}))
            .await?;
        let id = v["ID"].as_str().ok_or(anyhow!("no lease"))?;
        ensure!(id != "0");
        Ok(id.into())
    }
    async fn read(&self, k: &str) -> Result<(i64, Option<(String, Value)>)> {
        let v = self.post("kv/range", json!({"key":B64.encode(k)})).await?;
        let rev = v["header"]["revision"]
            .as_str()
            .ok_or(anyhow!("no revision"))?
            .parse()?;
        let Some(row) = v["kvs"].get(0) else {
            return Ok((rev, None));
        };
        let data = B64.decode(row["value"].as_str().ok_or(anyhow!("missing value"))?)?;
        Ok((
            rev,
            Some((
                row["mod_revision"]
                    .as_str()
                    .ok_or(anyhow!("missing revision"))?
                    .into(),
                serde_json::from_slice(&data)?,
            )),
        ))
    }
    fn owner(&self, retry: &str, id: &str) -> String {
        let mut mac = Hmac::<Sha256>::new_from_slice(self.token.as_bytes()).unwrap();
        mac.update(format!("owner/{}/{retry}/{id}", self.ns).as_bytes());
        hex::encode(mac.finalize().into_bytes())
    }
    async fn run(&self, op: Op, retry: &str) -> Result<Reply> {
        let prefix = format!("/idemify/demo/{}/", self.ns);
        let slot = |key: &str| format!("{prefix}lock/{}", digest(key));
        let index = |id: &str| format!("{prefix}id/{id}");
        let receipt = format!("{prefix}retry/{}/{}", digest(&self.token), digest(retry));
        let binding = match &op {
            Op::Inspect(key) => {
                let (revision, row) = self.read(&slot(key)).await?;
                let records: Vec<_> = row.into_iter().map(|(_, v)| v["record"].clone()).collect();
                return Ok((
                    200,
                    json!({"key":key,"revision":revision,"records":records}),
                ));
            }
            Op::Acquire(l) => json!(["locks", l.key, l.ttl_seconds, l.payload]),
            Op::Release(id, token) => json!(["release", id, digest(token)]),
        };
        let binding = digest(&binding.to_string());
        // Atomic compare-and-swap guards both the resource and the retry receipt.
        for _ in 0..8 {
            if let Some((_, old)) = self.read(&receipt).await?.1 {
                if old["binding"] != binding {
                    return Ok(err(422));
                }
                match old["status"].as_u64() {
                    Some(201) => {
                        let id = old["record"]["record_id"]
                            .as_str()
                            .ok_or(anyhow!("bad receipt"))?;
                        if self.read(&index(id)).await?.1.is_none() {
                            return Ok(err(410));
                        }
                        return Ok((
                            201,
                            json!({"record":old["record"],"ownership_token":self.owner(retry,id)}),
                        ));
                    }
                    Some(204) => return Ok((204, Value::Null)),
                    Some(code @ (403 | 404 | 409)) => return Ok(err(code as u16)),
                    _ => return Err(anyhow!("invalid receipt")),
                }
            }
            let mut checks = vec![absent(&receipt)];
            let mut writes = vec![];
            let reply = match &op {
                Op::Acquire(l) => {
                    let k = slot(&l.key);
                    if let Some((rev, _)) = self.read(&k).await?.1 {
                        checks.push(unchanged(&k, &rev));
                        err(409)
                    } else {
                        let id = Uuid::new_v4().to_string();
                        let owner = self.owner(retry, &id);
                        let now = Timestamp::now();
                        let expires =
                            now.checked_add(SignedDuration::from_secs(l.ttl_seconds.into()))?;
                        let lease = self.lease(l.ttl_seconds).await?;
                        let record = json!({"record_id":id,"kind":"exclusive","key":l.key,"created_at":now.to_string(),"expires_at":expires.to_string(),"payload":l.payload});
                        checks.extend([absent(&k), absent(&index(&id))]);
                        writes.push(put(&k, &json!({"record":record}), &lease));
                        writes.push(put(
                            &index(&id),
                            &json!({"slot":k,"owner":digest(&owner)}),
                            &lease,
                        ));
                        (201, json!({"record":record,"ownership_token":owner}))
                    }
                }
                Op::Release(id, owner) => {
                    let idx = index(id);
                    if let Some((rev, data)) = self.read(&idx).await?.1 {
                        checks.push(unchanged(&idx, &rev));
                        if !equal(&digest(owner), data["owner"].as_str().unwrap_or("")) {
                            err(403)
                        } else {
                            let k = data["slot"].as_str().ok_or(anyhow!("bad index"))?;
                            // Both keys were created at the same revision under the same lease.
                            checks.push(unchanged(k, &rev));
                            writes.extend([delete(k), delete(&idx)]);
                            (204, Value::Null)
                        }
                    } else {
                        checks.push(absent(&idx));
                        err(404)
                    }
                }
                Op::Inspect(_) => unreachable!(),
            };
            let history = self.lease(86460).await?;
            writes.push(put(
                &receipt,
                &json!({"binding":binding,"status":reply.0,"record":reply.1["record"]}),
                &history,
            ));
            let v = self
                .post("kv/txn", json!({"compare":checks,"success":writes}))
                .await?;
            if v["succeeded"] == true {
                return Ok(reply);
            }
        }
        Err(anyhow!("contention retry limit"))
    }
}

async fn handle(State(g): State<Gateway>, uri: Uri, h: HeaderMap, body: Bytes) -> Response {
    let reply = dispatch(&g, &uri, &h, &body).await;
    let status = StatusCode::from_u16(reply.0).unwrap();
    let mut r = if reply.0 == 204 {
        status.into_response()
    } else {
        (status, Json(reply.1)).into_response()
    };
    r.headers_mut()
        .insert("cache-control", "no-store".parse().unwrap());
    r
}
// Only accept a single JSON object. Serde also accepts positional arrays for structs.
fn decode<'a, T: Deserialize<'a>>(body: &'a [u8]) -> Result<T> {
    ensure!(body.iter().find(|b| !b.is_ascii_whitespace()) == Some(&b'{'));
    let mut decoder = serde_json::Deserializer::from_slice(body);
    let request = T::deserialize(&mut decoder)?;
    decoder.end()?;
    Ok(request)
}

async fn dispatch(g: &Gateway, uri: &Uri, h: &HeaderMap, body: &[u8]) -> Reply {
    if !equal(
        field(h, "authorization").unwrap_or(""),
        &format!("Bearer {}", g.token),
    ) {
        return err(401);
    }
    let path: Vec<_> = uri.path().split('/').collect();
    if path.get(3) != Some(&g.ns.as_str()) {
        return err(403);
    }
    let retry = field(h, "idempotency-key").unwrap_or("");
    let content =
        field(h, "content-type").unwrap_or("").split(';').next() == Some("application/json");
    if matches!(
        path.as_slice(),
        ["", "v0", "namespaces", _, "inspect" | "locks"]
    ) && !content
    {
        return err(400);
    }
    let op = match path.as_slice() {
        ["", "v0", "namespaces", _, "inspect"] => {
            let Ok(q) = decode::<Inspect>(body) else {
                return err(400);
            };
            if !(1..=2048).contains(&q.key.chars().count()) {
                return err(400);
            }
            Op::Inspect(q.key)
        }
        ["", "v0", "namespaces", _, "locks"] => {
            let Ok(l) = decode::<Lock>(body) else {
                return err(400);
            };
            if !valid(retry)
                || !(1..=86400).contains(&l.ttl_seconds)
                || !(1..=2048).contains(&l.key.chars().count())
                || l.payload.as_ref().is_some_and(|s| s.chars().count() > 4096)
            {
                return err(400);
            }
            Op::Acquire(l)
        }
        ["", "v0", "namespaces", _, "records", id, "release"] => {
            let owner = field(h, "ownership-token").unwrap_or("");
            if !valid(retry)
                || !valid(owner)
                || !body.is_empty()
                || !Uuid::parse_str(id).is_ok_and(|v| v.to_string() == *id)
            {
                return err(400);
            }
            Op::Release(id.to_string(), owner.into())
        }
        _ => return err(501),
    };
    g.run(op, retry).await.unwrap_or_else(|_| err(503))
}
#[tokio::main]
async fn main() -> Result<()> {
    let ns = env::var("CPS_NAMESPACE")?;
    let token = env::var("CPS_TOKEN")?;
    ensure!(valid(&token) && Uuid::parse_str(&ns)?.to_string() == ns);
    let port: u16 = env::var("CPS_PORT")
        .unwrap_or_else(|_| "8181".into())
        .parse()?;
    let etcd: u16 = env::var("ETCD_PORT")
        .unwrap_or_else(|_| "2379".into())
        .parse()?;
    let gateway = Gateway {
        client: reqwest::Client::builder()
            .no_proxy()
            .redirect(reqwest::redirect::Policy::none())
            .timeout(Timeout::from_secs(3))
            .build()?,
        url: format!("http://127.0.0.1:{etcd}"),
        ns,
        token,
    };
    let router = Router::new()
        .fallback(post(handle))
        .layer(DefaultBodyLimit::max(65536))
        .with_state(gateway);
    axum::serve(
        tokio::net::TcpListener::bind(("127.0.0.1", port)).await?,
        router,
    )
    .await?;
    Ok(())
}

#[test]
fn request_objects_are_strict() {
    assert!(decode::<Inspect>(br#" {"key":"a"} "#).is_ok());
    assert!(decode::<Inspect>(br#"["a"]"#).is_err());
    assert!(decode::<Inspect>(br#"{"key":"a","key":"b"}"#).is_err());
    assert!(decode::<Inspect>(br#"{"key":"a"} {}"#).is_err());
    assert!(decode::<Lock>(br#"{"key":"a","ttl_seconds":1,"payload":null}"#).is_ok());
    assert!(decode::<Lock>(br#"{"key":"a","ttl_seconds":1}"#).is_err());
    assert!(decode::<Lock>(br#"{"key":"a","ttl_seconds":1,"payload":{}}"#).is_err());
}
