"""Mechanical text comparison. Reports differences only."""
from __future__ import annotations

import difflib
import hashlib
from pathlib import Path
from typing import Any

MAX_COMPARE_BYTES = 2 * 1024 * 1024


def _read_version(path: Path) -> str:
    raw = path.read_bytes()
    if len(raw) > MAX_COMPARE_BYTES:
        raise ValueError(f"{path.name} exceeds the {MAX_COMPARE_BYTES} byte comparison limit")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name} is not valid UTF-8") from exc
    if path.suffix.lower() == ".json":
        from .validation import load_json_strict

        data = load_json_strict(text)
        if isinstance(data, dict):
            for key in ("text", "content"):
                if isinstance(data.get(key), str):
                    return data[key]
            if isinstance(data.get("documents"), list):
                parts = [d.get("text", "") for d in data["documents"] if isinstance(d, dict)]
                return "\n".join(str(p) for p in parts)
        raise ValueError(f"{path.name}: JSON must contain a text field or documents list")
    return text


def compare_texts(a_text: str, b_text: str) -> dict[str, Any]:
    a_lines = a_text.splitlines()
    b_lines = b_text.splitlines()
    line_ops = []
    matcher = difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        entry: dict[str, Any] = {"op": tag, "version_a_lines": [i1 + 1, i2], "version_b_lines": [j1 + 1, j2]}
        if tag in ("delete", "replace"):
            entry["removed"] = a_lines[i1:i2]
        if tag in ("insert", "replace"):
            entry["added"] = b_lines[j1:j2]
        if tag == "replace":
            word_ops = []
            for wtag, wi1, wi2, wj1, wj2 in difflib.SequenceMatcher(
                None, a_lines[i1:i2], b_lines[j1:j2], autojunk=False
            ).get_opcodes():
                if wtag != "equal":
                    word_ops.append({"op": wtag, "removed": a_lines[i1:i2][wi1:wi2], "added": b_lines[j1:j2][wj1:wj2]})
            entry["line_level_changes"] = len(word_ops)
        line_ops.append(entry)
    return {
        "version_a_sha256": hashlib.sha256(a_text.encode("utf-8")).hexdigest(),
        "version_b_sha256": hashlib.sha256(b_text.encode("utf-8")).hexdigest(),
        "identical": a_text == b_text,
        "a_line_count": len(a_lines),
        "b_line_count": len(b_lines),
        "change_count": len(line_ops),
        "changes": line_ops,
        "note": "Mechanical comparison only. It reports differences and does not decide which version governs, authenticate signatures or prove completeness.",
        "human_review_required": True,
    }


def compare_documents(path_a: str | Path, path_b: str | Path) -> dict[str, Any]:
    pa = Path(path_a)
    pb = Path(path_b)
    if not pa.is_file() or not pb.is_file():
        raise ValueError("both comparison inputs must be existing files")
    result = compare_texts(_read_version(pa), _read_version(pb))
    result["version_a_file"] = pa.name
    result["version_b_file"] = pb.name
    return result
