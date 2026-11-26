"""Deterministic RFC 6902 patch generation.

``generate`` computes a minimal, stable patch that transforms one JSON value
into another.  Determinism is guaranteed by:

  * object keys are always visited in sorted order;
  * arrays are aligned with a longest-common-subsequence whose tie-breaking
    rule is fixed (prefer deleting from the source first);
  * no timestamps, host paths or hash-order iterations ever enter the output.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .model import ADD, REMOVE, REPLACE
from .pointer import escape_token
from .util import json_equal


def generate(source: Any, target: Any) -> List[Dict[str, Any]]:
    """Return a JSON Patch list turning *source* into *target*."""
    operations: List[Dict[str, Any]] = []
    _diff(source, target, "", operations)
    return operations


def _child(base: str, token: str) -> str:
    return base + "/" + escape_token(str(token))


def _diff(source: Any, target: Any, path: str, out: List[Dict[str, Any]]) -> None:
    # Same value -> nothing to do.
    if json_equal(source, target):
        return

    # Type change -> replace whole node.
    if isinstance(source, dict) and isinstance(target, dict):
        _diff_object(source, target, path, out)
        return
    if isinstance(source, list) and isinstance(target, list):
        _diff_array(source, target, path, out)
        return
    out.append({"op": REPLACE, "path": path, "value": target})


def _diff_object(source: Dict[str, Any], target: Dict[str, Any],
                 path: str, out: List[Dict[str, Any]]) -> None:
    for key in sorted(source.keys() - target.keys()):
        out.append({"op": REMOVE, "path": _child(path, key)})
    for key in sorted(target.keys() - source.keys()):
        out.append({"op": ADD, "path": _child(path, key), "value": target[key]})
    for key in sorted(source.keys() & target.keys()):
        _diff(source[key], target[key], _child(path, key), out)


def _lcs(source: List[Any], target: List[Any]) -> List[Tuple[int, int]]:
    """Return matched (source_index, target_index) pairs of an LCS.

    Tie-breaking: when two cells are equal we follow the "delete from source"
    branch, which is deterministic and tends to produce fewer insert ops.
    """
    n, m = len(source), len(target)
    dp: List[List[int]] = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if json_equal(source[i], target[j]):
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])

    pairs: List[Tuple[int, int]] = []
    i = j = 0
    while i < n and j < m:
        if json_equal(source[i], target[j]):
            pairs.append((i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1  # delete from source
        else:
            j += 1  # insert from target
    return pairs


def _diff_array(source: List[Any], target: List[Any],
                path: str, out: List[Dict[str, Any]]) -> None:
    """Emit array operations using an LCS alignment.

    Source elements not in the LCS are removed (highest index first so earlier
    removals do not shift later indices).  Matched elements are then diffed in
    place.  Target-only elements are inserted at the correct index.
    """
    pairs = _lcs(source, target)
    matched_source = {i for i, _ in pairs}

    # 1. Remove unmatched source elements, descending so indices stay valid.
    for i in range(len(source) - 1, -1, -1):
        if i not in matched_source:
            out.append({"op": REMOVE, "path": _child(path, str(i))})

    # 2. Walk the alignment, inserting target-only items and diffing matches.
    #    ``cursor`` tracks the live index while rebuilding the target array.
    cursor = 0
    pair_by_target = {j: i for i, j in pairs}
    for j, target_item in enumerate(target):
        if j in pair_by_target:
            i = pair_by_target[j]
            _diff(source[i], target_item, _child(path, str(cursor)), out)
            cursor += 1
        else:
            out.append({"op": ADD, "path": _child(path, str(cursor)), "value": target_item})
            cursor += 1
