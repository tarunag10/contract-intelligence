"""Resolve canonical knowledge paths from a checkout or the bundled reference copy."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE_ROOT = Path(__file__).resolve().parent / "reference"


def knowledge_path(relative: str | Path) -> Path:
    """Return the repository path when present, otherwise the bundled reference path.

    Only relative paths inside the repository or reference bundle are accepted.
    """
    rel = Path(str(relative).replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"knowledge path must be relative and stay inside the package: {relative!r}")
    candidate = ROOT / rel
    if candidate.exists():
        return candidate
    bundled = REFERENCE_ROOT / rel
    if bundled.exists():
        return bundled
    return candidate
