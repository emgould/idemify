PRAGMA locking_mode=EXCLUSIVE;
PRAGMA journal_mode=DELETE;
PRAGMA synchronous=FULL;
BEGIN EXCLUSIVE;
CREATE TABLE IF NOT EXISTS records(
    id TEXT PRIMARY KEY, ns TEXT NOT NULL, k TEXT NOT NULL,
    exclusive_lock INTEGER NOT NULL, expiry INTEGER, verifier TEXT NOT NULL, body TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_lock ON records(ns,k) WHERE exclusive_lock=1;
CREATE INDEX IF NOT EXISTS by_key ON records(ns,k);
CREATE INDEX IF NOT EXISTS by_expiry ON records(expiry);
CREATE TABLE IF NOT EXISTS revisions(
    ns TEXT NOT NULL, k TEXT NOT NULL, rev INTEGER NOT NULL, PRIMARY KEY(ns,k)
);
CREATE TABLE IF NOT EXISTS receipts(
    ns TEXT NOT NULL, capability TEXT NOT NULL, retry TEXT NOT NULL, fingerprint TEXT NOT NULL,
    status INTEGER NOT NULL, body TEXT NOT NULL, until_ms INTEGER NOT NULL,
    PRIMARY KEY(ns,capability,retry)
);
CREATE INDEX IF NOT EXISTS by_retention ON receipts(until_ms);
COMMIT;
