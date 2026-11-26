# JsonDelta 🔀

[![Version](https://img.shields.io/badge/version-1.0.0-blue)](https://github.com/gitstq/JsonDelta/releases)
[![Python](https://img.shields.io/badge/python-3.8%2B-informational)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-0-success)](#-features)

[简体中文](README.md) | [繁體中文](README.zh-TW.md) | English

**A deterministic JSON patch engine**: implements RFC 6902 (JSON Patch) and
RFC 7386 (Merge Patch), computing minimal patches between two documents,
reversible transforms, strict validation and byte-reproducible audit reports.
**Zero third-party dependencies, pure Python standard library, fully offline.**

## 🎉 Introduction

In config management, API contract testing, state synchronisation and data
migration, the same question keeps coming up: *what exactly changed between A
and B?* Hand-written diffs are subjective and error-prone, while ad-hoc scripts
are hard to reproduce. JsonDelta turns this into a rigorous, verifiable
engineering problem:

- **One standard**: full implementation of all six RFC 6902 operations
  (add / remove / replace / move / copy / test) plus RFC 7386 merge patches,
  addressed with RFC 6901 JSON Pointers;
- **Deterministic**: object keys are processed in sorted order and arrays are
  aligned by an LCS with a fixed tie-break, so identical inputs always yield
  byte-for-byte identical patches — safe to commit as snapshot fixtures;
- **Reversible & auditable**: any patch can be inverted for rollback, and a
  dry run emits a Markdown / JSON audit table before anything executes.

Typical uses: configuration drift detection, API response contract tests,
incremental state sync, patch rollback, CI change gates and review aids.

## ✨ Features

- 🧩 **Dual-standard** — JSON Patch (RFC 6902) and Merge Patch (RFC 7386), with conversion between them;
- 🔁 **Invertible patches** — `invert()` builds an undo patch that restores the original exactly;
- 🎯 **Deterministic diff** — sorted keys plus fixed LCS tie-breaking give byte-reproducible output;
- 🛡️ **Strict validation** — checks operation names, members, pointer syntax and reserved tokens before any mutation;
- 📋 **Audit-ready** — dry runs produce stable Markdown / JSON reports suitable for CI artefacts;
- 🪶 **Zero dependencies** — standard library only, nothing to install beyond the package itself;
- 🔒 **Fully offline** — no network calls anywhere in the code; sensitive data never leaves the host;
- 🧪 **Thoroughly tested** — 79 unit tests plus 15,000 random round-trip fuzz cases all pass.

## 🚀 Quick Start

No dependencies to install; Python 3.8+ is enough. Grab the single-file `pyz`
from [`dist/`](dist/) or run from source:

```bash
git clone https://github.com/gitstq/JsonDelta.git
cd JsonDelta
python3 -m unittest discover -s tests -v   # self-test: all 79 pass
python3 -m jsondelta --help
```

As a library, three lines close the loop — generate, apply, roll back:

```python
from jsondelta import diff, apply_patch, invert

source = {"name": "ann", "tags": ["a", "b"]}
target = {"name": "ann", "tags": ["a", "b", "c"], "active": True}

patch = diff(source, target)
assert apply_patch(source, patch) == target
assert apply_patch(target, invert(source, patch)) == source
```

## 📖 Usage Guide

### Command line

Every subcommand reads JSON from files (or `-` for stdin) and writes to stdout,
so commands compose naturally in pipelines.

```bash
# 1. Generate a patch: diff <source> <target>
python3 -m jsondelta diff old.json new.json > patch.json

# 2. Apply a patch: apply <document> <patch>
python3 -m jsondelta apply old.json patch.json

# 3. Compute the inverse patch
python3 -m jsondelta invert old.json patch.json > undo.json

# 4. Validate patch structure
python3 -m jsondelta validate patch.json    # prints ok

# 5. Dry-run audit (preview every step)
python3 -m jsondelta report old.json patch.json --format md
python3 -m jsondelta report old.json patch.json --format json

# 6. Merge patch (RFC 7386)
python3 -m jsondelta merge doc.json merge.json
python3 -m jsondelta merge doc.json merge.json --diff   # convert to JSON Patch

# 7. Resolve a JSON Pointer
python3 -m jsondelta pointer doc.json "/a/b/0"
```

### Python API

| Function | Purpose |
| --- | --- |
| `diff(source, target)` | generate the minimal RFC 6902 patch from source to target |
| `apply_patch(doc, patch)` | apply a patch; `stop_on_error=False` skips failing operations |
| `apply_one(doc, op)` | apply a single operation without modifying the input |
| `invert(doc, patch)` | compute an inverse patch for rollback |
| `validate_patch(patch)` | structural validation; raises `PatchError` on bad patches |
| `generate_merge` / `apply_merge` | generate and apply RFC 7386 merge patches |
| `merge_to_patch` | convert a merge patch to an equivalent JSON Patch |
| `report.dry_run` | simulate operations, returning a list of statuses |

> **A note on Merge Patch limitations**: RFC 7386 defines `null` in a patch as
> "delete this member", so it cannot express "set a member to null". When such
> a target is requested, `generate_merge()` raises `MergePatchError` and points
> you to `diff()` (RFC 6902 has no such restriction). This is a protocol
> constraint, not an implementation defect.

### JSON Pointer

Follows RFC 6901: `~1` means `/`, `~0` means `~`; the empty pointer `""`
addresses the whole document; array indices are decimal digits and `-` is only
valid for appending.

## 💡 Design & Iteration

Four engineering problems were tackled head-on during development:

1. **Determinism**: dictionary iteration and set differences are unordered by
   default. All keys are explicitly sorted and the array LCS uses a fixed
   "prefer deleting from source" tie-break, making patches reproducible.
2. **Reversibility**: a naive inverse merely reverses operations and loses the
   overwritten value when moving onto an existing location. The new approach
   captures the pre-operation state during replay and emits grouped undo
   operations, restoring overwritten values.
3. **Protocol boundaries**: RFC 7386's `null` semantics fundamentally conflict
   with "set to null". Rather than silently emit a wrong patch, we raise a clear
   error and steer users to RFC 6902 — better to refuse than to deceive.
4. **Observability**: dry-run is factored into a standalone report layer whose
   output contains no timestamps or host paths, so reports are byte-identical
   for the same input and can be committed to version control and CI gates.

Differentiator: unlike existing text unified-diff tools, JsonDelta operates on
**structured JSON documents**, understands object-member and array semantics,
and offers standards-compliant reversible patches and protocol conversion.

## 📦 Packaging & Deployment

Use the bundled script to build reproducible release artefacts:

```bash
python3 scripts/build.py
# artefacts in dist/:
#   jsondelta-1.0.0-py3-none-any.whl   pure-Python wheel
#   jsondelta-1.0.0.pyz                single-file executable
#   jsondelta-1.0.0-src.zip            source archive
#   SHA256SUMS                         checksums
sha256sum -c dist/SHA256SUMS           # verify integrity
```

Install and run:

```bash
pip install dist/jsondelta-1.0.0-py3-none-any.whl
jsondelta --help

# or use the single-file pyz (no install needed)
python3 dist/jsondelta-1.0.0.pyz --help
```

## 🤝 Contributing

Issues and pull requests are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md)
before contributing. The project holds three hard invariants: **zero third-party
dependencies**, **deterministic output** and **fully offline**. Commit messages
follow the Angular convention (`feat` / `fix` / `docs` / `refactor` / `test` / `chore`).

## 📄 License

Released under the [MIT License](LICENSE); free for commercial and private use.
