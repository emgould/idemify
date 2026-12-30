//! Single-process, single-authority CPS example. See README for its trust boundary.
mod store;

use anyhow::{ensure, Result};
use axum::{
    body::Bytes,
    extract::{DefaultBodyLimit, State},
    http::{header, HeaderMap, StatusCode, Uri},
    response::{
        sse::{Event, KeepAlive, Sse},
        IntoResponse, Response,
    },
    routing::post,
    Json, Router,
};
use serde::Deserialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::{HashMap, HashSet},
    convert::Infallible,
    env,
    sync::{Arc, Mutex},
    time::Duration,
};
use subtle::ConstantTimeEq;
use tokio::sync::mpsc;
use tokio_stream::{wrappers::ReceiverStream, StreamExt};
use uuid::Uuid;

struct App {
    tokens: HashMap<String, String>,
    store: Mutex<store::Store>,
}
type Shared = Arc<App>;
type Reply = (u16, Value);

fn error(code: u16) -> Reply {
    let name = match code {
        400 => "invalid_request",
        401 => "unauthorized",
        403 => "forbidden",
        404 => "inactive_record",
        409 => "conflict",
        410 => "replay_expired",
        422 => "request_mismatch",
        _ => "unavailable",
    };
    (code, json!({"code":name}))
}

fn uuid(s: &str) -> bool {
    Uuid::parse_str(s).is_ok_and(|id| id.to_string() == s)
}

fn token(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn digest(s: &str) -> String {
    hex::encode(Sha256::digest(s.as_bytes()))
}

fn field<'a>(headers: &'a HeaderMap, name: &str) -> Option<&'a str> {
    let mut values = headers.get_all(name).iter();
    let value = values.next()?.to_str().ok()?;
    values.next().is_none().then_some(value)
}

// Only accept a single JSON object. Serde also accepts positional arrays for structs.
fn decode<'a, T: Deserialize<'a>>(body: &'a [u8]) -> Result<T> {
    ensure!(body.iter().find(|b| !b.is_ascii_whitespace()) == Some(&b'{'));
    let mut decoder = serde_json::Deserializer::from_slice(body);
    let request = T::deserialize(&mut decoder)?;
    decoder.end()?;
    Ok(request)
}

