"""RFC 7386 JSON Merge Patch.

A compact alternative to JSON Patch where a ``null`` member means "remove"
and objects are merged recursively.  Provided here for round-tripping with
JSON Patch and for callers that prefer the simpler merge semantics.
"""

from __future__ import annotations

from typing import Any, Dict

from .model import ADD, REMOVE, REPLACE, MergePatchError
from .pointer import escape_token
from .util import deep_clone, is_scalar, json_equal


def apply_merge(target: Any, patch: Any) -> Any:
    """Apply an RFC 7386 merge patch to *target*, returning a new value."""
    if is_scalar(patch) or isinstance(patch, list):
        return deep_clone(patch)

    if not isinstance(patch, dict):
        raise TypeError("merge patch must be an object, array or scalar")

    if is_scalar(target) or isinstance(target, list) or target is None:
        base: Dict[str, Any] = {}
    else:
        base = deep_clone(target)

    result = dict(base)
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = apply_merge(base.get(key), value)
    return result


def generate_merge(source: Any, target: Any) -> Any:
    """Build a minimal RFC 7386 merge patch from *source* to *target*."""
    # Scalars and arrays replace wholesale.  Even when unchanged, an empty
    # object patch is NOT a no-op for them: RFC 7386 turns a non-object target
    # into an empty object.  Return the value itself to preserve it.
    if is_scalar(target) or isinstance(target, list):
        return deep_clone(target)
    if json_equal(source, target):
        return {}
    if not isinstance(target, dict):
        return deep_clone(target)

    if is_scalar(source) or isinstance(source, list) or source is None:
        source = {}

    patch: Dict[str, Any] = {}
    for key in sorted(source.keys() - target.keys()):
        patch[key] = None  # removal (RFC 7386 encodes deletion as null)
    for key in sorted(target.keys()):
        if key not in source:
            if target[key] is None:
                # RFC 7386 cannot express "create a member whose value is null":
                # a null in the patch is defined as a deletion.
                raise MergePatchError(
                    "cannot create null-valued member %r with RFC 7386 merge "
                    "patch; use jsondelta.diff.generate instead" % key
                )
            if isinstance(target[key], dict):
                # A new object-valued key is recursively merged by apply_merge,
                # so its nested nulls would be read as deletions. Regenerate it
                # as a nested patch instead of copying it verbatim.
                patch[key] = generate_merge({}, target[key])
            else:
                # Scalars and arrays replace wholesale; nulls inside an array
                # are ordinary data, not deletions.
                patch[key] = deep_clone(target[key])
        elif not json_equal(source[key], target[key]):
            if target[key] is None:
                raise MergePatchError(
                    "cannot set member %r to null with RFC 7386 merge patch "
                    "(null means removal); use jsondelta.diff.generate instead" % key
                )
            # Only emit members that actually changed.  Skipping equal values
            # avoids emitting `{}` (which would mean "replace with empty object").
            patch[key] = generate_merge(source[key], target[key])
    return patch


def merge_to_patch(patch: Any, path: str = "") -> list:
    """Translate an RFC 7386 merge patch into an equivalent JSON Patch list."""
    operations: list = []
    if not isinstance(patch, dict):
        operations.append({"op": REPLACE, "path": path, "value": deep_clone(patch)})
        return operations
    for key in sorted(patch.keys()):
        child = path + "/" + escape_token(str(key))
        value = patch[key]
        if value is None:
            operations.append({"op": REMOVE, "path": child})
        elif isinstance(value, dict):
            operations.extend(merge_to_patch(value, child))
        else:
            # 'add' creates a missing member or replaces an existing one, which
            # matches merge-patch semantics for scalar/array values.
            operations.append({"op": ADD, "path": child, "value": deep_clone(value)})
    return operations
