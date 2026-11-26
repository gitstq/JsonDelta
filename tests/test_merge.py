import unittest

from jsondelta import merge, ops
from jsondelta.model import MergePatchError
from jsondelta.util import json_equal


class MergePatchTests(unittest.TestCase):
    def test_apply_rfc_example(self):
        target = {"a": "b", "c": {"d": "e", "f": [1, 2]}}
        patch = {"a": "c", "c": {"f": None, "g": True}}
        self.assertEqual(merge.apply_merge(target, patch),
                         {"a": "c", "c": {"d": "e", "g": True}})
        self.assertEqual(target, {"a": "b", "c": {"d": "e", "f": [1, 2]}})

    def test_scalar_patch_replaces(self):
        self.assertEqual(merge.apply_merge({"a": 1}, 5), 5)
        self.assertEqual(merge.apply_merge({"a": 1}, [1, 2]), [1, 2])
        self.assertEqual(merge.apply_merge([1, 2], {"x": 1}), {"x": 1})

    def test_remove(self):
        self.assertEqual(merge.apply_merge({"a": 1, "b": 2}, {"a": None}), {"b": 2})

    def test_generate_roundtrip(self):
        pairs = [
            ({"a": "b", "c": {"d": "e"}}, {"a": "c", "c": {"d": "e", "g": True}}),
            ({"a": 1}, {"a": 9}),
            ({"x": [1, 2]}, {"x": [3]}),
            ({}, {"new": {"k": "v"}}),
            ({"a": 1, "b": 2}, {}),
        ]
        for source, target in pairs:
            patch = merge.generate_merge(source, target)
            self.assertTrue(json_equal(merge.apply_merge(source, patch), target),
                            "%r + %r != %r" % (source, patch, target))

    def test_null_target_rejected(self):
        # RFC 7386 cannot represent "set/create a member to null".
        for source, target in [({}, {"a": None}), ({"a": 1}, {"a": None})]:
            with self.assertRaises(MergePatchError):
                merge.generate_merge(source, target)

    def test_deletion_via_null_is_valid(self):
        # Deleting a member IS representable: source has it, target does not.
        patch = merge.generate_merge({"a": 1, "b": 2}, {"b": 2})
        self.assertEqual(patch, {"a": None})

    def test_merge_to_patch(self):
        patch = {"a": "c", "c": {"f": None, "g": True}}
        json_patch = merge.merge_to_patch(patch)
        self.assertEqual(ops.apply_patch({"a": "b", "c": {"f": [1], "d": "e"}}, json_patch),
                         {"a": "c", "c": {"d": "e", "g": True}})

    def test_merge_to_patch_adds_new(self):
        self.assertEqual(merge.merge_to_patch({"new": 1}),
                         [{"op": "add", "path": "/new", "value": 1}])


if __name__ == "__main__":
    unittest.main()
