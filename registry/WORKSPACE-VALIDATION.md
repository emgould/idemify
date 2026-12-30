# Google Workspace / Microsoft 365 architectural acceptance exercise

Status: draft definitions, synthetic construction evidence only. Provider references accompany each leaf; not all references or lifecycle claims have been independently rechecked in this pass. No live provider tests have been performed. Do not deploy for cross-account coordination until scope and alias resolution are validated.

## Results

- mail/google.com/mailbox: Gmail mailbox identified by the owning Google account, not me or email alias; account-to-mailbox mapping requires validation.
- mail/google.com/message: Stored Gmail message, not RFC Message-ID; draft edits should use draft identity.
- mail/google.com/conversation: Gmail thread within a mailbox.
- mail/google.com/draft: Stable draft container; underlying message can be replaced.
- mail/google.com/label: Gmail label, not a folder or label display name.
- mail/microsoft.com/mailbox: Exchange mailbox; authoritative owner identity and tenant/cloud scope must be resolved.
- mail/microsoft.com/message: Exchange message including draft state; use immutable ID; archive/export boundaries may change identity.
- mail/microsoft.com/conversation: Mailbox-scoped conversation grouping, not a globally shared thread.
- mail/microsoft.com/folder: Mail folder using provider ID, not well-known alias.
- contacts/google.com/contact: Saved CONTACT source record, not merged Person representation; source stability across merges pending.
- contacts/google.com/group: Contact group using provider resource name, not display name.
- contacts/microsoft.com/contact: Saved Outlook contact, not the person described; immutable ID within mailbox.
- contacts/microsoft.com/folder: Outlook contact folder using provider ID.
- file/google.com/drive: Shared drive identified by its provider ID; not My Drive alias.
- file/google.com/item: Drive file or folder including Docs, Sheets and Slides; shortcuts are distinct items, resolve target when acting on target.
- file/google.com/worksheet: Sheet within spreadsheet; sheetId as decimal string, not title.
- file/google.com/slide: Slide page objectId within presentation, not position.
- file/google.com/document-tab: Docs tab ID within document, not tab title.
- file/google.com/comment: Drive comment scoped to file.
- file/microsoft.com/drive: OneDrive or SharePoint drive using authoritative ID.
- file/microsoft.com/item: DriveItem including file or folder; resolve remoteItem source when acting on shared target; cross-drive moves may change identity.
- file/microsoft.com/worksheet: Excel worksheet using worksheet ID, not name or index.
- task/google.com/list: Google Tasks list using provider ID; not @default alias.
- task/google.com/task: Google task scoped to list; move behavior requires validation.
- task/microsoft.com/list: Microsoft To Do list using provider ID.
- task/microsoft.com/task: Microsoft To Do task scoped to list; ID can change on move.

Existing calendar collection/event definitions remain unchanged. Recurring event identity is deferred pending recurrence/occurrence and shared-owner validation. Microsoft draft uses message identity rather than a duplicate leaf; Google draft is a separate container. Files, folders and whole documents/spreadsheets/presentations share the item definition. No hierarchy or implicit exclusion is introduced. Worksheet and slide keys are independent composite identities. Account/mailbox identity is an unresolved harness responsibility, not an arbitrary email address or alias. Provider-specific tenant/cloud scope must be validated before claiming global equivalence.

Deferred: logical meetings, recurring occurrence stability, Microsoft slide/tab/comment APIs and stable identities, personal Google drive root identity, attachments, category identity, range overlap, account/tenant resolution, shared resource aliases and live tests. No new schema fields were necessary for these draft leaves.

## Acceptance tests

Run the registry CLI and all four SDK vector suites. Synthetic IDs are not provider fixtures. For live validation use authorized disposable accounts and test resources: compare Docs/Sheets/Slides and Drive file IDs; compare shared source IDs across users; move Outlook items and check immutable IDs; replace Gmail drafts and compare draft IDs; rename worksheets; test recurring events and contact merges; verify account/tenant scope. Record evidence separately from synthetic vectors. A provider-specific mapping remains the harness's responsibility.

## Flat registry

The taxonomy is a selector, not a parent/child relation. Identity scope is expressed by required attributes. No separate whole-document, spreadsheet, presentation or folder identity when the underlying item is the same. Microsoft and Google need not have symmetrical leaves. No CPS changes.
