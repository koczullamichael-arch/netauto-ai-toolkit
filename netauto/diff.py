"""Unified diff between two config snapshots for a device."""
from __future__ import annotations

import difflib
from pathlib import Path


def diff_configs(old_path: Path, new_path: Path) -> str:
    old_lines = old_path.read_text().splitlines(keepends=True)
    new_lines = new_path.read_text().splitlines(keepends=True)
    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=old_path.name,
        tofile=new_path.name,
    )
    return "".join(diff)
