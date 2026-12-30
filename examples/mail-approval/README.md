# Who can the agent email?

A user allows Agent A to send from the work account to Alex and Sam. Lee is outside the list. A real MCP client and server use a synthetic outbox. No mail credentials, model, lock service or external mail transport are involved.

| To | Cc | Bcc | Unlisted policy | Outcome |
| --- | --- | --- | --- | --- |
| Alex | Sam | — | Either | Simulate one send without prompting |
| Alex | Sam | Lee | Ask | Show all destinations and content. Require explicit approval for this draft only |
| Alex | Sam | Lee | Reject | Block the entire message without prompting |
| Alex | — | Invalid address | Either | Block before elicitation |

## Try both modes

Run from the repository root in a Python 3.12 virtual environment. Use a POSIX shell.

```sh
python -m pip install -e tools/registry -r examples/mcp/requirements.txt
idemify registry export --output registry.json
python examples/mail-approval/run.py --interactive
```

Enter **yes**, **no** or **cancel** when the trusted client asks about Lee. The second server uses reject mode. It never asks for an override. Only the trusted launcher configures the policy. To change the enabled recipients, edit the list passed to MailHost in server.py.

## Where Idemify fits

A contact can have multiple addresses. A message has an ID only after a provider creates it. The [recipient definition](../../registry/taxonomies/mail/recipient.yaml) identifies the actual destination across sending providers.

```python
from idemify import Registry

recipient = Registry.load("registry.json").definition("mail", None, "recipient")
key = recipient.identify({"address": "alex@example.org"})
assert key == "idemify:mail/recipients/alex%40example.org"
```

The [host](mail_policy.py) constructs keys the same way for the list and the delivery envelope. For this one account and agent, it requires every recipient key to match. The same policy applies to To, Cc and Bcc. The approval prompt is private to the sender. A rejection never silently drops an address or sends to a subset. The approved draft is immutable, and changing the policy invalidates a pending decision. Approval never expands the list.

This example deliberately accepts only individual bare addresses from a limited ASCII subset. It lowercases the DNS domain before constructing the key and preserves local-part case, dots and plus tags. The SDK encodes raw strings. It does not parse or validate email syntax. See [RFC 5321 §2.3.11](https://www.rfc-editor.org/rfc/rfc5321#section-2.3.11).

Before using a real connector, bind policy to the authenticated principal, tenant, sending account and action. Resolve groups and aliases before checking the final envelope, or block when membership is unknown. Revalidate the exact recipients, content, attachments, provider permissions and policy at dispatch. Forwarding beyond the original destination is outside this policy. Treat keys like personal data because percent encoding is reversible. Keep Bcc addresses out of logs and recipient-visible headers.

## Automated checks

```sh
PYTHONPATH=sdk/python python -m unittest discover -s examples/mail-approval -v
python examples/mail-approval/run.py
```

The scripted client accepts once, then declines and cancels subsequent attempts. Unit tests inspect the outbox and cover lookalikes, malformed addresses, scope and policy changes. The [website](../../site/README.md) illustrates both modes with editable checkboxes and synthetic recipients.
