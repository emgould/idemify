# Idemify release notes

See [GitHub Releases](https://github.com/emgould/idemify/releases) for published previews and publication dates.

## v0.1.0-alpha.2

This developer preview adds signed build provenance and documents the design
decisions behind Idemify. The registry snapshot, identifier format and
coordination protocol are unchanged from alpha.1.

### Verify the download

Download the attached assets together, including `provenance.sigstore.json`
and `SHA256SUMS`. Follow
[the verification instructions](https://github.com/emgould/idemify/blob/v0.1.0-alpha.2/RELEASE.md)
before installing a package. GitHub locks the tag and attached files on
publication. The earlier alpha.1 release remains unsigned.

### Explore the design

Browse [all 29 architecture decisions](https://github.com/emgould/idemify/blob/v0.1.0-alpha.2/decisions/DECISIONS.md)
or follow the links from the specifications. The expanded founding summaries
distinguish the historical decisions from editorial analysis.

### Compatibility

- The optional Phanify example pins MCP 1.30.0 to match its FastMCP fixture
  and CI environment.
- The registry CLI requires PyYAML >=6.0.5,<7 and jsonschema >=4.26.0,<5.
  Building it requires setuptools >=84.2.1.
- Keep participants on the same reviewed snapshot. Use synthetic resources.
  Live provider validation remains incomplete and the example servers lack
  production failover and fencing.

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
