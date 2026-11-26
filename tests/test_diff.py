import unittest

from jsondelta import diff, ops
from jsondelta.util import json_equal


class DiffTests(unittest.TestCase):
    def assert_roundtrip(self, source, target):
        patch = diff.generate(source, target)
        result = ops.apply_patch(source, patch)
        self.assertTrue(json_equal(result, target),
                        "patch %r turned %r into %r, expected %r"
                        % (patch, source, result, target))

    def test_identical(self):
        self.assertEqual(diff.generate({"a": 1}, {"a": 1}), [])

    def test_object_add_remove_replace(self):
        self.assert_roundtrip({"a": 1, "b": 2}, {"b": 2, "c": 3})
        self.assert_roundtrip({"a": 1}, {"a": 9})

    def test_nested_object(self):
        self.assert_roundtrip(
            {"user": {"name": "ann", "age": 30, "tags": ["a"]}},
            {"user": {"name": "ann", "age": 31, "active": True, "tags": ["a", "b"]}},
        )

    def test_array_insert_delete(self):
        self.assert_roundtrip([1, 2, 3], [1, 3, 4])
        self.assert_roundtrip([1, 2, 3], [0, 1, 2, 3])
        self.assert_roundtrip([1, 2, 3], [3, 2, 1])

    def test_array_duplicates(self):
        self.assert_roundtrip(["a", "b", "a"], ["a", "a", "b"])

    def test_type_changes(self):
        self.assert_roundtrip({"a": 1}, {"a": {"x": 1}})
        self.assert_roundtrip({"a": [1, 2]}, {"a": "text"})
        self.assert_roundtrip({"a": None}, {"a": False})

    def test_empty_containers(self):
        self.assert_roundtrip({}, {"a": {}})
        self.assert_roundtrip([], [1, 2])
        self.assert_roundtrip({"a": [1]}, {"a": []})

    def test_special_characters(self):
        self.assert_roundtrip({"a/b": 1, "m~n": 2}, {"a/b": 3})

    def test_determinism(self):
        a = {"z": 1, "a": 2, "m": {"y": 1, "b": 2}}
        b = {"a": 2, "m": {"b": 3}, "z": 1}
        p1 = diff.generate(a, b)
        p2 = diff.generate(a, b)
        self.assertEqual(p1, p2)

    def test_complex_mixed(self):
        source = {
            "id": 1,
            "name": "old",
            "tags": ["x", "y", "z"],
            "meta": {"active": True, "count": 2},
            "items": [{"k": 1}, {"k": 2}],
        }
        target = {
            "id": 1,
            "name": "new",
            "tags": ["y", "z", "w"],
            "meta": {"active": False, "count": 2, "extra": None},
            "items": [{"k": 2}, {"k": 1}, {"k": 3}],
        }
        self.assert_roundtrip(source, target)


if __name__ == "__main__":
    unittest.main()
