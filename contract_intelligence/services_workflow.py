"""Offline services drafting pilot. No client mandate or legal approval is inferred."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any

from .clause_dependencies import clause_impact
from .negotiation import negotiate_cap
from .services_pack import assemble_pack
from .services_desk import render_services

EXPECTED = ("MSA", "SLA", "SOW", "NDA", "SAAS", "DPA", "SECURITY", "PRICE", "CHANGE", "EXIT")
FLAGS = {"draft_only": True, "human_approval_required": True, "external_action_authorised": False}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _impact(drafts: dict[str, str], version: str) -> dict[str, Any]:
    return clause_impact({
        "documents": [{"id": key, "text": text, "version": version if key == "MSA" else "v1",
                       "sha256": _sha(text)} for key, text in drafts.items()],
        "expected": list(EXPECTED), "changed": ["MSA:8.1"], "terms": ["Charges"],
    })


def assemble_review(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or set(payload) != {"answers", "scenario"}:
        raise ValueError("Expected answers and scenario")
    drafts = assemble_pack(payload["answers"])
    advice = negotiate_cap(payload["scenario"])
    impact = _impact(drafts, "v1")
    matches = [u for u in impact["units"] if u["id"] == "MSA:8.1"]
    if len(matches) != 1:
        raise ValueError("Expected exactly one MSA clause 8.1")
    unit = matches[0]
    base = drafts["MSA"]
    start = unit["start"]
    original = base[start:unit["end"]].splitlines()[0]
    wording = advice["wording"]
    if not wording.startswith("8.1 ") or len(wording.splitlines()) != 1 or wording == original:
        raise ValueError("Expected a single revised clause 8.1")
    proposal = base[:start] + wording + base[start+len(original):]
    proposed_impact = _impact({**drafts, "MSA": proposal}, "proposed")
    findings = [dict(item, snapshot=key) for key, graph in (("original", impact), ("proposal", proposed_impact))
                for item in graph["findings"]]
    return {"status": "review_required" if findings else "ok", "drafts": drafts, "original": original,
            "proposal": proposal, "impact": impact, "proposed_impact": proposed_impact,
            "scenario": payload["scenario"], "answers": payload["answers"], "negotiation": advice,
            "findings": findings, "proposal_sha256": _sha(proposal), "base_sha256": _sha(base), **FLAGS}


def _outputs(report: dict[str, Any]) -> dict[str, str]:
    files = {f"drafts/{name}.txt": report["drafts"][name] for name in EXPECTED if name in report["drafts"]}
    files["review.html"] = render_services(report)
    files["review.json"] = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if not report["findings"]:
        files["proposal.txt"] = report["proposal"]
    return files


def check_pack(payload: Any, root: Path) -> dict[str, Any]:
    """Compare text with independent regeneration from a trusted request, never an edited manifest."""
    report = assemble_review(payload)
    expected = _outputs(report)
    if root.is_symlink() or not root.is_dir() or (root / "drafts").is_symlink():
        raise ValueError("Expected an existing local pack without symlinks")
    mismatches = []
    for rel, value in expected.items():
        path = root / rel
        data = value.encode()
        if (path.is_symlink() or not path.is_file() or path.stat().st_size != len(data)
                or path.read_bytes() != data):
            mismatches.append(rel)
    return {"status": "review_required" if mismatches else report["status"],
            "checked": sorted(expected), "mismatches": mismatches, "findings": report["findings"],
            "scope": "Generated text, JSON and HTML only. Additional files and Word documents are outside this check.",
            **FLAGS}


def _word(root: Path, report: dict[str, Any]) -> None:
    from docx import Document  # type: ignore
    from .word_redline import redline_word

    for rel, text in [(f"drafts/{name}", report["drafts"][name]) for name in EXPECTED] + [
            ("proposal", report["proposal"])]:
        doc = Document()
        for i, line in enumerate(text.splitlines()):
            doc.add_paragraph(line, style="Title" if i == 0 and not line[:1].isdigit() else "Normal")
        out = root / f"{rel}.docx"
        doc.save(str(out))
        os.chmod(out, 0o600)
    redline_word(root / "drafts/MSA.docx", root / "proposal.docx", root / "redline.docx")


def export_pack(payload: Any, root: Path, *, word: bool = False) -> dict[str, Any]:
    report = assemble_review(payload)
    files = _outputs(report)
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    try:
        (root / "drafts").mkdir(mode=0o700)
        for rel, value in files.items():
            path = root / rel
            with path.open("xb") as out:
                out.write(value.encode())
            os.chmod(path, 0o600)
        if word and not report["findings"]:
            _word(root, report)
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise
    return {"status": report["status"], "findings": report["findings"], "desk": str(root / "review.html"),
            "impacted": report["impact"]["impacted"], "word_exported": word and not report["findings"],
            "notice": "Fictional drafts. Verify assumptions, legal scope and commercial authority independently.",
            **FLAGS}
