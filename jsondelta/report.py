"""Deterministic, human-readable operation reports.

Given a document and a patch, ``dry_run`` walks each operation on a detached
clone and records whether it would succeed.  The resulting report renders to
stable Markdown / JSON with no timestamps or host-specific data, making it
suitable for CI artefacts and code-review checklists.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .model import StepResult
from .ops import apply_one
from .util import canonical_json


def dry_run(document: Any, patch: List[Dict[str, Any]]) -> List[StepResult]:
    """Simulate each operation and report its status without mutating inputs."""
    steps: List[StepResult] = []
    working = document
    for index, operation in enumerate(patch):
        op = str(operation.get("op", "?"))
        path = str(operation.get("path", ""))
        try:
            working = apply_one(working, operation)
            steps.append(StepResult(index, op, path, "applied"))
        except Exception as exc:  # noqa: BLE001 - report every failure uniformly
            steps.append(
                StepResult(index, op, path, "failed", "%s: %s" % (type(exc).__name__, exc))
            )
    return steps


def render_markdown(document: Any, patch: List[Dict[str, Any]],
                    steps: List[StepResult]) -> str:
    """Render a deterministic Markdown audit table."""
    lines = [
        "# JsonDelta Dry-Run Report",
        "",
        "## Input",
        "",
        "```json",
        canonical_json(document),
        "```",
        "",
        "## Patch",
        "",
        "```json",
        canonical_json(patch),
        "```",
        "",
        "## Operations",
        "",
        "| # | Op | Path | Status | Detail |",
        "| --- | --- | --- | --- | --- |",
    ]
    for step in steps:
        detail = step.detail.replace("|", "\\|").replace("\n", " ")
        lines.append(
            "| %d | %s | `%s` | %s | %s |"
            % (step.index, step.op, step.path, step.status, detail)
        )
    applied = sum(1 for s in steps if s.status == "applied")
    lines += [
        "",
        "## Summary",
        "",
        "- Total operations: %d" % len(steps),
        "- Applied: %d" % applied,
        "- Failed: %d" % (len(steps) - applied),
        "",
    ]
    return "\n".join(lines)


def render_json(document: Any, patch: List[Dict[str, Any]],
                steps: List[StepResult]) -> str:
    """Render a canonical JSON audit object."""
    applied = sum(1 for s in steps if s.status == "applied")
    payload = {
        "input": document,
        "patch": patch,
        "operations": [s.to_dict() for s in steps],
        "summary": {
            "total": len(steps),
            "applied": applied,
            "failed": len(steps) - applied,
        },
    }
    return canonical_json(payload)
