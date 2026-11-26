# Changelog

All notable changes to this project are documented here. This project adheres
to [Semantic Versioning](https://semver.org/) and follows the
[Angular commit convention](https://github.com/angular/angular/blob/main/CONTRIBUTING.md#-commit-message-guidelines).

## [1.0.0] - 2026-11-26

### Added

- `feat(core)`: full RFC 6902 JSON Patch engine — `add`, `remove`, `replace`,
  `move`, `copy`, `test` operations with RFC 6901 JSON Pointer addressing.
- `feat(diff)`: deterministic minimal patch generation with sorted object keys
  and fixed-tie-break LCS array alignment.
- `feat(invert)`: reversible patches; inverse computation restores overwritten
  destination values and resolves append sentinels to concrete indices.
- `feat(merge)`: RFC 7386 Merge Patch apply/generate and `merge_to_patch`
  conversion, with explicit `MergePatchError` for unrepresentable null targets.
- `feat(validate)`: strict structural patch validation.
- `feat(report)`: byte-reproducible Markdown / JSON dry-run audit reports.
- `feat(cli)`: seven subcommands — `diff`, `apply`, `invert`, `merge`,
  `validate`, `report`, `pointer`, with file and stdin support.
- `test`: 79 unit tests plus 15,000 randomized round-trip fuzz cases.
- `docs`: trilingual README (简体中文 / 繁體中文 / English), contributing guide
  and deterministic release builder with SHA256SUMS.

### Notes

- Zero third-party dependencies; Python 3.8+.
- Release artefacts are byte-reproducible (fixed timestamps, sorted entries).
