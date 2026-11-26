import unittest

from jsondelta import pointer
from jsondelta.model import PointerError


class EscapeTests(unittest.TestCase):
    def test_escape_roundtrip(self):
        for token in ["a/b", "m~n", "~1", "a~1b", "snowman ☃", ""]:
            self.assertEqual(pointer.unescape_token(pointer.escape_token(token)), token)

    def test_escape_order(self):
        self.assertEqual(pointer.escape_token("a/b"), "a~1b")
        self.assertEqual(pointer.escape_token("m~n"), "m~0n")
        self.assertEqual(pointer.escape_token("~1"), "~01")

    def test_parse_root(self):
        self.assertEqual(pointer.parse(""), [])

    def test_parse_tokens(self):
        self.assertEqual(pointer.parse("/a/0/b"), ["a", "0", "b"])
        self.assertEqual(pointer.parse("/a~1b/m~0n"), ["a/b", "m~n"])

    def test_format_roundtrip(self):
        tokens = ["a/b", "0", "m~n"]
        self.assertEqual(pointer.parse(pointer.format_pointer(tokens)), tokens)

    def test_invalid_pointer(self):
        with self.assertRaises(PointerError):
            pointer.parse("a/b")


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.doc = {"foo": ["bar", "baz"], "": 0, "a/b": 1, "c%d": 2,
                    "e^f": 3, "g|h": 4, "i\\j": 5, "k\"l": 6, " ": 7,
                    "m~n": 8}

    def test_rfc_examples(self):
        cases = {
            "": self.doc,
            "/foo": ["bar", "baz"],
            "/foo/0": "bar",
            "/": 0,
            "/a~1b": 1,
            "/c%d": 2,
            "/e^f": 3,
            "/g|h": 4,
            "/i\\j": 5,
            '/k"l': 6,
            "/ ": 7,
            "/m~0n": 8,
        }
        for ptr, expected in cases.items():
            self.assertEqual(pointer.get(self.doc, ptr), expected, ptr)

    def test_has(self):
        self.assertTrue(pointer.has(self.doc, "/foo/1"))
        self.assertFalse(pointer.has(self.doc, "/foo/9"))
        self.assertFalse(pointer.has(self.doc, "/missing"))

    def test_invalid_index(self):
        bad_doc = {"a": [1, 2, 3]}
        for ptr in ["/a/00", "/a/-", "/a/x", "/a/3"]:
            with self.assertRaises(PointerError):
                pointer.get(bad_doc, ptr)

    def test_descend_into_scalar(self):
        with self.assertRaises(PointerError):
            pointer.get({"a": 5}, "/a/b")


class MutationTests(unittest.TestCase):
    def test_add_object_member(self):
        doc = {"a": 1}
        pointer.add_value(doc, "/b", 2)
        self.assertEqual(doc, {"a": 1, "b": 2})

    def test_add_replace_existing(self):
        doc = {"a": 1}
        pointer.add_value(doc, "/a", 9)
        self.assertEqual(doc["a"], 9)

    def test_add_array_append_and_insert(self):
        doc = {"a": [1, 2]}
        pointer.add_value(doc, "/a/-", 3)
        pointer.add_value(doc, "/a/0", 0)
        self.assertEqual(doc["a"], [0, 1, 2, 3])

    def test_add_out_of_range(self):
        with self.assertRaises(PointerError):
            pointer.add_value({"a": [1]}, "/a/5", 2)

    def test_set_value(self):
        doc = {"a": [1, 2]}
        pointer.set_value(doc, "/a/1", 9)
        self.assertEqual(doc["a"], [1, 9])
        with self.assertRaises(PointerError):
            pointer.set_value(doc, "/a/2", 3)
        with self.assertRaises(PointerError):
            pointer.set_value(doc, "/new", 1)

    def test_remove(self):
        doc = {"a": [1, 2, 3]}
        self.assertEqual(pointer.remove_value(doc, "/a/1"), 2)
        self.assertEqual(doc["a"], [1, 3])
        with self.assertRaises(PointerError):
            pointer.remove_value(doc, "/a/9")

    def test_cannot_mutate_root(self):
        with self.assertRaises(PointerError):
            pointer.set_value({"a": 1}, "", 2)
        with self.assertRaises(PointerError):
            pointer.add_value({"a": 1}, "", 2)
        with self.assertRaises(PointerError):
            pointer.remove_value({"a": 1}, "")

    def test_is_prefix(self):
        self.assertTrue(pointer.is_prefix("/a", "/a/b/c"))
        self.assertFalse(pointer.is_prefix("/a", "/ab"))
        self.assertFalse(pointer.is_prefix("/a/b", "/a"))
        self.assertFalse(pointer.is_prefix("/a", "/a"))


if __name__ == "__main__":
    unittest.main()
