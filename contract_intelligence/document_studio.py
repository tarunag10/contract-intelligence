"""Bounded local text evidence and explicit scoped replacements on a copy."""
from __future__ import annotations

from base64 import b64decode, b64encode
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED

from .compare import compare_texts
from .quote_verifier import DRAFT_FLAGS, MAX_QUOTE_LENGTH, verify_quotes

_MAX_BYTES = 700 * 1024
_MAX_UNITS = 2000
_MAX_TEXT = 200000


def _upload(payload: dict[str, Any]) -> tuple[str, bytes]:
    fields = {"name", "content", "quote", "locator", "replacement", "sha256"}
    if isinstance(payload, dict) and "edits" in payload:
        if set(payload) - {"name", "content", "sha256", "edits"}:
            raise ValueError("Do not combine batch and single edit fields")
        payload = {k: v for k, v in payload.items() if k != "edits"}
    if not isinstance(payload, dict) or set(payload) - fields or not all(isinstance(v, str) for v in payload.values()):
        raise ValueError("Expected document fields as strings")
    name, encoded = payload.get("name", ""), payload.get("content", "")
    if (not name.isprintable() or not name.strip() or len(name) > 160 or name.startswith(".")
            or any(c in name for c in "/\\:") or Path(name).suffix.lower() not in {".txt", ".docx", ".pdf"}):
        raise ValueError("Use a plain TXT, DOCX or PDF filename")
    if not encoded or len(encoded) > 4 * ((_MAX_BYTES + 2) // 3):
        raise ValueError("Supply a nonempty file up to 700 KiB")
    raw = b64decode(encoded, validate=True)
    if len(raw) > _MAX_BYTES or b64encode(raw).decode() != encoded:
        raise ValueError("Invalid or oversized base64 content")
    return Path(name).suffix.lower()[1:], raw


def _word(source: Path, raw: bytes) -> tuple[list[str], Any]:
    from lxml import etree
    from .word_redline import read_doc

    if not raw.startswith(b"PK\x03\x04"):
        raise ValueError("Expected a Word package")
    source.write_bytes(raw)
    try:
        with ZipFile(source) as z:
            if len(z.infolist()) > 256 or any(
                not re.fullmatch(r"[A-Za-z0-9_.\[\]/-]+", name) or ".." in name or name.startswith("/")
                or not name.endswith((".xml", ".rels", "docProps/thumbnail.jpeg")) for name in z.namelist()
            ):
                raise ValueError("Unsupported Word package parts")
        files, root, paras, runs = read_doc(source)
        if (b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
                not in files.get("[Content_Types].xml", b"") or "_rels/.rels" not in files):
            raise ValueError("Missing DOCX content types or relationships")
        for name, content in files.items():
            if name.endswith((".xml", ".rels")):
                part = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
                if part.getroottree().docinfo.doctype:
                    raise ValueError("Document type declarations are unsupported")
                if name.endswith(".rels") and any(
                    node.get("TargetMode", "Internal") != "Internal" or ":" in node.get("Target", "")
                    or node.get("Target", "").startswith(("/", "\\")) for node in part
                ):
                    raise ValueError("External relationships are unsupported")
    except (BadZipFile, RuntimeError, NotImplementedError, etree.LxmlError, KeyError, OSError) as exc:
        raise ValueError("Unsupported or malformed Word package") from exc
    return ["".join(run[0] for run in seq) for seq in runs], (files, root, paras, runs)


_Scope = dict[int, list[tuple[int, int, str]]]


def _edited_word(source: Path, parsed: Any, scope: _Scope) -> tuple[bytes, bytes]:
    from lxml import etree
    from .word_redline import D, XML, redline_word, w

    files, root, paras, runs = parsed
    for index, edits in scope.items():
        para = paras[index]
        spans = []
        offset = 0
        for run, piece in zip(para.findall(w("r")), runs[index], strict=False):
            end = offset + len(piece[0])
            spans.append((offset, end, run, piece[1]))
            offset = end
        # Apply from right to left. Keep the original start of each run stable
        # until the last earlier edit touching it has been applied.
        for start, stop, replacement in reversed(edits):
            selected = [s for s in spans if s[0] < stop and start < s[1]]
            if not selected or any(s[3] != selected[0][3] for s in selected):
                raise ValueError("Select text within one Word run or adjacent runs of identical style")
            for n, (left, _right, run, _) in enumerate(selected):
                node = run.find(w("t"))
                prefix = node.text[:start-left] if n == 0 else ""
                suffix = node.text[stop-left:] if n == len(selected) - 1 else ""
                value = prefix + (replacement if n == 0 else "") + suffix
                if value:
                    node.text = value
                    node.set(f"{{{XML}}}space", "preserve")
                else:
                    para.remove(run)
    clean = source.with_name("clean.docx")
    tracked = source.with_name("tracked.docx")
    files[D] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(clean, "x", ZIP_DEFLATED) as package:
        for name, content in files.items():
            package.writestr(name, content)
    redline_word(source, clean, tracked, _scope=scope)
    return clean.read_bytes(), tracked.read_bytes()


def _evidence(units: list[dict[str, str]], quote: str, locator: str) -> tuple[str, list[str]]:
    docs = [{"document_id": u["locator"], "text": u["text"]} for u in units if not locator or locator == u["locator"]]
    citations = [{"document_id": doc["document_id"], "quote": quote} for doc in docs]
    checks = verify_quotes({"documents": docs, "citations": citations})["citations"]
    hits = [row for row in checks if row["status"] != "missing"]
    names = [row["document_id"] for row in hits]
    if not hits:
        return "missing", []
    if len(hits) > 1 or hits[0].get("occurrences", 0) > 1:
        return "ambiguous", names
    return hits[0]["status"], names


def document(payload: dict[str, Any]) -> dict[str, Any]:
    """Inventory, check a quote or apply exact edits to a copy. No retained files."""
    fmt, raw = _upload(payload)
    batch = "edits" in payload
    edit = batch or "replacement" in payload
    requests = payload.get("edits", [payload] if edit or "quote" in payload or payload.get("locator") else [])
    if batch and (not isinstance(requests, list) or not 1 <= len(requests) <= 32):
        raise ValueError("Supply 1 to 32 explicit edits")
    for item in requests:
        if batch and (not isinstance(item, dict) or set(item) != {"locator", "quote", "replacement"}
                      or not all(isinstance(v, str) for v in item.values())
                      or not item["locator"].strip() or len(item["locator"]) > 64):
            raise ValueError("Each edit needs a locator, quote and replacement")
        quote, new = item.get("quote", ""), item.get("replacement", "")
        if not quote.strip() or len(quote) > MAX_QUOTE_LENGTH:
            raise ValueError("Use a nonblank quotation of up to 500 characters")
        if edit and (new == quote or not new.strip() or not new.isprintable() or len(new) > 2000):
            raise ValueError("Use a distinct nonblank single-line replacement up to 2,000 characters")
    digest = sha256(raw).hexdigest()
    blockers: list[str] = []
    note = "Unverified text only. Check original formatting, coverage and legal effect independently."
    with TemporaryDirectory() as directory:
        source = Path(directory) / "source.docx"
        if fmt == "txt":
            label = "line"
            text = raw.decode("utf-8")
            if any(not c.isprintable() and c not in "\n\r\t" for c in text):
                raise ValueError("Expected printable UTF-8 text")
            lines = text.splitlines()
        elif fmt == "docx":
            label = "paragraph"
            lines, parsed = _word(source, raw)
            note += " Body paragraphs include table cells in document order. Headers, footers and metadata are not reviewed."
        else:
            from .pdf_ingest import extract_pdf_bytes
            if not raw.startswith(b"%PDF-"):
                raise ValueError("Expected a PDF file")
            label = "page"
            pdf = extract_pdf_bytes(raw, "source")
            lines = [page["text"] for page in pdf["pages"]]
            blockers.extend(f"page {p['page']}: {p['status']}" for p in pdf["pages"]
                            if p["status"] != "text_extracted_unverified")
            note += " " + pdf["limitation"]
        if len(lines) > _MAX_UNITS or sum(map(len, lines)) > _MAX_TEXT:
            raise ValueError("Document exceeds 2,000 units or 200,000 text characters")
        if not any(line.strip() for line in lines):
            blockers.append("no_readable_text")
        units = [{"locator": f"{label} {i}", "text": line} for i, line in enumerate(lines, 1)]
        scope: _Scope = {}
        checks = []
        matches: list[str] = []
        state = "not_requested"
        for item in requests:
            quote, locator = item["quote"], item.get("locator", "")
            status, found = _evidence(units, quote, locator)
            checks.append({"locator": locator, "quote_status": status})
            matches.extend(found)
            if state in ("not_requested", "matched_exact"):
                state = status
            if status in ("missing", "ambiguous"):
                blockers.append("quote_" + status)
            if edit and status != "matched_exact":
                blockers.append("exact_quote_required")
            elif edit:
                index = next(i for i, unit in enumerate(units) if unit["locator"] == found[0])
                start = lines[index].index(quote)
                scope.setdefault(index, []).append((start, start + len(quote), item["replacement"]))
        for edits in scope.values():
            edits.sort()
            if any(a[1] > b[0] for a, b in zip(edits, edits[1:], strict=False)):
                blockers.append("overlapping_edits")
        if (edit or "sha256" in payload) and payload.get("sha256") != digest:
            blockers.append("source_hash_missing_or_stale")
        if edit and fmt == "pdf":
            blockers.append("pdf_read_only")
        result = {**DRAFT_FLAGS, "name": payload["name"], "sha256": digest, "format": fmt, "units": units,
                  "quote_status": state, "matches": matches, "blockers": list(dict.fromkeys(blockers)), "note": note,
                  "status": "blocked" if blockers else "ok"}
        if batch:
            result["edit_checks"] = checks
        if not edit or blockers:
            return result

        changed = lines.copy()
        changes = []
        for index, edits in sorted(scope.items()):
            for start, stop, replacement in reversed(edits):
                changed[index] = changed[index][:start] + replacement + changed[index][stop:]
            if changed[index] == lines[index]:
                raise ValueError("Edits cancel each other within one unit")
            changes.append({"op": "replace", "version_a_lines": [index + 1, index + 1],
                            "version_b_lines": [index + 1, index + 1],
                            "removed": [lines[index]], "added": [changed[index]]})
        if sum(map(len, changed)) > _MAX_TEXT:
            raise ValueError("Revised document exceeds the text limit")
        if fmt == "txt":
            revised = "".join(changed[i] + part[len(lines[i]):]
                              for i, part in enumerate(text.splitlines(keepends=True)))
            clean = revised.encode()
        else:
            clean, tracked = _edited_word(source, parsed, scope)
            from .word_check import verify
            redline = b64encode(tracked).decode()
            verification = verify({"original": payload["content"], "clean": b64encode(clean).decode(), "tracked": redline})
            result["word_check"] = verification
            if verification["status"] != "ok":
                result["blockers"] = ["word_check_failed", *verification["blockers"]]
                result["status"] = "blocked"
                return result
            result["redline"] = redline
            text = "\n".join(lines)
            revised = "\n".join(changed)
        result["clean"] = b64encode(clean).decode()
        result["clean_sha256"] = sha256(clean).hexdigest()
        # Pin rows to their original locators even where adjacent lines repeat.
        comparison = compare_texts(text, revised)
        comparison.update(change_count=len(changes), changes=changes)
        result["comparison"] = comparison
        return result
