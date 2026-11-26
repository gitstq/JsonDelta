"""RFC 6902 JSON Patch operation engine.

Applies add / remove / replace / move / copy / test to a document.  All
mutations operate on a detached clone so callers never observe partial state;
an operation that fails raises a typed error and leaves the original
document untouched.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from . import pointer
from .model import (
    ADD,
    COPY,
    MOVE,
    REMOVE,
    REPLACE,
    TEST,
    OperationError,
    PointerError,
    TestFailedError,
)
from .util import deep_clone, json_equal


def apply_one(document: Any, operation: Dict[str, Any]) -> Any:
    """Apply a single operation to *document*, returning a new document.

    The input document is never modified.  ``test`` is a no-op that validates
    equality; it returns an untouched clone.  Pointer-level resolution errors
    are surfaced as :class:`OperationError` so callers see one error family.
    """
    try:
        return _apply_one(document, operation)
    except PointerError as exc:
        raise OperationError(str(exc)) from exc


def _apply_one(document: Any, operation: Dict[str, Any]) -> Any:
    op = operation.get("op")
    try:
        path = operation["path"]
    except KeyError:
        raise OperationError("operation is missing required member 'path'")

    working = deep_clone(document)

    if op == TEST:
        if "value" not in operation:
            raise OperationError("test operation requires 'value'")
        actual = pointer.get(working, path)
        if not json_equal(actual, operation["value"]):
            raise TestFailedError(
                "test failed at %s: expected %r, found %r" % (path, operation["value"], actual)
            )
        return working

    if op == ADD:
        if "value" not in operation:
            raise OperationError("add operation requires 'value'")
        if path == "":
            return deep_clone(operation["value"])
        pointer.add_value(working, path, deep_clone(operation["value"]))
        return working

    if op == REMOVE:
        if path == "":
            raise OperationError("remove operation cannot target the whole document")
        pointer.remove_value(working, path)
        return working

    if op == REPLACE:
        if "value" not in operation:
            raise OperationError("replace operation requires 'value'")
        if path == "":
            return deep_clone(operation["value"])
        pointer.set_value(working, path, deep_clone(operation["value"]))
        return working

    if op in (MOVE, COPY):
        try:
            from_path = operation["from"]
        except KeyError:
            raise OperationError("%s operation requires 'from'" % op)
        value = deep_clone(pointer.get(working, from_path))
        if op == MOVE:
            if from_path == "":
                raise OperationError("move cannot take the whole document as 'from'")
            if pointer.is_prefix(from_path, path):
                raise OperationError("move cannot relocate a value into its own child")
            pointer.remove_value(working, from_path)
        if path == "":
            return value
        pointer.add_value(working, path, value)
        return working

    raise OperationError("unknown operation %r" % op)


def apply_patch(
    document: Any,
    patch: List[Dict[str, Any]],
    *,
    stop_on_error: bool = True,
) -> Any:
    """Apply a sequence of operations, returning the final document.

    Raises the first OperationError encountered unless *stop_on_error* is
    False, in which case failing operations are skipped.
    """
    current = document
    for index, operation in enumerate(patch):
        try:
            current = apply_one(current, operation)
        except (OperationError, PointerError):
            if stop_on_error:
                raise
            continue
    return current


def _resolve_append(document: Any, path: str) -> str:
    """Turn a trailing ``/-`` into the concrete index it will occupy.

    ``path`` must end in ``/-``.  The parent array is resolved in *document*
    (the pre-operation state); the appended element will land at its length.
    """
    parent = path[:-2]  # strip the trailing "/-"
    try:
        arr = pointer.get(document, parent) if parent else document
    except PointerError:
        return path
    if isinstance(arr, list):
        return (parent + "/" if parent else "/") + str(len(arr))
    return path


def _destination_info(document: Any, path: str):
    """Return ``(is_object_member, existed, old_value)`` for a destination.

    Object members are *overwritten* by add/copy/move, so an inverse must
    restore the previous value.  Array indices are *insertion points*, so no
    previous value needs restoring (the shift handles it).
    """
    if path == "":
        return (False, True, deep_clone(document))
    tokens = pointer.parse(path)
    try:
        parent = pointer.get(document, pointer.format_pointer(tokens[:-1])) \
            if len(tokens) > 1 else document
    except PointerError:
        return (False, False, None)
    if isinstance(parent, dict):
        last = tokens[-1]
        existed = last in parent
        return (True, existed, deep_clone(parent[last]) if existed else None)
    return (False, False, None)


def invert(document: Any, patch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build the inverse of *patch* for the given *document*.

    The returned patch, applied to the post-patch document, restores the
    original exactly.  Forward operations are replayed on a detached clone;
    for each one an *undo group* captures the state that existed before it
    ran.  Groups are then concatenated in reverse order, preserving the order
    of operations inside a group.  This restores overwritten destination
    values (for add/copy/move onto object members) as well as handling index
    shifts, and keeps ``test`` operations intact.
    """
    groups: List[List[Dict[str, Any]]] = []
    working = deep_clone(document)

    for operation in patch:
        op = operation.get("op")
        path = operation.get("path", "")

        # An add/copy/move whose destination ends in '/-' appends.  Its undo
        # must address the concrete index that was appended, because '-' is
        # illegal for remove/test/from.  Resolve against the pre-op state.
        concrete = _resolve_append(working, path) if path.endswith("/-") else path
        is_member, existed, old = _destination_info(working, path)

        group: List[Dict[str, Any]] = []
        if op == TEST:
            group = [{"op": TEST, "path": path, "value": deep_clone(operation["value"])}]
        elif op == ADD:
            if path == "":
                group = [{"op": ADD, "path": "", "value": deep_clone(working)}]
            elif is_member and existed:
                group = [{"op": ADD, "path": path, "value": old}]
            else:
                group = [{"op": REMOVE, "path": concrete}]
        elif op == REMOVE:
            removed = pointer.get(working, path)
            group = [{"op": ADD, "path": path, "value": deep_clone(removed)}]
        elif op == REPLACE:
            old_value = deep_clone(working) if path == "" else pointer.get(working, path)
            group = [{"op": REPLACE, "path": path, "value": old_value}]
        elif op == MOVE:
            # Forward move removes from -> then adds at path. Undo: move
            # back, then restore any value the destination overwrote.
            group = [{"op": MOVE, "from": concrete, "path": operation["from"]}]
            if path != "" and is_member and existed:
                group.append({"op": ADD, "path": path, "value": old})
        elif op == COPY:
            if path == "":
                group = [{"op": ADD, "path": "", "value": deep_clone(working)}]
            elif is_member and existed:
                group = [{"op": ADD, "path": path, "value": old}]
            else:
                group = [{"op": REMOVE, "path": concrete}]
        else:
            raise OperationError("cannot invert unknown operation %r" % op)

        groups.append(group)
        # Advance the replay state with the actual forward operation.
        working = apply_one(working, operation)

    inverse: List[Dict[str, Any]] = []
    for group in reversed(groups):
        inverse.extend(group)
    return inverse
