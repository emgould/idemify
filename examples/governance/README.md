# Corporate policy across agent tools

A support assistant can email an approved partner through either Gmail or Microsoft Graph. Both adapters identify the operation as `idemify:action/mail/send`. The recipient has a separate Idemify resource URI. Switching connectors leaves the decision unchanged. Switching recipients can require a support lead's approval.

Run from the repository root with Python 3.11 or later.

```sh
python -m pip install -e tools/registry
idemify registry export --output registry.json
python examples/governance/run.py
python -m unittest discover -s examples/governance -v
```

## Try a company-specific operation

The example validates [shared](shared.yaml) and [company](acme.yaml) definitions and adds them in memory to the exported registry. Both are synthetic. The proposed action taxonomy is experimental.

| Action | Target | Host decision |
| --- | --- | --- |
| `idemify:action/acme.example/payment/refund` | Invoice 42 | Support and finance can refund up to $100. Larger amounts require finance approval. |
| `idemify:action/acme.example/payroll/adjust` | Payroll worksheet 7 | HR can request approval. All other roles are denied. |
| `idemify:action/document/delete` | Invoice 42 | Denied for every role. |

To add a company operation, bind its trusted adapter to a domain and verb in [run.py](run.py), resolve its target and supply a policy rule and tests. Unmatched requests are denied. The invoice file stands in for a billing record. Amounts use integer USD cents.

## Enforcement boundary

This simulation evaluates policy only. An ask decision pauses the request. No approvals are collected and no external tools run. See [elicitation](../authorization/README.md) and [whole-message recipient checks](../mail-approval/README.md).

A real host authenticates the caller, derives the action from the actual tool and resolves all targets. It must control execution, bind approval to the exact request and recheck policy before acting. Keep private definitions and rules in trusted company storage. The website includes the synthetic results, so never substitute private information in these fixtures.

## Proposal for registry discussion

Should the shared registry define operation types alongside resource types? The existing SDK can identify both from YAML without a separate protocol. A generic template accepts misspellings like `mail/sned`, so trusted adapter mappings currently define the vocabulary. A URI alone grants no authority.

The tests show that the current schema rejects both a fixed template with zero attributes and an enum on a verb. A fixed definition per operation would make each entry independently reviewable. Separate domain and verb enums could still allow invalid pairs. Prefer testing fixed definitions across the SDKs before changing the schema. Open a public taxonomy proposal under [project governance](../../GOVERNANCE.md) before adopting shared names.
