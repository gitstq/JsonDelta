"""Deterministic helpers shared across JsonDelta.

Every helper in this module is pure and depends only on the Python standard
library.  The guiding rule is byte-reproducibility: the same logical input
must always serialize to the same bytes, independent of locale, host or
dictionary insertion order.
"""

from __future__ import annotations

import json
import math
from typing import Any

_MISSING = object()


def canonical_json(value: Any) -> str:
    """Serialize *value* to a canonical JSON string.

    Keys are sorted, separators are compact, non-ASCII text is preserved and
    NaN/Infinity are rejected.  Used both for output and for equality checks.
    """
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def deep_clone(value: Any) -> Any:
    """Return a structural copy built only from dict/list/scalars.

    Unlike ``copy.deepcopy`` this never invokes user code and therefore cannot
    carry unexpected object identities into a patch operation.
    """
    if isinstance(value, dict):
        return {k: deep_clone(v) for k, v in value.items()}
    if isinstance(value, list):
        return [deep_clone(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            raise ValueError("non-finite floats are not valid JSON values")
        return value
    raise TypeError("unsupported JSON type: %r" % type(value).__name__)


def json_equal(a: Any, b: Any) -> bool:
    """Compare two JSON values by canonical representation."""
    return canonical_json(a) == canonical_json(b)


def is_scalar(value: Any) -> bool:
    """True when *value* is neither a dict nor a list."""
    return not isinstance(value, (dict, list))


def type_name(value: Any) -> str:
    """Stable human-readable type label for diagnostics."""
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if value is None:
        return "null"
    return type(value).__name__


def sha256_hex(data: bytes) -> str:
    """Return the lowercase hex SHA-256 digest of *data*."""
    import hashlib

    return hashlib.sha256(data).hexdigest()
