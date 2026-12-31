"""Internal-only M01 revision archives. The caller manages access and private storage."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .round_desk import render_rounds
from .workspace_service import _data
from .services_workflow import EXPECTED, FLAGS

_METADATA = ("id", "title", "revision", "actor", "created_at", "sha256")


def _json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _word_files(versions: dict[str, dict[str, str]]) -> dict[str, bytes]:
    from .round_word import export_round_word

    pairs = ("v1-v3", "v2-v3", "v3-v4", "v4") if "v4" in versions else ("v1-v3", "v2-v3")
    allowed = {f"word/{doc}-{pair}.docx" for doc in ("MSA", "SLA") for pair in pairs}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        names = export_round_word(root, versions)
        if (root / "word").is_symlink() or not set(names) <= allowed or any((root / name).is_symlink() for name in names):
            raise ValueError("Unexpected Word export path")
        return {name: (root / name).read_bytes() for name in names}


def export_revision(record: dict[str, Any], *, word: bool = False) -> bytes:
    """Replay exactly one frozen revision. Never substitute a newer review on drift."""
    if (type(word) is not bool or not isinstance(record, dict) or set(record) != {*_METADATA, "data"}
            or type(record["revision"]) is not int or record["revision"] < 1):
        raise ValueError("Expected one stored workspace revision")
    data = record["data"]
    if not isinstance(data, dict) or set(data) != {"request", "counter", "history", "report"}:
        raise ValueError("Incomplete workspace revision")
    # Store.get verifies the chain. Replay must also respect withdrawn decision scopes.
    report = _data(data["request"], data["counter"], data["history"])["report"]
    if _json(report) != _json(data["report"]):
        raise ValueError("Stored review differs from replay. Export withheld.")

    files = {
        "internal/history.json": _json(data["history"]),
        "internal/request.json": _json(data["request"]),
        "internal/review.json": _json(data["report"]),
        "internal/review.html": render_rounds(report).encode(),
    }
    versions = report["versions"]
    if "v4" in versions and not report["blockers"]:
        for name in EXPECTED:
            files[f"v4/{name}.txt"] = versions["v4"][name].encode()
    if word and not report["diff"]["blockers"]:
        files.update(_word_files(versions))

    manifest = {
        "format": "M01-internal-1",
        "audience": "internal",
        **{key: record[key] for key in _METADATA},
        "data_sha256": sha256(_json(data)).hexdigest(),
        "snapshot_sha256": report["snapshot_sha256"],
        "status": report["status"],
        "blockers": report["blockers"],
        "word_requested": word,
        "word_files": sorted(name for name in files if name.startswith("word/")),
        "files": {name: sha256(content).hexdigest() for name, content in files.items()},
        **FLAGS,
    }
    files["manifest.json"] = _json(manifest)
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED)
    return result.getvalue()
