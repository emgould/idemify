# Security model
Draft 0.1

## Report a vulnerability

In the public repository, open [Security → Advisories](https://github.com/emgould/idemify/security/advisories) and select **Report a vulnerability**. The Founding Steward handles reports during the founding period.

Include the affected version or commit, expected behavior, impact and a sanitized reproduction. Remove real identifiers, credentials, access tokens and private logs. Never disclose details in an issue, pull request or discussion.

If the form is unavailable, ask the maintainer to restore the private reporting channel. A public request should say only “Please enable private vulnerability reporting.” Wait for a working private channel before sharing details.

## Scope

Trust boundaries: harness, registry distribution, coordination provider, external resource provider. Registry definitions are data, not executable code. Treat third-party definitions as untrusted until reviewed and pinned by participants.

Use authenticated encrypted transport for coordination; keep namespace capability and ownership credentials secret. Namespace UUID is not a secret. Token rotation, revocation, rate limits, quotas, payload bounds and abuse controls require provider design. Capability holders may intentionally deny access by acquiring locks; no mandatory identity system solves that trust problem.

Participants may agree on deterministic hashing, keyed hashing or deterministic encryption of identifiers. The provider remains unaware of transformations. Authentication credentials must be separate from transformation secrets. Plain hashes may leak predictable identifiers. Payload confidentiality can be handled by participants; exact requirements remain open.

Advisory locks do not constrain nonparticipants or stale clients. External enforcement, fencing and provider idempotency can strengthen protection where supported. A crash between external mutation and completion leaves an uncertain outcome; reconcile rather than blindly retry. Fail closed when coordination is required but unavailable. Namespace migration must prevent concurrent authoritative grants.

Activity declarations are unverified participant assertions, not authenticated agent identities or evidence of actual work. They may reveal sensitive project details or be used to mislead or flood other participants. Apply namespace authorization, quotas, payload bounds and ownership checks to both record types; never expose ownership credentials in inspection or watch. Participants choose what to disclose and how much to trust declarations. Absence or expiry is not proof that work has stopped.

No live security testing or production assurance is claimed.
