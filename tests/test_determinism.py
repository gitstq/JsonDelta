"""Cross-cutting invariants: zero deps, determinism, byte reproducibility."""

import ast
import os
import unittest

import jsondelta
from jsondelta import diff, ops
from jsondelta.util import canonical_json, sha256_hex

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class HygieneTests(unittest.TestCase):
    def test_no_third_party_imports(self):
        stdlib = {"__future__", "argparse", "json", "sys", "typing", "hashlib",
                  "math", "copy", "dataclasses", "os", "subprocess", "tempfile",
                  "unittest"}
        for name in os.listdir(os.path.join(ROOT, "jsondelta")):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(ROOT, "jsondelta", name), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    roots = {node.module.split(".")[0]}
                else:
                    continue
                for root in roots:
                    self.assertIn(root, stdlib | {"jsondelta"},
                                  "%s imports non-stdlib %s" % (name, root))

    def test_no_network_calls(self):
        banned = ("requests", "urllib", "socket", "http.client", "urlopen")
        for name in os.listdir(os.path.join(ROOT, "jsondelta")):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(ROOT, "jsondelta", name), encoding="utf-8") as fh:
                text = fh.read()
            for token in banned:
                self.assertNotIn(token, text, "%s references %s" % (name, token))

    def test_version(self):
        self.assertEqual(jsondelta.__version__, "1.0.0")

    def test_canonical_hash_stable(self):
        value = {"b": 2, "a": [3, {"z": 1, "y": 2}]}
        h1 = sha256_hex(canonical_json(value).encode("utf-8"))
        h2 = sha256_hex(canonical_json(value).encode("utf-8"))
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1), 64)

    def test_patch_bytes_reproducible(self):
        a = {"z": 1, "a": 2, "m": {"y": 1, "b": [1, 2]}}
        b = {"a": 2, "m": {"b": [1, 3]}, "new": "x"}
        blob1 = canonical_json(diff.generate(a, b)).encode("utf-8")
        blob2 = canonical_json(diff.generate(a, b)).encode("utf-8")
        self.assertEqual(sha256_hex(blob1), sha256_hex(blob2))

    def test_apply_is_pure(self):
        doc = {"a": [1, 2]}
        snapshot = canonical_json(doc)
        ops.apply_patch(doc, [{"op": "add", "path": "/a/-", "value": 3}])
        self.assertEqual(canonical_json(doc), snapshot)


if __name__ == "__main__":
    unittest.main()
