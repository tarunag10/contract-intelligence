"""Check both text revision projections against independently supplied Word controls."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

from .document_studio import _upload, _word
from .quote_verifier import DRAFT_FLAGS


def _xml(raw: bytes) -> Any:
    from lxml import etree

    if len(raw) > 2_000_000:
        raise ValueError("oversize main story")
    root = etree.fromstring(raw, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    if root.getroottree().docinfo.doctype or sum(1 for _ in root.iter()) > 40_000:
        raise ValueError("unsupported XML")
    return root


def _package(raw: bytes) -> dict[str, bytes]:
    if not raw.startswith(b"PK\x03\x04"):
        raise ValueError("expected DOCX")
    with ZipFile(BytesIO(raw)) as archive:
        members = archive.infolist()
        if (len(members) > 256 or len({m.filename for m in members}) != len(members)
                or sum(m.file_size for m in members) > 10_000_000
                or any(m.is_dir() or m.compress_type not in (0, 8) or m.flag_bits & 1 for m in members)):
            raise ValueError("unsupported package")
        return {m.filename: archive.read(m) for m in members}


def _project(raw: bytes, *, accept: bool, stats: dict[str, Any]) -> tuple[bytes, list[Any]]:
    """Flatten supported insertions and deletions without running the comparison writer."""
    from lxml import etree
    from .word_redline import XML, w

    root = _xml(raw)
    if root.tag != w("document") or len(root.findall(w("body"))) != 1:
        raise ValueError("invalid main story")
    ids = set()
    changed = set()
    paragraphs = root.find(w("body")).findall(".//" + w("p"))
    if not 1 <= len(paragraphs) <= 2000:
        raise ValueError("paragraph limit")
    total = 0
    views = []
    for index, para in enumerate(paragraphs):
        chars: list[tuple[str, Any]] = []
        for child in list(para):
            if child.tag == w("pPr"):
                continue
            if child.text and child.text.strip():
                raise ValueError("unexpected content outside text runs")
            deleted = child.tag == w("del")
            revision = deleted or child.tag == w("ins")
            if revision:
                ident = child.get(w("id"), "")
                if (not ident.isascii() or not ident.isdecimal() or len(ident) > 10
                        or int(ident) in ids or not child.get(w("author"), "").strip() or not len(child)):
                    raise ValueError("invalid revision metadata")
                ids.add(int(ident))
                changed.add(index)
            for run in list(child) if revision else [child]:
                if run.text and run.text.strip():
                    raise ValueError("unexpected text outside a text element")
                tags = [n.tag for n in run]
                text_tag = w("delText" if deleted else "t")
                if run.tag != w("r") or tags not in ([text_tag], [w("rPr"), text_tag]):
                    raise ValueError("unsupported run")
                node = run[-1]
                text = node.text
                space = f"{{{XML}}}space"
                if (not text or len(node) or set(node.attrib) - {space}
                        or (text.strip() != text and node.get(space) != "preserve")):
                    raise ValueError("invalid text or spacing")
                total += len(text)
                if total > 400_000:
                    raise ValueError("text limit")
                if revision and deleted == accept:
                    continue
                style = (tuple(sorted(run.attrib.items())),
                         sha256(etree.tostring(run[0], method="c14n")).digest() if len(run) == 2 else b"")
                if len(chars) + len(text) > 4000:
                    raise ValueError("oversize paragraph")
                chars.extend((c, style) for c in text)
            para.remove(child)
        views.append(chars)
    # Non-text structure, section properties and table positions remain intact.
    stats.update(revision_count=len(ids), paragraphs=len(views),
                 changed_paragraphs=[i + 1 for i in sorted(changed)])
    return etree.tostring(root, method="c14n"), views


def verify(payload: dict[str, Any]) -> dict[str, Any]:
    """Check the three specified copies only. No authority to circulate the result."""
    from lxml import etree
    from .word_redline import D

    if not isinstance(payload, dict) or set(payload) != {"original", "clean", "tracked"}:
        raise ValueError("Supply only original, clean and tracked DOCX as base64 strings")
    blobs = {key: _upload({"name": key + ".docx", "content": value})[1] for key, value in payload.items()}
    blockers: list[str] = []
    report: dict[str, Any] = {
        **DRAFT_FLAGS, "status": "blocked", "blockers": blockers,
        "sha256": {k: sha256(v).hexdigest() for k, v in blobs.items()},
        "revision_count": 0, "paragraphs": 0, "changed_paragraphs": [],
        "accepted_matches_clean": False, "rejected_matches_original": False, "package_matches_original": False,
        "note": "Bounded XML projections only. Verify trusted baselines, approval, metadata and desktop rendering separately.",
    }
    try:
        parts = {k: _package(v) for k, v in blobs.items()}
        stories = {k: files.pop(D) for k, files in parts.items()}
        if any(len(data) > 2_000_000 for data in stories.values()):
            raise ValueError("oversize main story")
        with TemporaryDirectory() as folder:
            for name in ("original", "clean"):
                _word(Path(folder) / (name + ".docx"), blobs[name])
        # The tracked package must inherit the exact original ancillary parts.
        # Only the separate clean control may have different core properties.
        if parts["original"] != parts["tracked"]:
            blockers.append("tracked_package_changed")
        else:
            report["package_matches_original"] = True
        for key in ("original", "clean"):
            parts[key].pop("docProps/core.xml", None)
        if parts["original"] != parts["clean"]:
            blockers.append("clean_package_changed")
        original = _project(stories["original"], accept=False, stats={})
        clean = _project(stories["clean"], accept=True, stats={})
        rejected = _project(stories["tracked"], accept=False, stats=report)
        accepted = _project(stories["tracked"], accept=True, stats={})
        if original[0] != clean[0]:
            blockers.append("control_structure_changed")
        if not report["revision_count"]:
            blockers.append("no_text_revisions")
        report["accepted_matches_clean"] = accepted == clean
        if not report["accepted_matches_clean"]:
            blockers.append("accepted_projection_mismatch")
        report["rejected_matches_original"] = rejected == original
        if not report["rejected_matches_original"]:
            blockers.append("rejected_projection_mismatch")
        if any(rejected[1][i - 1] == accepted[1][i - 1] for i in report["changed_paragraphs"]):
            blockers.append("redundant_revision_paragraph")
    except (ValueError, KeyError, BadZipFile, ZlibError, RuntimeError, EOFError, etree.LxmlError):
        blockers.append("unsupported_or_malformed_docx")
    if not blockers:
        report["status"] = "ok"
    return report
