"""JsonDelta — deterministic, offline JSON Patch & Merge Patch engine.

Zero third-party dependencies. Python 3.8+.

Quick start::

    from jsondelta import diff, apply_patch, invert, validate_patch

    patch = diff(source, target)
    validate_patch(patch)
    result = apply_patch(source, patch)
    assert result == target
    assert apply_patch(target, invert(source, patch)) == source
"""

from . import diff as diff
from . import merge as merge
from . import ops as ops
from . import pointer as pointer
from . import report as report
from . import validate as validate
from .diff import generate
from .merge import apply_merge, generate_merge, merge_to_patch
from .model import (
    ApplyResult,
    JsonDeltaError,
    MergePatchError,
    OperationError,
    PatchError,
    PointerError,
    StepResult,
    TestFailedError,
)
from .ops import apply_one, apply_patch, invert
from .validate import validate_patch

__version__ = "1.0.0"

__all__ = [
    "diff", "merge", "ops", "pointer", "report", "validate",
    "generate", "apply_one", "apply_patch", "invert", "validate_patch",
    "apply_merge", "generate_merge", "merge_to_patch",
    "JsonDeltaError", "PointerError", "PatchError", "OperationError",
    "MergePatchError", "TestFailedError", "StepResult", "ApplyResult",
    "__version__",
]