// Explicit deserializers require each nullable field to be present.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Single {
    key: String,
    #[serde(deserialize_with = "Option::<i64>::deserialize")]
    ttl_seconds: Option<i64>,
    #[serde(deserialize_with = "Option::<String>::deserialize")]
    payload: Option<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Many {
    keys: Vec<String>,
    #[serde(deserialize_with = "Option::<i64>::deserialize")]
    ttl_seconds: Option<i64>,
    #[serde(deserialize_with = "Option::<String>::deserialize")]
    payload: Option<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Renew {
    #[serde(deserialize_with = "Option::<i64>::deserialize")]
    ttl_seconds: Option<i64>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Update {
    #[serde(deserialize_with = "Option::<String>::deserialize")]
    payload: Option<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Observe {
    key: String,
}

struct Request {
    ns: String,
    op: String,
    id: String,
    keys: Vec<String>,
    ttl: Option<i64>,
    payload: Value,
    owner_hash: String,
    retry: String,
    capability_hash: String,
}

impl Request {
    fn parse(
        path: &str,
        headers: &HeaderMap,
        body: &[u8],
        capability_hash: String,
    ) -> Result<Self> {
        let parts: Vec<_> = path.split('/').collect();
        let (ns, id, op) = match parts.as_slice() {
            ["", "v0", "namespaces", ns, op @ ("locks" | "lock-batches" | "activities" | "inspect" | "watch")] => {
                (*ns, "", *op)
            }
            ["", "v0", "namespaces", ns, "records", id, op @ ("renew" | "payload" | "release")]
                if uuid(id) =>
            {
                (*ns, *id, *op)
            }
            _ => anyhow::bail!("invalid route"),
        };
        ensure!(uuid(ns));
        let retry = if matches!(op, "inspect" | "watch") {
            ""
        } else {
            let value = field(headers, "idempotency-key").unwrap_or_default();
            ensure!(token(value));
            value
        };
        let mut owner_hash = String::new();
        if !id.is_empty() {
            let value = field(headers, "ownership-token").unwrap_or_default();
            ensure!(token(value));
            owner_hash = digest(value);
        }
        if op != "release" {
            ensure!(field(headers, "content-type")
                .and_then(|s| s.split(';').next())
                .is_some_and(|s| s.trim().eq_ignore_ascii_case("application/json")));
        }
        let mut keys = vec![];
        let mut ttl = None;
        let mut payload = None;
        match op {
            "locks" | "activities" => {
                let data: Single = decode(body)?;
                keys.push(data.key);
                ttl = data.ttl_seconds;
                payload = data.payload;
            }
            "lock-batches" => {
                let data: Many = decode(body)?;
                keys = data.keys;
                ensure!((1..=64).contains(&keys.len()));
                ensure!(keys.iter().collect::<HashSet<_>>().len() == keys.len());
                ttl = data.ttl_seconds;
                payload = data.payload;
            }
            "renew" => ttl = decode::<Renew>(body)?.ttl_seconds,
            "payload" => payload = decode::<Update>(body)?.payload,
            "release" => ensure!(body.is_empty()),
            _ => keys.push(decode::<Observe>(body)?.key),
        }
        ensure!(keys.iter().all(|k| (1..=2048).contains(&k.chars().count())));
        ensure!(payload.as_ref().is_none_or(|s| s.chars().count() <= 4096));
        ensure!(ttl.is_none_or(|s| (1..=86400).contains(&s)));
        Ok(Self {
            ns: ns.into(),
            id: id.into(),
            op: op.into(),
            keys,
            ttl,
            payload: json!(payload),
            owner_hash,
            retry: retry.into(),
            capability_hash,
        })
    }
}

enum Output {
    Json(Reply),
    Stream(mpsc::Receiver<Value>),
}

impl IntoResponse for Output {
    fn into_response(self) -> Response {
        let mut response = match self {
            Self::Json((204, _)) => StatusCode::NO_CONTENT.into_response(),
            Self::Json((code, value)) => {
                (StatusCode::from_u16(code).unwrap(), Json(value)).into_response()
            }
            Self::Stream(rx) => {
                let stream = ReceiverStream::new(rx).map(|snapshot| {
                    Ok::<_, Infallible>(
                        Event::default()
                            .event("snapshot")
                            .data(snapshot.to_string()),
                    )
                });
                Sse::new(stream)
                    .keep_alive(KeepAlive::default())
                    .into_response()
            }
        };
        response
            .headers_mut()
            .insert(header::CACHE_CONTROL, "no-store".parse().unwrap());
        response
    }
}

async fn handle(
    State(db): State<Shared>,
    uri: Uri,
    headers: HeaderMap,
    body: Result<Bytes, axum::extract::rejection::BytesRejection>,
) -> Output {
    let Some(auth) = field(&headers, "authorization").and_then(|v| v.strip_prefix("Bearer "))
    else {
        return Output::Json(error(401));
    };
    let Some(ns) = uri.path().split('/').nth(3).filter(|ns| uuid(ns)) else {
        return Output::Json(error(400));
    };
    let capability_hash = digest(auth);
    let Some(expected) = db.tokens.get(ns) else {
        return Output::Json(error(403));
    };
    if !bool::from(expected.as_bytes().ct_eq(capability_hash.as_bytes())) {
        return Output::Json(error(403));
    }
    let Ok(body) = body else {
        return Output::Json(error(400));
    };
    let Ok(req) = Request::parse(uri.path(), &headers, &body, capability_hash) else {
        return Output::Json(error(400));
    };
    tokio::task::spawn_blocking(move || {
        let mut db = db
            .store
            .lock()
            .map_err(|_| anyhow::anyhow!("store unavailable"))?;
        db.execute(req)
    })
    .await
    .ok()
    .and_then(|r| r.ok())
    .unwrap_or(Output::Json(error(503)))
}

#[tokio::main]
async fn main() -> Result<()> {
    let mut tokens: HashMap<String, String> = serde_json::from_str(&env::var("CPS_NAMESPACES")?)?;
    ensure!(!tokens.is_empty());
    for (ns, secret) in &mut tokens {
        ensure!(
            uuid(ns) && token(secret),
            "expected lowercase UUID and 64 lowercase hex characters"
        );
        *secret = digest(secret);
    }
    let db = Arc::new(App {
        tokens,
        store: Mutex::new(store::Store::open(&env::var("CPS_DB")?)?),
    });
    let timer = db.clone();
    tokio::spawn(async move {
        loop {
            tokio::time::sleep(Duration::from_millis(100)).await;
            let db = timer.clone();
            let result =
                tokio::task::spawn_blocking(move || db.store.lock().unwrap().expire()).await;
            if !matches!(result, Ok(Ok(()))) {
                eprintln!("Expiry processing failed. Closing authority.");
                std::process::exit(1);
            }
        }
    });
    let app = Router::new()
        .route("/{*path}", post(handle))
        .layer(DefaultBodyLimit::max(2 * 1024 * 1024))
        .with_state(db);
    let listener = tokio::net::TcpListener::bind(
        env::var("CPS_BIND").unwrap_or_else(|_| "127.0.0.1:8080".into()),
    )
    .await?;
    println!("Listening on {}", listener.local_addr()?);
    axum::serve(listener, app).await?;
    Ok(())
}
