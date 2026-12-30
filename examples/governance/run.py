"""Run from the checkout root. Decisions only, no operations are executed."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "sdk/python"))
sys.path.insert(0, str(ROOT / "tools/registry"))
from idemify import Registry
from registry_cli import load, validate_definition


def extended_registry():
    """Load only this demo's two public fixtures, never a user's private directory."""
    data = json.loads((ROOT / "registry.json").read_text())
    schema = json.loads((ROOT / "registry/schemas/resource-definition.schema.json").read_text())
    for name in ("shared.yaml", "acme.yaml"):
        leaf = load(HERE / name)
        validate_definition(leaf, schema)
        data["definitions"].append(leaf)
    # The SDK rejects duplicate selectors. The on-disk release snapshot stays unchanged.
    return Registry.from_json(json.dumps(data))


# Trusted adapter bindings. A caller cannot provide a verb, scope or authorization.
BINDINGS = {
    "gmail.send": (None, "mail", "send"),
    "graph.sendMail": (None, "mail", "send"),
    "drive.delete": (None, "document", "delete"),
    "hr.adjustPayroll": ("acme.example", "payroll", "adjust"),
    "billing.refund": ("acme.example", "payment", "refund"),
}
# The simulated host authenticates each agent and supplies its role.
AGENTS = {"Support assistant": "support", "Finance assistant": "finance", "HR assistant": "hr"}


class Company:
    def __init__(self):
        reg = extended_registry()
        self.actions = {
            tool: reg.identify("action", provider, "operation", {"domain": domain, "verb": verb})
            for tool, (provider, domain, verb) in BINDINGS.items()
        }
        self.partner = reg.identify("mail", None, "recipient", {"address": "alex@example.org"})
        self.outside = reg.identify("mail", None, "recipient", {"address": "lee@example.net"})
        self.payroll = reg.identify("file", "google.com", "worksheet",
                                    {"file_id": "payroll", "sheet_id": "7"})
        self.invoice = reg.identify("file", "google.com", "item", {"file_id": "invoice-42"})
        self.scenarios = [
            ("Email a partner via Gmail", "gmail.send", self.partner, None),
            ("Email partner via Graph", "graph.sendMail", self.partner, None),
            ("Email an outside recipient", "graph.sendMail", self.outside, None),
            ("Refund $45 against invoice 42", "billing.refund", self.invoice, 4500),
            ("Refund $500 against invoice 42", "billing.refund", self.invoice, 50000),
            ("Adjust the payroll worksheet", "hr.adjustPayroll", self.payroll, None),
            ("Delete invoice 42", "drive.delete", self.invoice, None),
            ("Invoke an unmapped tool", "other.run", self.invoice, None),
        ]

    def decide(self, agent, tool, target, cents=None):
        role = AGENTS.get(agent)
        action = self.actions.get(tool)
        if not role or not action or not target:
            return "deny", "The agent, tool or target could not be resolved."
        if action == "idemify:action/document/delete":
            return "deny", "Company policy blocks document deletion for every agent."
        if action == "idemify:action/mail/send" and role == "support":
            if target == self.partner:
                return "allow", "Support can email this approved partner through either connector."
            if target == self.outside:
                return "ask", "An unlisted recipient requires the support lead’s approval."
        if action == "idemify:action/acme.example/payment/refund" and target == self.invoice:
            if role in ("support", "finance") and type(cents) is int and cents > 0:
                if cents <= 10000:
                    return "allow", "Support and finance may refund up to $100 on this invoice."
                return "ask", "Refunds above $100 require a finance manager’s approval."
        if action == "idemify:action/acme.example/payroll/adjust" and target == self.payroll:
            if role == "hr":
                return "ask", "HR can propose this change. The payroll lead must approve it."
            return "deny", "Only HR can request a change to this worksheet."
        return "deny", "No rule permits this combination of role, action and target."

    def matrix(self):
        rows = []
        for title, tool, target, cents in self.scenarios:
            binding = BINDINGS.get(tool)
            vocabulary = ("Acme private" if binding[0] else "Shared") if binding else None
            rows.append(dict(title=title, tool=tool, target=target, action=self.actions.get(tool),
                             vocabulary=vocabulary,
                             decisions={agent: self.decide(agent, tool, target, cents)
                                        for agent in AGENTS}))
        return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = Company().matrix()
    if args.json:
        print(json.dumps(rows))
    else:
        for row in rows:
            print(row["title"], "→", row["action"] or "unmapped", "→", row["target"])
            for agent, (decision, reason) in row["decisions"].items():
                print(f"  {agent}: {decision} — {reason}")
