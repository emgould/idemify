# Idemify release notes

The first developer alpha is in preparation. Published releases and their dates
are listed on [GitHub Releases](https://github.com/emgould/idemify/releases).

## v0.1.0-alpha.1

This first developer preview is for evaluating how agents identify the same
resource and coordinate changes. There is no earlier public version to migrate
from. Use synthetic data and keep all participants on the same registry snapshot.

### What you can try

- Generate an identifier offline with the Python, TypeScript, Go or Rust SDK.
  The registry contains 32 definitions and 124 shared test cases.
- Compare how two clients handle contention, expiry and retries using the
  SQLite coordination example or the etcd lock demo in the source archive.
- Run the cross-framework examples to see how different tools can agree on
  the target of an edit.

### Security and compatibility

The TypeScript SDK replaces the regular expression used to scan JSON tokens.
The Rust examples require a single typed request object, and the SQLite server
checks namespace authorization before parsing requests. The examples also
update bundled SQLite and replace Chrono with Jiff.

The APIs and snapshot format may change. Live provider validation is incomplete.
The example servers are for local evaluation and lack production failover and
fencing. A lock cannot prevent writes by clients that ignore it.

Download the assets from one release, verify SHA256SUMS, then follow the
included RELEASE.md for installation and the first offline example.
