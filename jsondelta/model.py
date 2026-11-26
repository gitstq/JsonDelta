"""Data structures and typed exceptions for JsonDelta."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class JsonDeltaError(Exception):
    """Base class for all JsonDelta errors."""


class PointerError(JsonDeltaError):
    """Raised for malformed JSON Pointers or unresolvable paths."""


class PatchError(JsonDeltaError):
    """Raised when a patch document is structurally invalid."""


class MergePatchError(JsonDeltaError):
    """Raised when a transformation cannot be expressed as RFC 7386 merge patch.

    RFC 7386 defines ``null`` as "remove this member", so a target document
    that requires *setting* a member to ``null`` has no merge-patch encoding.
    Use :func:`jsondelta.diff.generate` (RFC 6902) in that case.
    """


class OperationError(JsonDeltaError):
    """Raised when a single operation cannot be applied to a document."""


class TestFailedError(OperationError):
    """Raised when a ``test`` operation's expected value does not match."""


# The six RFC 6902 operation kinds.
ADD = "add"
REMOVE = "remove"
REPLACE = "replace"
MOVE = "move"
COPY = "copy"
TEST = "test"
VALID_OPS = frozenset({ADD, REMOVE, REPLACE, MOVE, COPY, TEST})


@dataclass(frozen=True)
class StepResult:
    """The outcome of applying one operation during a dry run or apply."""

    index: int
    op: str
    path: str
    status: str  # "applied" | "skipped" | "failed"
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "op": self.op,
            "path": self.path,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass
class ApplyResult:
    """Result of applying a whole patch."""

    document: Any
    steps: List[StepResult] = field(default_factory=list)
    ok: bool = True
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "error": self.error,
            "steps": [s.to_dict() for s in self.steps],
        }
