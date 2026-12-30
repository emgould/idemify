"""Run with python -m unittest discover -s tools/cps (PyYAML and jsonschema)."""
from pathlib import Path
import re
import unittest
import yaml
from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[2]
DOC = yaml.safe_load((ROOT / "specifications/cps.openapi.yaml").read_text())
SCHEMAS = DOC["components"]["schemas"]


def expand(value):
    if isinstance(value, list):
        return [expand(v) for v in value]
    if isinstance(value, dict):
        if "$ref" in value:
            target = DOC
            for part in value["$ref"].split("/")[1:]:
                target = target[part]
            return expand(target)
        return {k: expand(v) for k, v in value.items()}
    return value


class Contract(unittest.TestCase):
    def test_routes(self):
        expand(DOC)
        operations = set()
        for route, item in DOC["paths"].items():
            op = item["post"]
            name = op["operationId"]
            operations.add(name)
            params = op["parameters"]
            self.assertEqual(set(re.findall(r"{(\w+)}", route)),
                             {p["name"] for p in params if p["in"] == "path"})
            self.assertTrue(all(p["required"] for p in params))
            self.assertEqual(any(p["name"] == "Idempotency-Key" for p in params),
                             name not in ("inspect", "watch"))
            auth = {"NamespaceToken": []}
            if name in ("renew", "update", "release"):
                auth["OwnershipToken"] = []
            self.assertEqual(op["security"], [auth])
        self.assertEqual(operations, set("acquire acquire_many declare inspect watch update renew release".split()))

    def test_schemas(self):
        for schema in SCHEMAS.values():
            Draft202012Validator.check_schema(expand(schema))
        batch = Draft202012Validator(expand(SCHEMAS["AcquireMany"]))
        body = dict(keys=["x", "y"], ttl_seconds=None, payload=None)
        batch.validate(body)
        for patch in [dict(keys=[]), dict(keys=["x", "x"]), dict(keys=[""]),
                      dict(keys=list(map(str, range(65)))), dict(ttl_seconds=0),
                      dict(ttl_seconds=86401), dict(payload="x"*4097)]:
            with self.assertRaises(ValidationError):
                batch.validate({**body, **patch})

    def test_snapshot_never_carries_credentials(self):
        record = dict(key="x", kind="activity", record_id="00000000-0000-4000-8000-000000000001",
                      created_at="2026-01-01T00:00:00Z", expires_at=None, payload=None)
        snapshot = dict(key="x", revision=1, records=[record])
        validator = Draft202012Validator(expand(SCHEMAS["Snapshot"]))
        validator.validate(snapshot)
        record["ownership_token"] = "a"*64
        with self.assertRaises(ValidationError):
            validator.validate(snapshot)

    def test_batch_recovery_is_distinct_from_success(self):
        op = DOC["paths"]["/v0/namespaces/{namespace}/lock-batches"]["post"]
        def response(status):
            schema = op["responses"][status]["content"]["application/json"]["schema"]
            return Draft202012Validator(expand(schema))
        receipt = {"code": "replay_expired", "survivors": []}
        response("410").validate(receipt)
        self.assertFalse(response("201").is_valid(receipt))
        self.assertFalse(response("410").is_valid({"code": "replay_expired"}))
