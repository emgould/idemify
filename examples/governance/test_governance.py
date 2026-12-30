import unittest
from run import Company, extended_registry


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.org = Company()

    def test_tool_equivalence(self):
        for tool in ("gmail.send", "graph.sendMail"):
            self.assertEqual(self.org.actions[tool], "idemify:action/mail/send")
            self.assertEqual(self.org.decide("Support assistant", tool, self.org.partner)[0], "allow")
            self.assertEqual(self.org.decide("Support assistant", tool, self.org.outside)[0], "ask")

    def test_private_and_shared_are_distinct(self):
        reg = extended_registry()
        shared = reg.identify("action", None, "operation", {"domain": "payroll", "verb": "adjust"})
        self.assertEqual(shared, "idemify:action/payroll/adjust")
        self.assertEqual(self.org.actions["hr.adjustPayroll"], "idemify:action/acme.example/payroll/adjust")
        self.assertEqual(self.org.decide("Support assistant", "hr.adjustPayroll", self.org.payroll)[0], "deny")
        self.assertEqual(self.org.decide("HR assistant", "hr.adjustPayroll", self.org.payroll)[0], "ask")
        self.assertEqual(self.org.decide("HR assistant", "hr.adjustPayroll", self.org.invoice)[0], "deny")

    def test_limits(self):
        for cents, expected in [(1, "allow"), (10000, "allow"), (10001, "ask"), (0, "deny"),
                                (-1, "deny"), (None, "deny"), (True, "deny"), (0.5, "deny")]:
            self.assertEqual(self.org.decide("Finance assistant", "billing.refund",
                                              self.org.invoice, cents)[0], expected)

    def test_fail_closed(self):
        typo = extended_registry().identify("action", None, "operation",
                                              {"domain": "mail", "verb": "sned"})
        for tool in ("other.run", "drive.delete", typo, "idemify:action/mail/send"):
            self.assertEqual(self.org.decide("Support assistant", tool, self.org.partner)[0], "deny")
        self.assertEqual(self.org.decide("unknown", "gmail.send", self.org.partner)[0], "deny")
        self.assertEqual(self.org.decide("Support assistant", "gmail.send", "")[0], "deny")


class SchemaTests(unittest.TestCase):
    def test_proposed_constraints(self):
        import json
        from jsonschema.exceptions import ValidationError
        from run import load, validate_definition, ROOT, HERE

        schema = json.loads((ROOT / "registry/schemas/resource-definition.schema.json").read_text())
        fixed = load(HERE / "shared.yaml")
        fixed.update(attributes={}, template="idemify:action/mail/send")
        restricted = load(HERE / "shared.yaml")
        restricted["attributes"]["verb"]["enum"] = ["send"]
        for leaf, reason in [(fixed, "minProperties"), (restricted, "additionalProperties")]:
            with self.assertRaises(ValidationError) as error:
                validate_definition(leaf, schema)
            self.assertEqual(error.exception.validator, reason)
