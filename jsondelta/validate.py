"""Structural validation of JSON Patch documents.

This is deliberately stricter than the RFC minimum: it validates operation
names, required/forbidden members, pointer syntax and reserved keywords so
that malformed patches are rejected before any mutation is attempted.
"""

from __future__ import annotations

from typing import Any, Dict, List

from . import pointer
from .model import (
    ADD,
    COPY,
    MOVE,
    REMOVE,
    REPLACE,
    TEST,
    VALID_OPS,
    PatchError,
)

_VALUE_OPS = frozenset({ADD, REPLACE, TEST})
_FROM_OPS = frozenset({MOVE, COPY})


def validate_patch(patch: Any) -> List[Dict[str, Any]]:
    """Validate and return *patch*, raising PatchError on the first problem."""
    if not isinstance(patch, list):
        raise PatchError("patch document must be a JSON array")

    for index, operation in enumerate(patch):
        _validate_operation(operation, index)
    return patch


def _validate_operation(operation: Any, index: int) -> None:
    where = "operation[%d]" % index
    if not isinstance(operation, dict):
        raise PatchError("%s must be a JSON object" % where)

    op = operation.get("op")
    if op not in VALID_OPS:
        raise PatchError("%s has invalid or missing 'op': %r" % (where, op))

    if "path" not in operation:
        raise PatchError("%s is missing 'path'" % where)
    path = operation["path"]
    if not isinstance(path, str):
        raise PatchError("%s 'path' must be a string" % where)
    try:
        pointer.parse(path)
    except Exception as exc:
        raise PatchError("%s has invalid pointer: %s" % (where, exc))

    if op in _VALUE_OPS and "value" not in operation:
        raise PatchError("%s (%s) is missing 'value'" % (where, op))
    if op in _FROM_OPS:
        if "from" not in operation:
            raise PatchError("%s (%s) is missing 'from'" % (where, op))
        if not isinstance(operation["from"], str):
            raise PatchError("%s 'from' must be a string" % where)
        try:
            pointer.parse(operation["from"])
        except Exception as exc:
            raise PatchError("%s has invalid 'from' pointer: %s" % (where, exc))

    # Reject the reserved '-' token except as a final append target.
    tokens = pointer.parse(path)
    if "-" in tokens[:-1]:
        raise PatchError("%s uses reserved '-' token before the path end" % where)
    if op == REMOVE and tokens and tokens[-1] == "-":
        raise PatchError("%s cannot remove the append sentinel '-'" % where)
