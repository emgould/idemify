import json
import unittest
from jsonschema import Draft202012Validator, ValidationError
from generate_uri import ROOT, outputs
from registry_cli import validate_definition, validate_snapshot


class SnapshotConformance(unittest.TestCase):
    def test_generated_sources(self):
        for path, source in outputs():
            with self.subTest(path=path):
                self.assertEqual(path.read_text(), source, "Run python tools/registry/generate_uri.py")

    def test_reference_vectors(self):
        schemas = ROOT / "registry/schemas"
        leaf = json.loads((schemas / "resource-definition.schema.json").read_text())
        snapshot = json.loads((schemas / "registry-snapshot.schema.json").read_text())
        validator = Draft202012Validator(snapshot)
        for case in json.loads((ROOT / "conformance/snapshot-validation.json").read_text()):
            if not case["name"].startswith(("uri-", "reference-")):
                continue
            with self.subTest(case=case["name"]):
                data = case["snapshot"]
                self.assertEqual(validator.is_valid(data), not case["error"])
                definition = data["definitions"][0]
                if case["error"]:
                    with self.assertRaises(ValidationError):
                        validate_definition(definition, leaf)
                else:
                    validate_definition(definition, leaf)

    def test_registry_matches_sdk_cases(self):
        for case in json.loads((ROOT / "conformance/snapshot-validation.json").read_text()):
            with self.subTest(case=case["name"]):
                if case["error"]:
                    with self.assertRaises((ValueError, ValidationError)):
                        validate_snapshot(ROOT / "registry", case["snapshot"])
                else:
                    validate_snapshot(ROOT / "registry", case["snapshot"])
