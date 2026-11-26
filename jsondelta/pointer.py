"""RFC 6901 JSON Pointer implementation.

A JSON Pointer is a string of ``/``-separated reference tokens used to address
a single value inside a JSON document.  This module provides parsing,
escaping and the three primitive mutations (get / set / delete) used by the
operation engine.

Reference tokens are escaped with ``~1`` for ``/`` and ``~0`` for ``~``;
unescaping must replace ``~1`` first and ``~0`` second to be reversible.
"""

from __future__ import annotations

from typing import Any, List

from .model import PointerError
from .util import _MISSING


def _is_array_index(token: str) -> bool:
    """RFC 6901 array index: ``0`` or a non-zero-leading run of digits."""
    if token == "0":
        return True
    if not token or not token.isdigit():
        return False
    return not token.startswith("0")


def escape_token(token: str) -> str:
    """Escape a single reference token per RFC 6901."""
    return token.replace("~", "~0").replace("/", "~1")


def unescape_token(token: str) -> str:
    """Unescape a single reference token (order matters: ``~1`` then ``~0``)."""
    return token.replace("~1", "/").replace("~0", "~")


def parse(pointer: str) -> List[str]:
    """Parse *pointer* into a list of unescaped reference tokens.

    The empty string addresses the whole document and parses to ``[]``.
    Any pointer not starting with ``/`` is invalid.
    """
    if pointer == "":
        return []
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise PointerError("JSON Pointer must be empty or start with '/': %r" % pointer)
    return [unescape_token(part) for part in pointer[1:].split("/")]


def format_pointer(tokens: List[str]) -> str:
    """Build a JSON Pointer from a list of raw (unescaped) tokens."""
    return "".join("/" + escape_token(str(t)) for t in tokens)


def get(document: Any, pointer: str) -> Any:
    """Return the value addressed by *pointer*."""
    node = document
    for token in parse(pointer):
        node = _descend_get(node, token, pointer)
    return node


def _descend_get(node: Any, token: str, pointer: str) -> Any:
    if isinstance(node, dict):
        if token not in node:
            raise PointerError("member %r not found in %s" % (token, pointer))
        return node[token]
    if isinstance(node, list):
        if token == "-":
            raise PointerError("'-' may only be used when appending, in %s" % pointer)
        if not _is_array_index(token):
            raise PointerError("invalid array index %r in %s" % (token, pointer))
        idx = int(token)
        if idx >= len(node):
            raise PointerError("array index %d out of range in %s" % (idx, pointer))
        return node[idx]
    raise PointerError("cannot descend into %s value in %s" % (type(node).__name__, pointer))


def _parent(document: Any, tokens: List[str]) -> Any:
    """Return the container addressed by all tokens except the last."""
    if not tokens:
        raise PointerError("root document has no parent")
    node = document
    for token in tokens[:-1]:
        node = _descend_get(node, token, format_pointer(tokens[:-1]))
    return node


def has(document: Any, pointer: str) -> bool:
    """True when *pointer* resolves to an existing value."""
    try:
        get(document, pointer)
        return True
    except PointerError:
        return False


def set_value(document: Any, pointer: str, value: Any) -> None:
    """Replace an existing value in-place.  The target must already exist."""
    tokens = parse(pointer)
    if not tokens:
        raise PointerError("cannot replace the root document in-place")
    parent = _parent(document, tokens)
    last = tokens[-1]
    if isinstance(parent, dict):
        if last not in parent:
            raise PointerError("member %r not found in %s" % (last, pointer))
        parent[last] = value
        return
    if isinstance(parent, list):
        if not _is_array_index(last):
            raise PointerError("invalid array index %r in %s" % (last, pointer))
        idx = int(last)
        if idx >= len(parent):
            raise PointerError("array index %d out of range in %s" % (idx, pointer))
        parent[idx] = value
        return
    raise PointerError("cannot set within %s value in %s" % (type(parent).__name__, pointer))


def add_value(document: Any, pointer: str, value: Any) -> None:
    """Add a value in-place.

    For objects the member is created or replaced.  For arrays ``-`` appends
    and a numeric token inserts, shifting later elements right.
    """
    tokens = parse(pointer)
    if not tokens:
        raise PointerError("cannot add to the root without a replacement document")
    parent = _parent(document, tokens)
    last = tokens[-1]
    if isinstance(parent, dict):
        parent[last] = value
        return
    if isinstance(parent, list):
        if last == "-":
            parent.append(value)
            return
        if not _is_array_index(last):
            raise PointerError("invalid array index %r in %s" % (last, pointer))
        idx = int(last)
        if idx > len(parent):
            raise PointerError("array index %d out of range in %s" % (idx, pointer))
        parent.insert(idx, value)
        return
    raise PointerError("cannot add within %s value in %s" % (type(parent).__name__, pointer))


def remove_value(document: Any, pointer: str) -> Any:
    """Remove and return the value addressed by *pointer*."""
    tokens = parse(pointer)
    if not tokens:
        raise PointerError("cannot remove the root document in-place")
    parent = _parent(document, tokens)
    last = tokens[-1]
    if isinstance(parent, dict):
        if last not in parent:
            raise PointerError("member %r not found in %s" % (last, pointer))
        return parent.pop(last)
    if isinstance(parent, list):
        if not _is_array_index(last):
            raise PointerError("invalid array index %r in %s" % (last, pointer))
        idx = int(last)
        if idx >= len(parent):
            raise PointerError("array index %d out of range in %s" % (idx, pointer))
        return parent.pop(idx)
    raise PointerError("cannot remove from %s value in %s" % (type(parent).__name__, pointer))


def is_prefix(pointer_a: str, pointer_b: str) -> bool:
    """True when *a* is a proper prefix of *b* (token-wise, not textual)."""
    ta, tb = parse(pointer_a), parse(pointer_b)
    return len(ta) < len(tb) and tb[: len(ta)] == ta
