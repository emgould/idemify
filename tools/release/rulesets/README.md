# Launch repository protections

These JSON files describe the intended settings for the launch repository. Committing them does not change GitHub settings. Apply them after the initial push to the new repository. Keep write access limited to the steward during setup.

| File | Effect when active |
| --- | --- |
| [main.json](main.json) | Require a current PR, all 11 GitHub Actions jobs and resolved conversations. Block force pushes and deletion. Zero required approvals lets the sole maintainer merge after checks pass. |
| [tag-integrity.json](tag-integrity.json) | Prevent moving or deleting existing version tags, including by the release author. |
| [tag-creation.json](tag-creation.json) | Restrict creation of version tags to the founding steward, GitHub user emgould (1054907). This exception applies only to creation. |

Both tag rules target top-level names matching `v*`, including `v0.1.0-alpha.1`. Review the release author if ownership changes. Keep the two tag rules separate so the creation exception cannot bypass the integrity rule.

## Apply once

1. Check the owner, repository name and first commit. In **Settings → Rules → Rulesets**, inspect existing rules before adding any. If the plan requires a public repository, apply the rules at the visibility change before accepting contributions or tagging.
2. [Import each JSON file](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository). Review the target, bypass list and enforcement before saving. Confirm all three are active. If an import cannot resolve the user or check source, stop and verify the account and GitHub Actions source on this repository.
3. Inspect a real PR. Confirm the required jobs match Checks and Coordination demos, including macOS and Linux packaging. Verify pending jobs prevent merge. The tag-only draft and private-repository skips are intentionally excluded. Update rules alongside any workflow job rename.
4. Check both tag rules against the intended name in Settings. Verify the creator and confirm no exceptions on updates or deletions. Never push a test version tag to the release repository because a version tag starts the release workflow.

## Private reports

Once public, enable [private vulnerability reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository) and verify the [reporting instructions](../../../SECURITY.md) from a signed-in non-maintainer account. Open the form without submitting a false report. Confirm the steward's notification settings. Do not advertise a mailbox until delivery has been tested.
