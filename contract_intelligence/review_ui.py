"""Local-only draft review page and decision record writer.

The review layer shows findings beside quoted evidence and records draft
review decisions. It never approves wording for external use and never signs,
sends, files, terminates, waives, admits, settles or pays anything.
"""
from __future__ import annotations

import copy
import hmac
import html
import json
import os
import secrets
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

from .validation import load_json_strict

DECISIONS = ("approve_draft", "reject", "needs_more_facts")
DECISION_MEANINGS = {
    "approve_draft": "Draft wording noted for solicitor review only. This is not approval to sign, send or use externally.",
    "reject": "Draft wording rejected for this review record. Record the reason in the note.",
    "needs_more_facts": "Review paused pending more facts or evidence. No conclusion is recorded.",
}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
MAX_BODY_BYTES = 65_536
DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
}
NOTE = (
    "Local draft review layer only. Decisions are drafts for a qualified solicitor. "
    "No external action is taken."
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


def _indexed_findings(payload: Any) -> list[tuple[str, dict[str, Any]]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    indexed: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()
    for index, finding in enumerate(_flatten_findings(payload), 1):
        raw_id = finding.get("id") if isinstance(finding.get("id"), str) and finding["id"].strip() else None
        if raw_id is None:
            raw_id = finding.get("finding_id") if isinstance(finding.get("finding_id"), str) and finding["finding_id"].strip() else None
        finding_id = raw_id.strip() if raw_id else f"finding-{index}"
        if finding_id in seen:
            raise ValueError(f"duplicate finding_id: {finding_id}")
        seen.add(finding_id)
        indexed.append((finding_id, finding))
    return indexed


def _quote_for_locator(locator: str) -> str:
    if locator.startswith("quote:"):
        return locator[len("quote:"):]
    return ""


def _evidence_html(finding: dict[str, Any]) -> str:
    items: list[str] = []
    for item in finding.get("evidence", []) if isinstance(finding.get("evidence"), list) else []:
        if isinstance(item, dict):
            doc_id = html.escape(_text(item.get("document_id")), quote=True)
            locator = _text(item.get("locator"))
            raw_quote = item.get("quote")
            quote = raw_quote if isinstance(raw_quote, str) and raw_quote.strip() else _quote_for_locator(locator)
            loc_escaped = html.escape(locator, quote=True)
            if quote:
                items.append(
                    f"<li><code>{doc_id}</code> <code>{loc_escaped}</code>"
                    f"<blockquote>{html.escape(quote, quote=True)}</blockquote></li>"
                )
            else:
                items.append(f"<li><code>{doc_id}</code> <code>{loc_escaped}</code></li>")
        else:
            items.append(f"<li>{html.escape(_text(item), quote=True)}</li>")
    return "<ul>" + "".join(items) + "</ul>" if items else "<p>No evidence supplied.</p>"


def build_review_html(payload: Any, session_token: str | None = None) -> str:
    """Build the self-contained local review page. All payload text is escaped."""
    indexed = _indexed_findings(payload)
    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    status = summary.get("status") or payload.get("status") or "UNKNOWN_STATUS"
    matter_id = payload.get("matter_id") or summary.get("matter_id") or ""
    esc = lambda value: html.escape(_text(value), quote=True)
    parts: list[str] = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Contract Intelligence draft review</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.45;max-width:80rem}.finding{border:1px solid #bbb;padding:1rem;margin:1rem 0}.flags{background:#f4f4f4;padding:.8rem;border:1px solid #bbb}blockquote{margin:.3rem 0;padding-left:.6rem;border-left:3px solid #999}button{margin-right:.4rem}code{overflow-wrap:anywhere}</style>",
        "</head>",
        "<body>",
        "<h1>Contract Intelligence draft review</h1>",
        f"<p><strong>Status:</strong> {esc(status)}</p>",
    ]
    if matter_id:
        parts.append(f"<p><strong>Matter:</strong> {esc(matter_id)}</p>")
    parts.append(
        '<div class="flags"><strong>Draft flags</strong><ul>'
        "<li><code>human_approval_required: true</code></li>"
        "<li><code>external_action_authorised: false</code></li>"
        "<li><code>draft_only: true</code></li>"
        "</ul>"
        f"<p>{html.escape(NOTE)}</p></div>"
    )
    if not indexed:
        parts.append("<p>No findings were supplied.</p>")
    for finding_id, finding in indexed:
        fid = html.escape(finding_id, quote=True)
        key = esc(finding.get("key"))
        kind = esc(finding.get("kind"))
        fstatus = esc(finding.get("status"))
        risk = (
            ", ".join(_text(r) for r in finding.get("risk_levels", []) if r is not None)
            if isinstance(finding.get("risk_levels"), list)
            else ""
        )
        role = esc(finding.get("_role"))
        parts.append(f'<article class="finding" data-finding-id="{fid}">')
        parts.append(f"<h2>{fid} — {key}</h2>")
        parts.append(
            f"<p><strong>Role:</strong> {role or 'unspecified'} | <strong>Kind:</strong> {kind} | "
            f"<strong>Status:</strong> {fstatus} | <strong>Risk:</strong> {esc(risk)}</p>"
        )
        parts.append(f"<p>{esc(finding.get('value'))}</p>")
        parts.append("<h3>Quoted evidence</h3>")
        parts.append(_evidence_html(finding))
        parts.append('<div class="controls">')
        for decision in DECISIONS:
            parts.append(
                f'<button type="button" data-finding-id="{fid}" data-decision="{decision}">{decision}</button>'
            )
        parts.append("</div>")
        parts.append('<p class="decision-result" aria-live="polite"></p>')
        parts.append("</article>")
    parts.append(
        """<script>
const reviewToken = __SESSION_TOKEN__;
async function sendDecision(findingId, decision) {
  const result = await fetch('/decision', {
    method: 'POST',
    headers: {'Content-Type': 'application/json', 'X-Review-Token': reviewToken},
    body: JSON.stringify({finding_id: findingId, decision: decision, note: ''})
  });
  return result.json();
}
document.querySelectorAll('button[data-decision]').forEach(function (button) {
  button.addEventListener('click', async function () {
    const card = button.closest('article');
    const target = card ? card.querySelector('.decision-result') : null;
    try {
      const data = await sendDecision(button.dataset.findingId, button.dataset.decision);
      if (target) target.textContent = data.status === 'recorded' ? 'Draft decision recorded locally: ' + data.record.decision : (data.error || 'Decision rejected');
    } catch (error) {
      if (target) target.textContent = 'Decision was not recorded.';
    }
  });
});
</script>"""
    )
    parts.append("</body></html>")
    return "\n".join(parts).replace("__SESSION_TOKEN__", json.dumps(session_token or "")) + "\n"


def apply_review_decision(
    payload: Any,
    finding_id: str,
    decision: str,
    note: str = "",
    reviewer: str | None = None,
) -> dict[str, Any]:
    """Return a draft review record for one finding. Does not modify the payload."""
    if not isinstance(finding_id, str) or not finding_id.strip():
        raise ValueError("finding_id must be a non-empty string")
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of: {', '.join(DECISIONS)}")
    if not isinstance(note, str):
        raise ValueError("note must be a string")
    if reviewer is not None and (not isinstance(reviewer, str) or not reviewer.strip()):
        raise ValueError("reviewer must be null or a non-empty string")
    indexed = _indexed_findings(payload)
    target = next(((fid, finding) for fid, finding in indexed if fid == finding_id.strip()), None)
    if target is None:
        raise ValueError(f"unknown finding_id: {finding_id}")
    fid, finding = target
    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    record: dict[str, Any] = {
        "record_type": "contract-intelligence-draft-review-record",
        "schema_version": 1,
        "matter_id": payload.get("matter_id") or summary.get("matter_id"),
        "source_status": summary.get("status") or payload.get("status"),
        "finding_id": fid,
        "finding_snapshot": copy.deepcopy(finding),
        "decision": decision,
        "decision_meaning": DECISION_MEANINGS[decision],
        "note": note,
        "reviewer": reviewer,
        **DRAFT_FLAGS,
        "note_external_action": "Draft review record only. No external action was taken or authorised.",
    }
    try:
        json.dumps(record, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"review record is not finite JSON: {exc}") from exc
    return record


def write_review_record(path: str | Path, record: Any) -> Path:
    """Write one draft review record exclusively. Refuses to overwrite."""
    if not isinstance(record, dict):
        raise ValueError("review record must be a JSON object")
    if not isinstance(record.get("decision"), str) or record["decision"] not in DECISIONS:
        raise ValueError(f"record.decision must be one of: {', '.join(DECISIONS)}")
    if record.get("external_action_authorised") is True:
        raise ValueError("review record must not authorise an external action")
    saved = copy.deepcopy(record)
    saved.update(DRAFT_FLAGS)
    saved.setdefault("record_type", "contract-intelligence-draft-review-record")
    saved.setdefault("schema_version", 1)
    try:
        data = json.dumps(saved, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    except (TypeError, ValueError) as exc:
        raise ValueError(f"review record is not finite JSON: {exc}") from exc
    output = Path(path)
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            created = True
            stream.write(data)
        os.chmod(output, 0o600)
    except Exception:
        if created and output.exists():
            try:
                output.unlink()
            except OSError:
                pass
        raise
    return output


def _next_record_path(base: Path) -> Path:
    if not base.exists():
        return base
    index = 2
    while True:
        candidate = base.with_name(f"{base.stem}-{index}{base.suffix or '.json'}")
        if not candidate.exists():
            return candidate
        index += 1


def _validate_host(host: str) -> str:
    if not isinstance(host, str) or host.strip().lower() not in LOOPBACK_HOSTS:
        raise ValueError("review UI may bind only to a loopback host: 127.0.0.1, localhost or ::1")
    return host.strip()


class _IPv6HTTPServer(HTTPServer):
    address_family = socket.AF_INET6


def _make_handler(
    payload: dict[str, Any],
    record_path: Path | None,
    on_decision: Callable[[dict[str, Any]], None] | None,
    state: dict[str, Any],
    session_token: str,
):
    class ReviewHandler(BaseHTTPRequestHandler):
        server_version = "ContractIntelligenceReview/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _host_allowed(self) -> bool:
            raw_host = (self.headers.get("Host") or "").strip()
            if not raw_host:
                return False
            if raw_host.startswith("["):
                end = raw_host.find("]")
                hostname = raw_host[1:end] if end != -1 else ""
            else:
                hostname = raw_host.rsplit(":", 1)[0] if ":" in raw_host else raw_host
            if hostname.strip().lower() not in LOOPBACK_HOSTS:
                return False
            origin = self.headers.get("Origin")
            if origin is None:
                return True
            parsed = urlparse(origin)
            return parsed.scheme in ("http", "https") and (parsed.hostname or "").lower() in LOOPBACK_HOSTS

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, data: dict[str, Any]) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802
            if not self._host_allowed():
                self._send_json(403, {"status": "forbidden", "error": "request must use a loopback host and origin"})
                return
            path = urlparse(self.path).path
            if path != "/":
                self._send_json(404, {"status": "not_found", "draft_only": True, "external_action_authorised": False})
                return
            try:
                page = build_review_html(payload, session_token=session_token).encode("utf-8")
            except ValueError as exc:
                self._send_json(400, {"status": "invalid", "error": str(exc)})
                return
            self._send(200, page, "text/html; charset=utf-8")

        def do_POST(self) -> None:  # noqa: N802
            if not self._host_allowed():
                self._send_json(403, {"status": "forbidden", "error": "request must use a loopback host and origin"})
                return
            content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                self._send_json(415, {"status": "invalid", "error": "Content-Type must be application/json"})
                return
            provided_token = self.headers.get("X-Review-Token") or ""
            if not isinstance(provided_token, str) or not hmac.compare_digest(provided_token, session_token):
                self._send_json(403, {"status": "forbidden", "error": "missing or invalid review session token"})
                return
            path = urlparse(self.path).path
            if path != "/decision":
                self._send_json(404, {"status": "not_found", "draft_only": True, "external_action_authorised": False})
                return
            raw_length = self.headers.get("Content-Length")
            try:
                length = int(raw_length) if raw_length is not None else -1
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY_BYTES:
                self._send_json(413, {"status": "invalid", "error": "request body is missing or too large"})
                return
            body = self.rfile.read(length)
            try:
                data = load_json_strict(body.decode("utf-8"))
            except (UnicodeError, ValueError) as exc:
                self._send_json(400, {"status": "invalid", "error": f"invalid JSON: {exc}"})
                return
            if not isinstance(data, dict):
                self._send_json(400, {"status": "invalid", "error": "request body must be a JSON object"})
                return
            unknown = sorted(set(data) - {"finding_id", "decision", "note", "reviewer"})
            if unknown:
                self._send_json(400, {"status": "invalid", "error": "unknown request key: " + ", ".join(unknown)})
                return
            finding_id = data.get("finding_id")
            decision = data.get("decision")
            if not isinstance(finding_id, str) or not isinstance(decision, str):
                self._send_json(400, {"status": "invalid", "error": "finding_id and decision must be strings"})
                return
            try:
                record = apply_review_decision(
                    payload,
                    finding_id,
                    decision,
                    note=data.get("note", ""),
                    reviewer=data.get("reviewer"),
                )
                written: str | None = None
                if record_path is not None:
                    target = _next_record_path(record_path)
                    write_review_record(target, record)
                    written = str(target)
                if on_decision is not None:
                    on_decision(copy.deepcopy(record))
                state["records"].append(record)
            except (ValueError, OSError, TypeError) as exc:
                self._send_json(400, {"status": "invalid", "error": str(exc)})
                return
            response: dict[str, Any] = {
                "status": "recorded",
                "record": record,
                **DRAFT_FLAGS,
                "note": NOTE,
            }
            if written is not None:
                response["record_path"] = written
            self._send_json(200, response)

    return ReviewHandler


def create_server(
    payload: Any,
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    record_path: str | Path | None = None,
    on_decision: Callable[[dict[str, Any]], None] | None = None,
) -> HTTPServer:
    """Create a local-only review HTTP server. Makes no network call until served."""
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    _indexed_findings(payload)  # validate duplicate finding IDs early
    bind_host = _validate_host(host)
    if isinstance(port, bool) or not isinstance(port, int) or port < 0 or port > 65535:
        raise ValueError("port must be an integer from 0 to 65535")
    resolved_record_path = Path(record_path) if record_path is not None else None
    state: dict[str, Any] = {"records": []}
    session_token = secrets.token_urlsafe(24)
    handler = _make_handler(payload, resolved_record_path, on_decision, state, session_token)
    server_cls = _IPv6HTTPServer if ":" in bind_host else HTTPServer
    server = server_cls((bind_host, port), handler)
    server.review_records = state["records"]  # type: ignore[attr-defined]
    server.review_payload = payload  # type: ignore[attr-defined]
    server.review_token = session_token  # type: ignore[attr-defined]
    return server


def serve_local(
    payload: Any,
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    record_path: str | Path | None = None,
    on_decision: Callable[[dict[str, Any]], None] | None = None,
) -> None:
    """Serve the local review page until interrupted. Binds only to loopback."""
    server = create_server(payload, host=host, port=port, record_path=record_path, on_decision=on_decision)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
