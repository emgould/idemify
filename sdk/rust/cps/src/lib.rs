//! Blocking CPS client. Keep retry keys and grants secret.
use reqwest::{
    blocking::{Client as Http, Response},
    redirect::Policy,
    Url,
};
use serde::{de::DeserializeOwned, Deserialize};
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader},
    time::Duration,
};

#[derive(Deserialize)]
pub struct Record {
    pub record_id: String,
    pub key: String,
    pub kind: String,
    pub created_at: String,
    pub expires_at: Option<String>,
    pub payload: Option<String>,
}
#[derive(Deserialize)]
pub struct Grant {
    pub record: Record,
    pub ownership_token: String,
}
impl Grant {
    fn validate(&self, key: &str, kind: &str) -> Result<()> {
        if self.record.key != key || self.record.kind != kind || !uuid(&self.record.record_id)
            || self.ownership_token.len() != 64
            || !self.ownership_token.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        {
            return Err(Error::Invalid);
        }
        Ok(())
    }
}
impl std::fmt::Debug for Grant {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Grant(redacted)")
    }
}
#[derive(Deserialize)]
pub struct Snapshot {
    pub key: String,
    pub revision: u64,
    pub records: Vec<Record>,
}
#[derive(Deserialize)]
struct Batch {
    grants: Vec<Grant>,
}
#[derive(Deserialize)]
struct Failure {
    code: String,
    #[serde(default)]
    survivors: Vec<Grant>,
}
#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error("CPS HTTP {status}")]
    Http {
        status: u16,
        code: String,
        survivors: Vec<Grant>,
    },
    #[error("invalid CPS input or response")]
    Invalid,
    #[error("CPS transport error")]
    Transport(#[from] reqwest::Error),
    #[error("CPS stream disconnected")]
    Stream(#[from] std::io::Error),
    #[error("invalid snapshot")]
    Decode(#[from] serde_json::Error),
}
type Result<T> = std::result::Result<T, Error>;
pub fn retry_key() -> String {
    hex::encode(rand::random::<[u8; 32]>())
}
fn uuid(s: &str) -> bool {
    uuid::Uuid::parse_str(s).is_ok_and(|u| u.to_string() == s)
}

pub struct Client {
    http: Http,
    base: String,
    token: String,
}
impl Client {
    pub fn new(endpoint: &str, namespace: &str, token: &str) -> Result<Self> {
        let url = Url::parse(endpoint).map_err(|_| Error::Invalid)?;
        let local = url.scheme() == "http"
            && matches!(url.host_str(), Some("127.0.0.1" | "localhost" | "[::1]"));
        if (!local && url.scheme() != "https")
            || url.path() != "/"
            || url.query().is_some()
            || url.fragment().is_some()
            || !url.username().is_empty()
            || url.password().is_some()
            || !uuid(namespace)
            || token.is_empty()
        {
            return Err(Error::Invalid);
        }
        let http = Http::builder()
            .redirect(Policy::none())
            .connect_timeout(Duration::from_secs(10))
            .build()?;
        Ok(Self {
            http,
            base: format!("{url}v0/namespaces/{namespace}/"),
            token: token.into(),
        })
    }
    fn send(
        &self,
        route: &str,
        body: Value,
        status: u16,
        retry: &str,
        grant: Option<&Grant>,
    ) -> Result<Response> {
        let path = if let Some(g) = grant {
            if !uuid(&g.record.record_id) {
                return Err(Error::Invalid);
            }
            format!("records/{}/{route}", g.record.record_id)
        } else {
            route.into()
        };
        let mut request = self
            .http
            .post(format!("{}{path}", self.base))
            .bearer_auth(&self.token)
            .timeout(Duration::from_secs(if route == "watch" { 45 } else { 15 }));
        if !matches!(route, "inspect" | "watch") {
            if retry.len() != 64
                || !retry
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            {
                return Err(Error::Invalid);
            }
            request = request.header("Idempotency-Key", retry);
        }
        if let Some(g) = grant {
            request = request.header("Ownership-Token", &g.ownership_token)
        }
        if !body.is_null() {
            request = request.json(&body)
        }
        let resp = request.send()?;
        if resp.status().as_u16() != status {
            let status = resp.status().as_u16();
            let failure: Failure = resp.json()?;
            return Err(Error::Http {
                status,
                code: failure.code,
                survivors: failure.survivors,
            });
        }
        Ok(resp)
    }
    fn create<T: DeserializeOwned>(&self, route: &str, body: Value, retry: &str) -> Result<T> {
        Ok(self.send(route, body, 201, retry, None)?.json()?)
    }
    pub fn acquire(
        &self,
        key: &str,
        ttl: Option<u32>,
        retry: &str,
        payload: Option<&str>,
    ) -> Result<Grant> {
        let grant: Grant = self.create(
            "locks",
            json!({"key":key,"ttl_seconds":ttl,"payload":payload}),
            retry,
        )?;
        grant.validate(key, "exclusive")?;
        Ok(grant)
    }
    pub fn acquire_many(
        &self,
        keys: &[&str],
        ttl: Option<u32>,
        retry: &str,
        payload: Option<&str>,
    ) -> Result<Vec<Grant>> {
        let grants = self
            .create::<Batch>(
                "lock-batches",
                json!({"keys":keys,"ttl_seconds":ttl,"payload":payload}),
                retry,
            )?
            .grants;
        if grants.len() != keys.len() || grants.is_empty() {
            return Err(Error::Invalid);
        }
        for (grant, key) in grants.iter().zip(keys) {
            grant.validate(key, "exclusive")?;
        }
        Ok(grants)
    }
    pub fn declare(
        &self,
        key: &str,
        ttl: Option<u32>,
        retry: &str,
        payload: Option<&str>,
    ) -> Result<Grant> {
        let grant: Grant = self.create(
            "activities",
            json!({"key":key,"ttl_seconds":ttl,"payload":payload}),
            retry,
        )?;
        grant.validate(key, "activity")?;
        Ok(grant)
    }
    pub fn renew(&self, g: &Grant, ttl: Option<u32>, retry: &str) -> Result<Record> {
        Ok(self
            .send("renew", json!({"ttl_seconds":ttl}), 200, retry, Some(g))?
            .json()?)
    }
    pub fn update(&self, g: &Grant, payload: Option<&str>, retry: &str) -> Result<Record> {
        Ok(self
            .send("payload", json!({"payload":payload}), 200, retry, Some(g))?
            .json()?)
    }
    pub fn release(&self, g: &Grant, retry: &str) -> Result<()> {
        self.send("release", Value::Null, 204, retry, Some(g))?;
        Ok(())
    }
    pub fn inspect(&self, key: &str) -> Result<Snapshot> {
        Ok(self
            .send("inspect", json!({"key":key}), 200, "", None)?
            .json()?)
    }
    pub fn watch(&self, key: &str, mut visit: impl FnMut(Snapshot) -> bool) -> Result<()> {
        let resp = self.send("watch", json!({"key":key}), 200, "", None)?;
        if !resp
            .headers()
            .get("content-type")
            .and_then(|h| h.to_str().ok())
            .is_some_and(|s| s.starts_with("text/event-stream"))
        {
            return Err(Error::Invalid);
        }
        let mut event = String::new();
        let mut data = Vec::new();
        for line in BufReader::new(resp).lines() {
            let line = line?;
            if let Some(e) = line.strip_prefix("event:") {
                event = e.trim().to_string()
            } else if let Some(d) = line.strip_prefix("data:") {
                data.push(d.trim_start().to_string())
            } else if line.is_empty() {
                if event == "snapshot" && !visit(serde_json::from_str(&data.join("\n"))?) {
                    return Ok(());
                }
                event.clear();
                data.clear();
            }
        }
        Err(Error::Stream(std::io::ErrorKind::UnexpectedEof.into()))
    }
}
