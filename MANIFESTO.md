# Founding manifesto

Draft 0.1

**Agents should be able to tell when they are trying to do the same thing, even when they come from different providers and work for different people.**

I started designing Phanify, an upcoming open-source unified AI workspace, because I want people to be able to change providers and keep control of their memories and data. That freedom raised a question. How can agents from different providers work together when each sees only its own part of the job?

Consider two agents asked to move the same meeting to Thursday. Each can lock its own request and still send a second update. The requests have different identities. The intended change is the same.

I founded Idemify to give independent systems an open, extensible way to express **what an agent is trying to do and what it would affect**. The test of this standard is whether two teams who have never worked together can build tools that recognize the same work.

## What we stand for

### Name the work precisely

A meeting, an action on that meeting and a particular proposed change are three different things. Moving a meeting to Thursday and moving it to Friday may conflict. Moving it to Thursday twice may be redundant. Adding a guest may still be necessary.

Our draft starts with a shared URI for the resource. We are experimenting with identifiers for actions. Applications use the proposed details and the current state to decide whether two requests overlap, conflict or represent work already done.

### Keep people in control

People and organizations choose what to identify, how much to disclose and which actions require approval. A shared name grants no permission. Each application enforces its own policy.

Teams can use public definitions, extend them or keep an entire registry private. They can construct identifiers offline. No central registration, identity service or designated operator is required.

### Coordinate only where it matters

Identification can stand on its own. Agents can declare activity so others can see work in progress without blocking it. When a change requires exclusive access, participating writers must agree on a key, a namespace and a coordination provider.

We build on proven coordination systems. If a protected write requires a grant and the writer cannot confirm it, the writer must stop. A lock cannot protect against a writer that ignores it unless the resource enforces it. A lock alone cannot guarantee that an action happens exactly once.

### Build a standard the community can lead

The common vocabulary must work across platforms and providers. We welcome providers’ expertise on their own APIs. Anyone can propose a definition, implement the draft or challenge it with a counterexample, with or without a provider’s participation.

Phanify is the intended first adopter. It has no special authority over Idemify. Our goal is a community-led standard. During the founding period, the [Founding Steward](GOVERNANCE.md) is accountable for project decisions and for making the reasoning public.

## Help us test the idea

Bring us two real workflows, using synthetic data. Show us where different requests should count as the same work, or where identical-looking requests must remain distinct. Those examples will help shape the [registry](registry/README.md) and the [draft specifications](README.md).

The code, registry and specifications are available under the [MIT license](LICENSE).

— [Eric Gould](https://github.com/emgould), Founder and Founding Steward
