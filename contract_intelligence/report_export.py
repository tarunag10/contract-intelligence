"""Draft review memo and redline table export.

Exports are draft-only work product for human review. They never approve, sign,
send or file anything and never modify input files.
"""
from __future__ import annotations

import copy
import html
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .validation import load_json_file_strict

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
}
SUPPORTED_FORMATS = ("html", "md", "markdown", "json", "docx")
NOTE = (
    "Draft review memo only. It does not approve, sign, send, serve, terminate, waive, "
    "admit, settle, pay, file or approve anything. A qualified solicitor remains responsible."
)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (str, int, float)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _flatten_findings(payload: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for item in payload.get("findings", []) if isinstance(payload.get("findings"), list) else []:
        if isinstance(item, dict):
            entry = copy.deepcopy(item)
            entry.setdefault("_role", payload.get("role") or payload.get("agent_id") or "")
            findings.append(entry)
    for handoff in payload.get("handoffs", []) if isinstance(payload.get("handoffs"), list) else []:
        if not isinstance(handoff, dict):
            continue
        role = handoff.get("agent_id", "")
        for item in handoff.get("findings", []) if isinstance(handoff.get("findings"), list) else []:
            if isinstance(item, dict):
                entry = copy.deepcopy(item)
                entry["_role"] = role
                findings.append(entry)
    return findings


def _flatten_actions(payload: dict[str, Any]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    for item in payload.get("actions", []) if isinstance(payload.get("actions"), list) else []:
        if isinstance(item, dict):
            entry = copy.deepcopy(item)
            entry.setdefault("_role", payload.get("role") or payload.get("agent_id") or "")
            actions.append(entry)
    for handoff in payload.get("handoffs", []) if isinstance(payload.get("handoffs"), list) else []:
        if not isinstance(handoff, dict):
            continue
        role = handoff.get("agent_id", "")
        for item in handoff.get("actions", []) if isinstance(handoff.get("actions"), list) else []:
            if isinstance(item, dict):
                entry = copy.deepcopy(item)
                entry["_role"] = role
                actions.append(entry)
    return actions


def _normalise_changes(payload: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    raw_changes_value = payload.get("changes")
    if not isinstance(raw_changes_value, list):
        redlines = payload.get("redlines")
        raw_changes_value = redlines if isinstance(redlines, list) else []
    raw_changes: list[Any] = raw_changes_value
    for index, item in enumerate(raw_changes):
        if not isinstance(item, dict):
            rows.append(
                {
                    "change_id": f"CH-{index + 1}",
                    "document_id": "",
                    "clause": "",
                    "locator": "",
                    "original": "",
                    "proposed": _text(item),
                    "reason": "",
                    "status": "",
                }
            )
            continue
        rows.append(
            {
                "change_id": _text(item.get("id") or item.get("change_id") or f"CH-{index + 1}"),
                "document_id": _text(item.get("document_id")),
                "clause": _text(item.get("clause") or item.get("clause_id")),
                "locator": _text(item.get("locator") or item.get("section")),
                "original": _text(item.get("original") if "original" in item else item.get("before") if "before" in item else item.get("from")),
                "proposed": _text(item.get("proposed") if "proposed" in item else item.get("after") if "after" in item else item.get("to")),
                "reason": _text(item.get("reason") or item.get("rationale")),
                "status": _text(item.get("status")),
            }
        )
    return rows


def _citations(finding: dict[str, Any]) -> list[str]:
    citations: list[str] = []
    for item in finding.get("evidence", []) if isinstance(finding.get("evidence"), list) else []:
        if isinstance(item, dict):
            doc_id = _text(item.get("document_id"))
            locator = _text(item.get("locator"))
            if doc_id or locator:
                citations.append(f"{doc_id} @ {locator}".strip())
        elif item is not None:
            citations.append(_text(item))
    for authority in finding.get("authorities", []) if isinstance(finding.get("authorities"), list) else []:
        if isinstance(authority, dict):
            url = _text(authority.get("url"))
            pinpoint = _text(authority.get("pinpoint"))
            checked = _text(authority.get("checked_on"))
            status = _text(authority.get("status"))
            parts = [part for part in (pinpoint, url, f"checked_on={checked}" if checked else "", f"status={status}" if status else "") if part]
            if parts:
                citations.append(" | ".join(parts))
    return citations


def _quote_text(locator: str) -> str:
    if locator.startswith("quote:"):
        return locator[len("quote:"):]
    return ""


def _normalise_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("report payload must be a JSON object")
    source = copy.deepcopy(payload)
    raw_summary = source.get("summary")
    summary: dict[str, Any] = raw_summary if isinstance(raw_summary, dict) else {}
    status = summary.get("status") or source.get("status") or "UNKNOWN_STATUS"
    findings = _flatten_findings(source)
    actions = _flatten_actions(source)
    changes = _normalise_changes(source)
    missing = [
        finding
        for finding in findings
        if _text(finding.get("status")) in ("missing", "conflicting", "unverified")
        or _text(finding.get("key")) == "evidence.missing"
    ]
    return {
        "matter_id": _text(source.get("matter_id") or summary.get("matter_id")),
        "scope": _text(source.get("scope") or summary.get("scope")),
        "status": _text(status),
        "summary": summary,
        "findings": findings,
        "changes": changes,
        "actions": actions,
        "missing": missing,
    }


def _flag_lines() -> list[str]:
    return [
        "human_approval_required: true",
        "external_action_authorised: false",
        "draft_only: true",
    ]


def build_report_json(payload: Any) -> dict[str, Any]:
    """Return the JSON-serializable report object with draft-only flags."""
    if not isinstance(payload, dict):
        raise ValueError("report payload must be a JSON object")
    base = copy.deepcopy(payload)
    raw_summary = base.get("summary")
    summary: dict[str, Any] = raw_summary if isinstance(raw_summary, dict) else {}
    normalised = _normalise_payload(payload)
    summary.update(DRAFT_FLAGS)
    summary.setdefault("status", normalised["status"])
    base["summary"] = summary
    base["report_type"] = "contract-intelligence-draft-review-memo"
    base["report_status"] = normalised["status"]
    base["human_approval_required"] = True
    base["external_action_authorised"] = False
    base["draft_only"] = True
    base["report_note"] = NOTE
    base["missing_evidence_and_unresolved"] = copy.deepcopy(normalised["missing"])
    try:
        json.dumps(base, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"report payload is not finite JSON: {exc}") from exc
    return base


def _md_cell(value: Any) -> str:
    text = html.escape(_text(value), quote=False).replace("|", "\\|").replace("\n", "<br>")
    return text if text else " "


def render_report_markdown(payload: Any) -> str:
    normalised = _normalise_payload(payload)
    lines: list[str] = ["# Draft contract review memo", ""]
    lines.append(f"- **Status:** {_md_cell(normalised['status'])}")
    if normalised["matter_id"]:
        lines.append(f"- **Matter:** {_md_cell(normalised['matter_id'])}")
    if normalised["scope"]:
        lines.append(f"- **Scope:** {_md_cell(normalised['scope'])}")
    for flag in _flag_lines():
        lines.append(f"- **{flag.split(':')[0]}:** {flag.split(':', 1)[1].strip()}")
    lines += ["", f"> {NOTE}", "", "## Findings", ""]
    if normalised["findings"]:
        lines.append("| # | Key | Role | Kind | Status | Risk | Finding | Citations |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for index, finding in enumerate(normalised["findings"], 1):
            citations = "; ".join(_citations(finding))
            lines.append(
                "| "
                + " | ".join(
                    _md_cell(value)
                    for value in (
                        index,
                        finding.get("key"),
                        finding.get("_role"),
                        finding.get("kind"),
                        finding.get("status"),
                        ", ".join(_text(r) for r in finding.get("risk_levels", []) if r is not None)
                        if isinstance(finding.get("risk_levels"), list)
                        else "",
                        finding.get("value"),
                        citations,
                    )
                )
                + " |"
            )
    else:
        lines.append("No findings were supplied.")
    lines += ["", "## Proposed changes and redline", ""]
    if normalised["changes"]:
        lines.append("| Change | Document | Clause | Locator | Original wording | Proposed wording | Reason | Status |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for row in normalised["changes"]:
            lines.append(
                "| "
                + " | ".join(
                    _md_cell(row[key])
                    for key in ("change_id", "document_id", "clause", "locator", "original", "proposed", "reason", "status")
                )
                + " |"
            )
    else:
        lines.append("No proposed changes were supplied.")
    lines += ["", "## Missing evidence and unresolved items", ""]
    if normalised["missing"]:
        for finding in normalised["missing"]:
            lines.append(
                f"- **{_md_cell(finding.get('key')) or 'unresolved'}** "
                f"({_md_cell(finding.get('status'))}): {_md_cell(finding.get('value'))}"
            )
    else:
        lines.append("None recorded in the supplied payload. This does not prove completeness.")
    lines += ["", "## Actions", ""]
    if normalised["actions"]:
        for action in normalised["actions"]:
            owner = _md_cell(action.get("owner")) or "unassigned"
            deadline = _md_cell(action.get("deadline")) or "no deadline supplied"
            role = _md_cell(action.get("_role"))
            suffix = f" [{role}]" if role else ""
            lines.append(f"- {_md_cell(action.get('action'))}{suffix} (owner: {owner}; deadline: {deadline})")
    else:
        lines.append("No actions were supplied.")
    lines += ["", "## Draft flags", ""]
    for flag in _flag_lines():
        lines.append(f"- `{flag}`")
    return "\n".join(lines) + "\n"


def render_report_html(payload: Any) -> str:
    normalised = _normalise_payload(payload)
    esc = lambda value: html.escape(_text(value), quote=True)
    parts: list[str] = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
        "<title>Draft contract review memo</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.45}table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{border:1px solid #bbb;padding:.4rem;vertical-align:top;text-align:left}.flags{background:#f4f4f4;padding:.8rem;border:1px solid #bbb}blockquote{margin:.3rem 0;padding-left:.6rem;border-left:3px solid #999}</style>",
        "</head>",
        "<body>",
        "<h1>Draft contract review memo</h1>",
        f"<p><strong>Status:</strong> {esc(normalised['status'])}</p>",
    ]
    if normalised["matter_id"]:
        parts.append(f"<p><strong>Matter:</strong> {esc(normalised['matter_id'])}</p>")
    if normalised["scope"]:
        parts.append(f"<p><strong>Scope:</strong> {esc(normalised['scope'])}</p>")
    parts.append(
        '<div class="flags"><strong>Draft flags</strong><ul>'
        + "".join(f"<li><code>{esc(flag)}</code></li>" for flag in _flag_lines())
        + "</ul></div>"
    )
    parts.append(f"<p>{esc(NOTE)}</p>")

    parts.append("<h2>Findings</h2>")
    if normalised["findings"]:
        parts.append(
            "<table><thead><tr><th>#</th><th>Key</th><th>Role</th><th>Kind</th><th>Status</th><th>Risk</th><th>Finding</th><th>Citations</th></tr></thead><tbody>"
        )
        for index, finding in enumerate(normalised["findings"], 1):
            risk = ", ".join(_text(r) for r in finding.get("risk_levels", []) if r is not None) if isinstance(finding.get("risk_levels"), list) else ""
            citations = _citations(finding)
            citation_html = "".join(
                f"<div><code>{esc(citation)}</code>"
                + (f"<blockquote>{esc(_quote_text(citation.split(' @ ', 1)[1] if ' @ ' in citation else ''))}</blockquote>" if _quote_text(citation.split(" @ ", 1)[1] if " @ " in citation else "") else "")
                + "</div>"
                for citation in citations
            ) or "None supplied"
            parts.append(
                "<tr>"
                f"<td>{index}</td><td>{esc(finding.get('key'))}</td><td>{esc(finding.get('_role'))}</td>"
                f"<td>{esc(finding.get('kind'))}</td><td>{esc(finding.get('status'))}</td><td>{esc(risk)}</td>"
                f"<td>{esc(finding.get('value'))}</td><td>{citation_html}</td>"
                "</tr>"
            )
        parts.append("</tbody></table>")
    else:
        parts.append("<p>No findings were supplied.</p>")

    parts.append("<h2>Proposed changes and redline</h2>")
    if normalised["changes"]:
        parts.append(
            "<table><thead><tr><th>Change</th><th>Document</th><th>Clause</th><th>Locator</th><th>Original wording</th><th>Proposed wording</th><th>Reason</th><th>Status</th></tr></thead><tbody>"
        )
        for row in normalised["changes"]:
            parts.append(
                "<tr>"
                + "".join(f"<td>{esc(row[key])}</td>" for key in ("change_id", "document_id", "clause", "locator", "original", "proposed", "reason", "status"))
                + "</tr>"
            )
        parts.append("</tbody></table>")
    else:
        parts.append("<p>No proposed changes were supplied.</p>")

    parts.append("<h2>Missing evidence and unresolved items</h2>")
    if normalised["missing"]:
        parts.append("<ul>")
        for finding in normalised["missing"]:
            parts.append(
                f"<li><strong>{esc(finding.get('key') or 'unresolved')}</strong> ({esc(finding.get('status'))}): {esc(finding.get('value'))}</li>"
            )
        parts.append("</ul>")
    else:
        parts.append("<p>None recorded in the supplied payload. This does not prove completeness.</p>")

    parts.append("<h2>Actions</h2>")
    if normalised["actions"]:
        parts.append("<ul>")
        for action in normalised["actions"]:
            owner = _text(action.get("owner")) or "unassigned"
            deadline = _text(action.get("deadline")) or "no deadline supplied"
            role = _text(action.get("_role"))
            suffix = f" [{role}]" if role else ""
            parts.append(f"<li>{esc(action.get('action'))}{esc(suffix)} (owner: {esc(owner)}; deadline: {esc(deadline)})</li>")
        parts.append("</ul>")
    else:
        parts.append("<p>No actions were supplied.</p>")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"


def _prepare_output(output_path: str | Path, input_paths: list[str | Path] | None) -> Path:
    output = Path(output_path)
    resolved = output.resolve()
    for item in input_paths or []:
        if resolved == Path(item).resolve():
            raise ValueError("output must differ from all input files")
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def _write_text_exclusive(output: Path, text: str) -> None:
    created = False
    try:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            created = True
            stream.write(text)
        os.chmod(output, 0o600)
    except Exception:
        if created and output.exists():
            try:
                output.unlink()
            except OSError:
                pass
        raise


def _write_docx_exclusive(output: Path, payload: Any) -> None:
    try:
        import docx  # type: ignore
    except ImportError as exc:
        raise ValueError("python-docx is not installed; DOCX export is unavailable") from exc
    normalised = _normalise_payload(payload)
    document = docx.Document()
    document.add_heading("Draft contract review memo", level=1)
    document.add_paragraph(f"Status: {normalised['status']}")
    if normalised["matter_id"]:
        document.add_paragraph(f"Matter: {normalised['matter_id']}")
    if normalised["scope"]:
        document.add_paragraph(f"Scope: {normalised['scope']}")
    document.add_heading("Draft flags", level=2)
    for flag in _flag_lines():
        document.add_paragraph(flag, style="List Bullet")
    document.add_paragraph(NOTE)
    document.add_heading("Findings", level=2)
    if normalised["findings"]:
        table = document.add_table(rows=1, cols=7)
        headers = ("Key", "Role", "Kind", "Status", "Risk", "Finding", "Citations")
        for cell, header in zip(table.rows[0].cells, headers, strict=False):
            cell.text = header
        for finding in normalised["findings"]:
            row = table.add_row().cells
            risk = ", ".join(_text(r) for r in finding.get("risk_levels", []) if r is not None) if isinstance(finding.get("risk_levels"), list) else ""
            values = (
                _text(finding.get("key")),
                _text(finding.get("_role")),
                _text(finding.get("kind")),
                _text(finding.get("status")),
                risk,
                _text(finding.get("value")),
                "; ".join(_citations(finding)),
            )
            for cell, value in zip(row, values, strict=False):
                cell.text = value
    else:
        document.add_paragraph("No findings were supplied.")
    document.add_heading("Proposed changes and redline", level=2)
    if normalised["changes"]:
        table = document.add_table(rows=1, cols=7)
        headers = ("Change", "Document", "Clause", "Original wording", "Proposed wording", "Reason", "Status")
        for cell, header in zip(table.rows[0].cells, headers, strict=False):
            cell.text = header
        for row_data in normalised["changes"]:
            row = table.add_row().cells
            values = (
                row_data["change_id"],
                row_data["document_id"],
                row_data["clause"],
                row_data["original"],
                row_data["proposed"],
                row_data["reason"],
                row_data["status"],
            )
            for cell, value in zip(row, values, strict=False):
                cell.text = value
    else:
        document.add_paragraph("No proposed changes were supplied.")
    document.add_heading("Missing evidence and unresolved items", level=2)
    if normalised["missing"]:
        for finding in normalised["missing"]:
            document.add_paragraph(
                f"{_text(finding.get('key')) or 'unresolved'} ({_text(finding.get('status'))}): {_text(finding.get('value'))}",
                style="List Bullet",
            )
    else:
        document.add_paragraph("None recorded in the supplied payload. This does not prove completeness.")
    document.add_heading("Actions", level=2)
    if normalised["actions"]:
        for action in normalised["actions"]:
            owner = _text(action.get("owner")) or "unassigned"
            deadline = _text(action.get("deadline")) or "no deadline supplied"
            document.add_paragraph(
                f"{_text(action.get('action'))} (owner: {owner}; deadline: {deadline})",
                style="List Bullet",
            )
    else:
        document.add_paragraph("No actions were supplied.")

    fd, temp_name = tempfile.mkstemp(prefix=".report-", suffix=".docx", dir=str(output.parent))
    os.close(fd)
    temp = Path(temp_name)
    try:
        document.save(str(temp))
        os.chmod(temp, 0o600)
        os.link(temp, output)
    finally:
        if temp.exists():
            temp.unlink()


def export_report(
    payload: Any,
    output_path: str | Path,
    fmt: str = "md",
    *,
    input_paths: list[str | Path] | None = None,
) -> Path:
    """Export a draft review memo in html, md, json or docx format.

    Refuses to overwrite an existing file or to write over an input file.
    Returns the new output path. Does not modify input files.
    """
    if not isinstance(fmt, str) or fmt.strip().lower() not in SUPPORTED_FORMATS:
        raise ValueError("format must be one of: html, md, markdown, json, docx")
    normalised_fmt = fmt.strip().lower()
    if normalised_fmt == "markdown":
        normalised_fmt = "md"
    output = _prepare_output(output_path, input_paths)
    if normalised_fmt == "json":
        data = build_report_json(payload)
        _write_text_exclusive(output, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    elif normalised_fmt == "md":
        _write_text_exclusive(output, render_report_markdown(payload))
    elif normalised_fmt == "html":
        _write_text_exclusive(output, render_report_html(payload))
    else:
        _write_docx_exclusive(output, payload)
    return output


def export_report_file(input_path: str | Path, output_path: str | Path, fmt: str = "md") -> Path:
    """Load a JSON payload file and export a report beside it without overwriting it."""
    source = Path(input_path)
    if source.resolve() == Path(output_path).resolve():
        raise ValueError("output must differ from the input file")
    if not source.is_file():
        raise ValueError(f"input file does not exist: {source}")
    payload = load_json_file_strict(source)
    if not isinstance(payload, dict):
        raise ValueError("report payload must be a JSON object")
    return export_report(payload, output_path, fmt, input_paths=[source])
