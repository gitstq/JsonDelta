"""Command-line interface for JsonDelta.

Subcommands:
  diff    - generate an RFC 6902 patch from two JSON documents
  apply   - apply a patch to a document
  invert  - compute the inverse of a patch
  merge   - apply an RFC 7386 merge patch
  validate- structurally validate a patch
  report  - produce a deterministic dry-run audit report
  pointer - resolve a JSON Pointer against a document

All commands read JSON from files or stdin and write to stdout, so they compose
cleanly in Unix pipelines.  No command performs network I/O.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, TextIO

from . import diff as diff_mod
from . import merge as merge_mod
from . import ops as ops_mod
from . import pointer as pointer_mod
from . import report as report_mod
from . import validate as validate_mod
from .util import canonical_json


def _read_json(source: str) -> Any:
    if source == "-":
        return json.load(sys.stdin)
    with open(source, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write(text: str, stream: TextIO = sys.stdout) -> None:
    stream.write(text)
    if not text.endswith("\n"):
        stream.write("\n")


def _emit_json(value: Any) -> None:
    _write(canonical_json(value))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsondelta",
        description="Deterministic, offline JSON Patch / Merge Patch engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_diff = sub.add_parser("diff", help="generate a patch: diff <source> <target>")
    p_diff.add_argument("source")
    p_diff.add_argument("target")

    p_apply = sub.add_parser("apply", help="apply a patch: apply <document> <patch>")
    p_apply.add_argument("document")
    p_apply.add_argument("patch")
    p_apply.add_argument("--lenient", action="store_true",
                         help="skip failing operations instead of aborting")

    p_inv = sub.add_parser("invert", help="invert a patch: invert <document> <patch>")
    p_inv.add_argument("document")
    p_inv.add_argument("patch")

    p_merge = sub.add_parser("merge", help="apply a merge patch: merge <document> <patch>")
    p_merge.add_argument("document")
    p_merge.add_argument("patch")
    p_merge.add_argument("--diff", action="store_true",
                         help="emit equivalent JSON Patch instead of merged document")

    p_val = sub.add_parser("validate", help="validate a patch: validate <patch>")
    p_val.add_argument("patch")

    p_rep = sub.add_parser("report", help="dry-run audit: report <document> <patch> [--format md|json]")
    p_rep.add_argument("document")
    p_rep.add_argument("patch")
    p_rep.add_argument("--format", choices=["md", "json"], default="md")

    p_ptr = sub.add_parser("pointer", help="resolve a pointer: pointer <document> <pointer>")
    p_ptr.add_argument("document")
    p_ptr.add_argument("pointer")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "diff":
            _emit_json(diff_mod.generate(_read_json(args.source), _read_json(args.target)))
        elif args.command == "apply":
            result = ops_mod.apply_patch(
                _read_json(args.document), _read_json(args.patch),
                stop_on_error=not args.lenient,
            )
            _emit_json(result)
        elif args.command == "invert":
            _emit_json(ops_mod.invert(_read_json(args.document), _read_json(args.patch)))
        elif args.command == "merge":
            doc, patch = _read_json(args.document), _read_json(args.patch)
            if args.diff:
                _emit_json(merge_mod.merge_to_patch(patch))
            else:
                _emit_json(merge_mod.apply_merge(doc, patch))
        elif args.command == "validate":
            validate_mod.validate_patch(_read_json(args.patch))
            _write("ok")
        elif args.command == "report":
            doc, patch = _read_json(args.document), _read_json(args.patch)
            steps = report_mod.dry_run(doc, patch)
            if args.format == "json":
                _write(report_mod.render_json(doc, patch, steps))
            else:
                _write(report_mod.render_markdown(doc, patch, steps))
        elif args.command == "pointer":
            _emit_json(pointer_mod.get(_read_json(args.document), args.pointer))
        return 0
    except Exception as exc:  # noqa: BLE001 - CLI surfaces a clean error line
        _write("error: %s: %s" % (type(exc).__name__, exc), sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
