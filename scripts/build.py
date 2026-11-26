#!/usr/bin/env python3
"""Deterministic release builder for JsonDelta.

Produces, in dist/:
  - jsondelta-<ver>-py3-none-any.whl   (pure-Python wheel with RECORD)
  - jsondelta-<ver>.pyz                (zipapp, single-file executable)
  - jsondelta-<ver>-src.zip            (source archive)
  - SHA256SUMS

Everything is byte-reproducible: fixed timestamps, sorted entries, normalized
file order. No third-party dependencies are used.
"""

from __future__ import annotations

import base64
import hashlib
import io
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
NAME = "jsondelta"
VERSION = "1.0.0"

WHEEL_TAGS = "py3-none-any"
FIXED_DATE = (2024, 1, 1, 0, 0, 0)

PACKAGE_FILES = [
    "__init__.py", "__main__.py", "cli.py", "diff.py", "merge.py",
    "model.py", "ops.py", "pointer.py", "report.py", "util.py",
    "validate.py", "py.typed",
]
DOCS = [
    "README.md", "README.zh-TW.md", "README.en.md", "LICENSE",
    "CHANGELOG.md", "CONTRIBUTING.md", "pyproject.toml",
]


def _fixed_time(_name: str) -> tuple:
    return FIXED_DATE


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _record_hash(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(
        hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")


def read_pkg(name: str) -> bytes:
    with open(os.path.join(ROOT, NAME, name), "rb") as fh:
        return fh.read()


def _add(zf: zipfile.ZipFile, arcname: str, data: bytes,
         mode: int = 0o644) -> None:
    info = zipfile.ZipInfo(arcname, date_time=_fixed_time(arcname))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = mode << 16
    zf.writestr(info, data)


def build_wheel() -> str:
    out_name = f"{NAME}-{VERSION}-{WHEEL_TAGS}.whl"
    dist_info = f"{NAME}-{VERSION}.dist-info"
    wheel_meta = (f"Wheel-Version: 1.0\nGenerator: {NAME}-build\n"
                  f"Root-Is-Purelib: true\nTag: {WHEEL_TAGS}\n")
    entry_points = "[console_scripts]\njsondelta = jsondelta.cli:main\n"
    metadata = (
        f"Metadata-Version: 2.1\nName: {NAME}\nVersion: {VERSION}\n"
        f"Summary: Deterministic, offline JSON Patch (RFC 6902) and "
        f"Merge Patch (RFC 7386) engine with diff, invert and audit reports.\n"
        f"License: MIT\nRequires-Python: >=3.8\n"
    )
    body = [(f"{NAME}/{f}", read_pkg(f)) for f in sorted(PACKAGE_FILES)]
    extra = [
        (f"{dist_info}/METADATA", metadata.encode("utf-8")),
        (f"{dist_info}/WHEEL", wheel_meta.encode("utf-8")),
        (f"{dist_info}/entry_points.txt", entry_points.encode("utf-8")),
    ]
    record_lines = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, data in body + extra:
            _add(zf, arcname, data)
            record_lines.append(f"{arcname},{_record_hash(data)},{len(data)}")
        record_name = f"{dist_info}/RECORD"
        record_lines.append(f"{record_name},,")
        record_data = "\n".join(record_lines) + "\n"
        _add(zf, record_name, record_data.encode("utf-8"))
    data = buf.getvalue()
    with open(os.path.join(DIST, out_name), "wb") as fh:
        fh.write(data)
    return out_name


def build_zipapp() -> str:
    out_name = f"{NAME}-{VERSION}.pyz"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(PACKAGE_FILES):
            _add(zf, f"{NAME}/{f}", read_pkg(f))
        main = ("import sys\nfrom jsondelta.cli import main\n"
                "sys.exit(main())\n")
        _add(zf, "__main__.py", main.encode("utf-8"), mode=0o755)
    data = b"#!/usr/bin/env python3\n" + buf.getvalue()
    path = os.path.join(DIST, out_name)
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o755)
    return out_name


def build_src_zip() -> str:
    out_name = f"{NAME}-{VERSION}-src.zip"
    tests = sorted(f for f in os.listdir(os.path.join(ROOT, "tests"))
                   if f.endswith(".py"))
    scripts = sorted(f for f in os.listdir(os.path.join(ROOT, "scripts"))
                     if f.endswith(".py"))
    include = ([f"{NAME}/{f}" for f in sorted(PACKAGE_FILES)]
               + [f"tests/{f}" for f in tests]
               + [f"scripts/{f}" for f in scripts]
               + list(DOCS))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in include:
            full = os.path.join(ROOT, rel)
            if not os.path.isfile(full):
                continue
            with open(full, "rb") as fh:
                data = fh.read()
            _add(zf, f"{NAME}-{VERSION}/{rel}", data)
    data = buf.getvalue()
    with open(os.path.join(DIST, out_name), "wb") as fh:
        fh.write(data)
    return out_name


def main() -> None:
    os.makedirs(DIST, exist_ok=True)
    produced = [build_wheel(), build_zipapp(), build_src_zip()]
    sums = []
    for name in produced:
        with open(os.path.join(DIST, name), "rb") as fh:
            sums.append(f"{_sha256(fh.read())}  {name}")
    with open(os.path.join(DIST, "SHA256SUMS"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(sums) + "\n")
    produced.append("SHA256SUMS")
    for name in produced:
        size = os.path.getsize(os.path.join(DIST, name))
        print(f"  {name:<44} {size:>9,} bytes")


if __name__ == "__main__":
    main()
