# Idemify founding governance

Idemify is an open standard for identifying shared resources and coordinating work across independent systems. This document explains who makes decisions about the official project during its founding period.

## What we govern

The project maintains the Resource Identification Standard (RIS), the Coordination Protocol Specification (CPS), the public registry, SDKs, reference implementations and releases.

Anyone can implement either standard, operate a commercial service, extend the taxonomy or maintain a private registry without asking permission. The [MIT license](LICENSE) covers the project's code, registry and specifications. Project approval determines what Idemify includes in its own releases.

## Founding principles

- Participants choose which resources to identify, which definitions to share and where to coordinate. They can use identification independently of coordination.
- Idemify requires no central registration, mandatory identity service or designated coordination operator.
- The shared standard is vendor-neutral. We welcome companies as contributors and as stewards of definitions for their own APIs.
- Sponsorship, employment, infrastructure support and early adoption give no organization preferential authority over the standard.
- Technical decisions and their reasoning are public. We handle sensitive vulnerability reports through the [security process](SECURITY.md).

## Founding Steward

**Eric Gould ([@emgould](https://github.com/emgould))** is the Founding Steward. He safeguards these principles, appoints maintainers, delegates responsibility and has final authority over project direction and unresolved disputes during the founding period.

At launch, Eric also maintains the components and registry, administers the repository, handles private security reports and approves and publishes releases. While he is the sole maintainer, he may merge his own changes after the required checks pass. Significant decisions still require a public explanation.

## Maintainers

Contributors can become maintainers through sustained contributions, sound technical judgment and constructive review. The Founding Steward records appointments and their scope here. Maintainers can approve routine changes within their areas, including documentation, bug fixes and SDK improvements consistent with the specifications.

Registry maintainers look after community definitions. They review new entries, help contributors resolve conflicting evidence and check that changes preserve interoperability.

## Provider stewardship

An API provider can take responsibility for specific definitions through named, authorized representatives. **A Provider Steward has final technical approval for compatible changes within its delegated scope.** Once the required checks pass, no second Idemify technical approval is needed. A maintainer may perform the merge if repository permissions require it.

Delegation covers only the named API and definitions, wherever they appear in a URI. It gives no authority over a parent taxonomy, another provider, universal encoding rules or the coordination protocol.

For example, if Google accepted stewardship of the [Google Calendar event definition](registry/taxonomies/calendar/google.com/event.yaml), its representative could approve a clarification about retrieving the calendar ID. A change that caused clients to generate different keys for the same event would require an Idemify migration decision. That delegation would not extend to Google Drive.

### How to participate

Open an issue identifying the provider, API, proposed representatives and definitions by taxonomy, provider and node. The Founding Steward verifies authorization through a provider-controlled channel and records the agreed scope, GitHub accounts, effective date and decision here. Private verification correspondence stays private.

**There are no active delegations.** All definitions are community maintained.

A provider may review a particular revision without taking on ongoing maintenance. Record that review against the revision. Neither review nor stewardship establishes that a definition has passed live interoperability tests.

Participation is voluntary. Providers may withdraw. If a provider becomes inactive, loses authorization or misuses its authority, the Founding Steward may return the definitions to community maintenance. When practical, contact the provider first and give it an opportunity to respond. Record the reason for the change. Existing definitions and keys remain in place.

## How decisions are made

Anyone can [propose a change](CONTRIBUTING.md). Use a pull request for routine work. For changes to the shared standards, top-level taxonomy, governance or existing resource identities, start with a public issue describing the problem, proposed behavior and affected implementations.

The responsible maintainer or steward invites affected contributors to comment and seeks agreement on the technical merits. Anyone may raise an objection with evidence in the issue or pull request. The Founding Steward settles remaining disputes, explains the decision and preserves significant decisions in the [decision log](decisions/DECISIONS.md).

The Founding Steward may intervene in a delegated decision only for a scope violation, a threat to compatibility or security, or misuse of delegated authority. Explain the grounds publicly as soon as disclosure is safe.

## Protecting existing identities

Two clients can each acquire a lock for the same file if a registry change makes them generate different keys. Even a technically correct change can create this problem during an upgrade.

Before approving a change that splits, combines or otherwise changes existing identities, Idemify requires examples of old and new keys, tests, and a migration plan covering mixed versions and rollback. If clients cannot safely coexist, agree on a coordinated cutover or defer the change.

## How governance evolves

As independent contributors and adopters join, the project can delegate more decisions, introduce formal proposals or establish a technical steering group. Review these needs before beta. Any transfer of stewardship should identify who will assume responsibility, how decisions will be made and how access will be handed over. A release milestone alone does not transfer control.
