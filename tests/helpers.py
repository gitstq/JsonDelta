"""Shared test helpers."""

import subprocess
import sys

from jsondelta.util import canonical_json

ROOT = None  # set in __init__


def run_cli(*args, stdin=None):
    """Invoke the CLI in a subprocess and return (returncode, stdout, stderr)."""
    proc = subprocess.run(
        [sys.executable, "-m", "jsondelta", *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return proc.returncode, proc.stdout, proc.stderr


def canon(value):
    return canonical_json(value)
