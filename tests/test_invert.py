import unittest

from jsondelta import diff, ops
from jsondelta.util import json_equal


class InvertTests(unittest.TestCase):
    def assert_invertible(self, source, patch):
        target = ops.apply_patch(source, patch)
        inverse = ops.invert(source, patch)
        restored = ops.apply_patch(target, inverse)
        self.assertTrue(json_equal(restored, source),
                        "inverse %r turned %r into %r, expected %r"
                        % (inverse, target, restored, source))

    def test_handwritten_ops(self):
        self.assert_invertible({"a": 1}, [
            {"op": "add", "path": "/b", "value": 2},
            {"op": "replace", "path": "/a", "value": 9},
        ])
        self.assert_invertible({"a": [1, 2, 3]}, [
            {"op": "remove", "path": "/a/1"},
            {"op": "add", "path": "/a/-", "value": 4},
        ])
        self.assert_invertible({"a": {"x": 1}, "b": 2}, [
            {"op": "move", "from": "/a/x", "path": "/b"},
            {"op": "copy", "from": "/b", "path": "/c"},
        ])
        self.assert_invertible({"a": 1}, [{"op": "test", "path": "/a", "value": 1}])

    def test_generated_patches(self):
        pairs = [
            ({"a": 1, "b": 2}, {"b": 2, "c": 3}),
            ([1, 2, 3], [1, 3, 4]),
            ({"user": {"name": "a", "tags": ["x"]}},
             {"user": {"name": "b", "tags": ["x", "y"], "active": True}}),
            ({"a": [1]}, {"a": {"nested": True}}),
            ({}, {"deep": {"x": [1, 2]}}),
        ]
        for source, target in pairs:
            self.assert_invertible(source, diff.generate(source, target))

    def test_root_operations(self):
        self.assert_invertible({"a": 1}, [
            {"op": "add", "path": "", "value": [1, 2]},
            {"op": "add", "path": "/0", "value": 0},
        ])


if __name__ == "__main__":
    unittest.main()
