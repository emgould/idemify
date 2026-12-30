# Developer alpha launch checklist

Use the version in [VERSION](VERSION) for the next developer preview. This is a developer evaluation of the draft contracts. See the [roadmap](ROADMAP.md) for beta and stable criteria. This page records the plan. A checkbox requires human confirmation before launch.

## Before freezing the source

- [ ] Review the final diff, definitions, test data, media rights, license notices, naming and brand clearance. Scan the tracked files for secrets, private references and personal information. Check the demo media separately.
- [ ] Verify that actual repository permissions and the private reporting channel match the [founding responsibilities](GOVERNANCE.md#founding-steward). Preserve delegation and decision records in the clean export. Verify the [contribution guide](CONTRIBUTING.md).
- [ ] Confirm the main-branch Checks and Coordination demos workflows pass. Verify both platform builds and try [the bundle](RELEASE.md) in a clean environment. Keep the registry schema version independent of the alpha release.
- [ ] Explain outstanding live provider and Phanify validation. Record the exact reviewed commit and tree ID outside the release tree.

## Start with one public commit

A fresh repository starts with an empty GitHub PR and issue list. Replacing the default branch alone leaves repository metadata behind. Treat the existing private repository as the development archive until the launch has been verified.

1. After code freeze, use a clean checkout with Git 2.30+ and a new sibling directory. Run `bash tools/release/clean-start.sh REVIEWED_COMMIT ../idemify-launch` using the actual reviewed commit hash. The script creates one local root commit, checks that the tracked tree is identical and adds no remote. It refuses an existing destination.
2. Inspect the export. Confirm the public author identity, release assets and README links. The script does not remove references embedded in source files. Resolve any problem in development and repeat with a new directory.
3. Rename the development repository to a private archive name, update existing collaborators' remotes, and create an empty private repository at the intended public name. Do not initialize a README, license or template there. Review access and Actions permissions. Prepare the [launch rulesets and reporting checks](tools/release/rulesets/README.md) for the new repository.
4. From the clean directory push **only main** to the new empty repository. Never mirror the archive. Verify the public candidate has one root commit and no inherited PRs or tags. After the first push, apply the launch rulesets as soon as the repository plan permits. Rerun Checks and Coordination demos there. Rebuild from that commit so COMMIT points at the new history.
5. Confirm the new repository's settings and visibility before public launch. Do not delete the original until recovery and retention have been reviewed. The local export script cannot erase GitHub records, backups, clones or forks.

## Help developers and coding agents find Idemify

- [ ] On the public repository, set the About description to “A draft resource identity registry and coordination protocol for AI agents, MCP tools and API clients that need to prevent conflicting writes.”
- [ ] Add relevant topics such as `ai-agents`, `multi-agent-systems`, `model-context-protocol`, `concurrency-control`, `resource-identification`, `distributed-locking` and `idempotency`.
- [ ] From a signed-out browser, verify the README, [worked example](docs/agent-coordination.md), [agent instructions](AGENTS.md), [skill](.agents/skills/idemify/SKILL.md) and release downloads. Try the example in a clean checkout.
- [ ] If using YouTube, review the unlisted film and captions before launch. Publish as “How AI agents coordinate changes to the same resource | Idemify”. Link the public repository and worked example from the description. Add the verified watch link to the README and retain the MP4 download.

## Verify the public repository before announcing it

- [ ] Enable private vulnerability reporting as soon as the repository is public. Verify the [security form](SECURITY.md) from a signed-in account without administrative access. Confirm the steward receives security notifications.
- [ ] Verify the active [branch and tag rules](tools/release/rulesets/README.md) on the launch repository. Check a real PR for missing or unexpectedly optional jobs.
- [ ] Verify the [interactive demo](site/README.md) in a fresh browser. Once the site is live, check HTTPS at idemify.org before adding the hosted link to the README. Keep the local instructions.

## Activate public badges

Checks covers the registry, four SDKs, cross-language interoperability, server, Docker, Phanify simulation and package jobs. The platform badge describes the standard. Idemify is platform agnostic. The current package jobs verify builds on Linux and macOS. Docker verification runs on Linux. The license badge links to the MIT terms.

- [x] Reviewed the public CodeQL and Scorecard runs on `main` and activated both README badges.
- [x] Registered [Idemify with OpenSSF Best Practices](https://www.bestpractices.dev/projects/19093). The live badge reports assessment progress.
- [ ] Verify badge images and destinations in a signed-out browser.

```markdown
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/emgould/idemify/badge)](https://scorecard.dev/viewer/?uri=github.com/emgould/idemify)
[![CodeQL](https://github.com/emgould/idemify/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/emgould/idemify/actions/workflows/codeql.yml)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/19093/badge)](https://www.bestpractices.dev/projects/19093)
```

## Cut the prerelease

- [ ] Write a [changelog](CHANGELOG.md) section headed `## <exact VERSION>` for this release. Summarize changes, upgrade impact and limitations. Identify every publicly known runtime vulnerability fixed in Idemify with its assigned CVE or equivalent identifier. Review the generated RELEASE-NOTES.md before publication.

- [ ] Protect version tags. Confirm VERSION and SDK package versions agree. Create the exact reviewed version tag on the new repository only after launch approval.
- [ ] The [Checks workflow](.github/workflows/check.yml) builds from a tracked checkout, runs the suites, verifies the packages and uploads the Linux bundle. A matching version tag push creates a **draft prerelease** only after the suites and both platform builds pass. Pull requests and manual checks cannot publish a release.
- [ ] Verify the draft tag, COMMIT, [signed provenance and checksums](RELEASE.md), license, package contents and limitations. Confirm release immutability is enabled. Approve publication manually. Do not move an existing tag. If corrections are needed, prepare a new alpha version.
- [ ] Confirm a fresh user can follow RELEASE.md. GitHub release downloads are the first channel. No npm, PyPI, crates.io, Go module tag or container registry publication is automated.

## Search and discovery

Before publication

- [ ] From a clean checkout, follow [the site instructions](site/README.md). Verify all four SDK examples, the eleven canonical pages, byte-identical assets, deterministic rebuild, sitemap, robots and both experimental discovery files.
- [ ] Review an access-controlled preview. Open each guide directly with scripts disabled. Check examples, links, demo navigation, film playback and fallback, registry and layout at 320, 390 and 1440 pixels. Keep preview credentials outside the repository.

After authorized publication and DNS setup

- [ ] Check anonymous HTTPS on idemify.org. Confirm HTTP and www redirect to the apex HTTPS origin. Fetch all eleven sitemap URLs directly and require 200 responses. Expect 404 for an unknown path. Inspect response headers for indexing restrictions.
- [ ] Fetch robots.txt, sitemap.xml, llms.txt, llms-full.txt, registry.json, idemify.mp4 and social.png. Verify source links and add working guide links to README.md and relevant developer documentation while preserving local setup.
- [ ] Run Schema.org Validator and applicable Google Rich Results tests. Inspect a social preview, rendered content, mobile usability and load performance, especially the film.
- [ ] Verify the domain in Google Search Console and Bing Webmaster Tools. Preserve existing DNS records and keep verification credentials outside the repository. Submit the sitemap to both, inspect the homepage and representative guides and request indexing where appropriate.
- [ ] Record dates, URLs and outcomes. At one and four weeks review coverage, canonical selection, crawl errors and queries. File follow-ups for observed problems. Ranking and inclusion in AI answers are outside the release criteria.
