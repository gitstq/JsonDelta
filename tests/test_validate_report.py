import unittest

from jsondelta import report, validate
from jsondelta.model import PatchError


class ValidateTests(unittest.TestCase):
    def test_valid_patches(self):
        patches = [
            [],
            [{"op": "add", "path": "/a", "value": 1}],
            [{"op": "remove", "path": "/a/0"}],
            [{"op": "move", "from": "/a", "path": "/b"}],
            [{"op": "test", "path": "", "value": {}}],
        ]
        for patch in patches:
            self.assertEqual(validate.validate_patch(patch), patch)

    def test_patch_must_be_list(self):
        with self.assertRaises(PatchError):
            validate.validate_patch({"op": "add"})

    def test_invalid_op(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "noop", "path": ""}])

    def test_missing_path(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "add", "value": 1}])

    def test_missing_value(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "add", "path": "/a"}])

    def test_missing_from(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "copy", "path": "/a"}])

    def test_bad_pointer(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "add", "path": "no-slash", "value": 1}])

    def test_reserved_dash(self):
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "add", "path": "/-/x", "value": 1}])
        with self.assertRaises(PatchError):
            validate.validate_patch([{"op": "remove", "path": "/a/-"}])


class ReportTests(unittest.TestCase):
    def test_dry_run_statuses(self):
        doc = {"a": 1}
        patch = [
            {"op": "replace", "path": "/a", "value": 2},
            {"op": "remove", "path": "/missing"},
        ]
        steps = report.dry_run(doc, patch)
        self.assertEqual([s.status for s in steps], ["applied", "failed"])
        self.assertEqual(doc, {"a": 1})  # no mutation

    def test_markdown_deterministic(self):
        doc, patch = {"a": 1}, [{"op": "add", "path": "/b", "value": 2}]
        md1 = report.render_markdown(doc, patch, report.dry_run(doc, patch))
        md2 = report.render_markdown(doc, patch, report.dry_run(doc, patch))
        self.assertEqual(md1, md2)
        self.assertIn("| # | Op | Path | Status | Detail |", md1)
        self.assertIn("Applied: 1", md1)

    def test_json_deterministic(self):
        doc, patch = {"b": 2, "a": 1}, [{"op": "remove", "path": "/a"}]
        j1 = report.render_json(doc, patch, report.dry_run(doc, patch))
        j2 = report.render_json(doc, patch, report.dry_run(doc, patch))
        self.assertEqual(j1, j2)
        self.assertIn('"total":1', j1)


if __name__ == "__main__":
    unittest.main()
