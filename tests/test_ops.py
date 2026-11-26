import unittest

from jsondelta import ops
from jsondelta.model import OperationError, TestFailedError


class OperationTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(ops.apply_one({"a": 1}, {"op": "add", "path": "/b", "value": 2}),
                         {"a": 1, "b": 2})

    def test_add_root_replaces(self):
        self.assertEqual(ops.apply_one({"a": 1}, {"op": "add", "path": "", "value": [1]}), [1])

    def test_add_array(self):
        doc = {"a": [1, 2]}
        out = ops.apply_one(doc, {"op": "add", "path": "/a/1", "value": 9})
        self.assertEqual(out["a"], [1, 9, 2])
        self.assertEqual(doc["a"], [1, 2])  # original untouched

    def test_remove(self):
        self.assertEqual(ops.apply_one({"a": 1, "b": 2}, {"op": "remove", "path": "/a"}), {"b": 2})

    def test_replace(self):
        self.assertEqual(ops.apply_one({"a": [1]}, {"op": "replace", "path": "/a/0", "value": 7}),
                         {"a": [7]})

    def test_replace_missing_fails(self):
        with self.assertRaises(OperationError):
            ops.apply_one({}, {"op": "replace", "path": "/x", "value": 1})

    def test_move(self):
        doc = {"a": {"b": 1}, "c": 2}
        out = ops.apply_one(doc, {"op": "move", "from": "/a/b", "path": "/c"})
        self.assertEqual(out, {"a": {}, "c": 1})

    def test_move_into_child_fails(self):
        with self.assertRaises(OperationError):
            ops.apply_one({"a": {"b": {}}}, {"op": "move", "from": "/a", "path": "/a/b/c"})

    def test_copy(self):
        doc = {"a": {"b": 1}}
        out = ops.apply_one(doc, {"op": "copy", "from": "/a/b", "path": "/c"})
        self.assertEqual(out, {"a": {"b": 1}, "c": 1})
        self.assertNotIn("c", doc)

    def test_test_pass_and_fail(self):
        doc = {"a": [1, 2]}
        ops.apply_one(doc, {"op": "test", "path": "/a/0", "value": 1})
        with self.assertRaises(TestFailedError):
            ops.apply_one(doc, {"op": "test", "path": "/a/0", "value": 9})

    def test_test_ignores_key_order(self):
        doc = {"a": {"x": 1, "y": 2}}
        ops.apply_one(doc, {"op": "test", "path": "/a", "value": {"y": 2, "x": 1}})

    def test_unknown_op(self):
        with self.assertRaises(OperationError):
            ops.apply_one({}, {"op": "noop", "path": ""})

    def test_missing_members(self):
        with self.assertRaises(OperationError):
            ops.apply_one({}, {"op": "add", "path": "/a"})
        with self.assertRaises(OperationError):
            ops.apply_one({}, {"op": "move", "path": "/a"})
        with self.assertRaises(OperationError):
            ops.apply_one({}, {"path": ""})


class ApplyPatchTests(unittest.TestCase):
    def test_sequence(self):
        patch = [
            {"op": "add", "path": "/b", "value": 2},
            {"op": "replace", "path": "/a", "value": 9},
            {"op": "remove", "path": "/b"},
        ]
        self.assertEqual(ops.apply_patch({"a": 1}, patch), {"a": 9})

    def test_stop_on_error(self):
        patch = [
            {"op": "remove", "path": "/missing"},
            {"op": "add", "path": "/x", "value": 1},
        ]
        with self.assertRaises(Exception):
            ops.apply_patch({}, patch)
        # lenient: failing op skipped, later op applied
        self.assertEqual(ops.apply_patch({}, patch, stop_on_error=False), {"x": 1})


if __name__ == "__main__":
    unittest.main()
