import json
import pathlib
import unittest
from idemify import identify, Registry, RisError
ROOT = pathlib.Path(__file__).resolve().parents[2]
class Prototype(unittest.TestCase):
    def test_vectors(self):
        paths=sorted((ROOT / "registry-vectors").glob("*.json"))
        self.assertTrue(paths)
        for path in paths:
            self.check_suite(path)
    def test_snapshot_validation(self):
        for c in json.loads((ROOT / "conformance/snapshot-validation.json").read_text()):
            with self.subTest(name=c["name"]):
                if c["error"]:
                    with self.assertRaises(ValueError):
                        Registry.from_json(json.dumps(c["snapshot"]))
                else:
                    r=Registry.from_json(json.dumps(c["snapshot"]))
                    self.assertEqual(r.selectors(),[("test",None,"item")])
                    d=r.definition("test",None,"item")
                    self.assertEqual(d.description,c["snapshot"]["definitions"][0]["description"])
                    with self.assertRaises(TypeError):
                        d.attributes["id"]["description"]="changed"
                    self.assertEqual(d.identify({"id":"a/b"}),"idemify:test/items/a%2Fb")
                    self.assertEqual(r.identify("test",None,"item",{"id":"a/b"}),"idemify:test/items/a%2Fb")
    def test_raw_json(self):
        for c in json.loads((ROOT / "conformance/snapshot-json.json").read_text()):
            with self.subTest(name=c["name"]):
                if c["error"]:
                    with self.assertRaises(ValueError):
                        Registry.from_json(c["json"])
                else:
                    Registry.from_json(c["json"])
    def test_error_codes(self):
        r=Registry.load(ROOT / "registry.json")
        for code,fn in [("invalid_snapshot",lambda:Registry.from_json("{}")),("unknown_definition",lambda:r.definition("unknown",None,"item")),("invalid_attributes",lambda:r.identify("file","google.com","item",{}))]:
            with self.assertRaises(RisError) as e:
                fn()
            self.assertEqual(e.exception.code,code)
    def test_registry(self):
        r = Registry.load(ROOT / "registry.json")
        self.assertEqual(r.identify("file","google.com","item",{"file_id":"abc"}),"idemify:file/google.com/items/abc")
        with self.assertRaises(ValueError):
            r.identify("unknown",None,"item",{})
    def check_suite(self, path):
        suite = json.loads(path.read_text())
        r = Registry.load(ROOT / "registry.json")
        s = suite["selector"]
        d = r.definition(s["taxonomy"],s.get("provider"),s["node"])
        for case in suite["cases"]:
            with self.subTest(case=case):
                if case.get("error"):
                    with self.assertRaises(ValueError):
                        r.identify(s["taxonomy"],s.get("provider"),s["node"],case["attributes"])
                    with self.assertRaises(RisError) as e:
                        d.identify(case["attributes"])
                    self.assertEqual(e.exception.code,"invalid_attributes")
                else:
                    self.assertEqual(r.identify(s["taxonomy"],s.get("provider"),s["node"],case["attributes"]), case["expected"])
                    self.assertEqual(d.identify(case["attributes"]),case["expected"])
if __name__ == "__main__":
    unittest.main()
