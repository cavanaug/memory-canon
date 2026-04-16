"""Tests for canon CLI."""

import subprocess
import sys
from pathlib import Path

CANON = Path(__file__).parent.parent / "canon"


def run(*args, env=None):
    """Run canon with given args, return (returncode, stdout, stderr)."""
    result = subprocess.run(
        [sys.executable, str(CANON)] + list(args),
        capture_output=True,
        text=True,
        env=env,
    )
    return result.returncode, result.stdout, result.stderr
