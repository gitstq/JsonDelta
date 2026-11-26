import json
import os
import tempfile
import unittest

from tests.helpers import run_cli


class CliTests(unittest.TestCase):
    def _files(self, *payloads):
        paths = []
        for payload in payloads:
            fd, path = tempfile.mkstemp(suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False)
            paths.append(path)
            self.addCleanup(os.unlink, path)
        return paths

    def test_diff_apply_via_files(self):
        src, tgt = self._files({"a": 1, "b": 2}, {"b": 2, "c": 3})
        rc, out, err = run_cli("diff", src, tgt)
        self.assertEqual(rc, 0, err)
        patch = json.loads(out)
        self.assertEqual(patch, [{"op": "remove", "path": "/a"},
                                 {"op": "add", "path": "/c", "value": 3}])

    def test_diff_apply_roundtrip_via_stdin(self):
        a, b = self._files({"x": [1, 2, 3]}, {"x": [1, 3, 4]})
        _, patch_out, _ = run_cli("diff", a, b)
        patch_file = tempfile.mktemp(suffix=".json")
        with open(patch_file, "w") as fh:
            fh.write(patch_out)
        self.addCleanup(os.unlink, patch_file)
        rc, out, err = run_cli("apply", a, patch_file)
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out), {"x": [1, 3, 4]})

    def test_validate_ok(self):
        (patch_path,) = self._files([{"op": "add", "path": "/a", "value": 1}])
        rc, out, err = run_cli("validate", patch_path)
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip(), "ok")

    def test_validate_fail(self):
        (patch_path,) = self._files([{"op": "bogus", "path": ""}])
        rc, out, err = run_cli("validate", patch_path)
        self.assertEqual(rc, 1)
        self.assertIn("error:", err)

    def test_pointer(self):
        (doc,) = self._files({"a": {"b": [10, 20]}})
        rc, out, err = run_cli("pointer", doc, "/a/b/1")
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out), 20)

    def test_report_markdown(self):
        d, p = self._files({"a": 1}, [{"op": "add", "path": "/b", "value": 2}])
        rc, out, err = run_cli("report", d, p)
        self.assertEqual(rc, 0, err)
        self.assertIn("# JsonDelta Dry-Run Report", out)

    def test_merge_command(self):
        d, p = self._files({"a": "b"}, {"a": None, "c": 1})
        rc, out, err = run_cli("merge", d, p)
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out), {"c": 1})

    def test_stdin_support(self):
        (patch,) = self._files([{"op": "add", "path": "/b", "value": 2}])
        rc, out, err = run_cli("apply", "-", patch, stdin='{"a":1}')
        self.assertEqual(rc, 0, err)
        self.assertEqual(json.loads(out), {"a": 1, "b": 2})


if __name__ == "__main__":
    unittest.main()
