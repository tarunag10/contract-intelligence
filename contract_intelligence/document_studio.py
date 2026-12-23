"""Bounded local text evidence and a single explicit replacement on a copy."""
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


def _edited_word(source: Path, parsed: Any, index: int, offset: int, old: str, new: str) -> tuple[bytes, bytes]:
    from lxml import etree
    from .word_redline import D, XML, redline_word, w

    files, root, paras, runs = parsed
    node = None
    at = 0
    for run, piece in zip(paras[index].findall(w("r")), runs[index]):
        end = at + len(piece[0])
        if at <= offset and offset + len(old) <= end:
            node = run.find(w("t"))
            break
        at = end
    if node is None:
        raise ValueError("Select text wholly within one Word run")
    local = offset - at
    updated = node.text[:local] + new + node.text[local + len(old):]
    if not updated:
        raise ValueError("Deleting a whole Word run is unsupported")
    node.text = updated
    node.set(f"{{{XML}}}space", "preserve")
    clean = source.with_name("clean.docx")
    tracked = source.with_name("tracked.docx")
    files[D] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(clean, "x", ZIP_DEFLATED) as package:
        for name, content in files.items():
            package.writestr(name, content)
    redline_word(source, clean, tracked)
    # Reject a diff that aligns repeated words outside the selected range.
    with ZipFile(tracked) as package:
        tree = etree.fromstring(package.read(D))
    paragraph = tree.find(w("body")).findall(".//" + w("p"))[index]
    cursor = 0
    for child in paragraph:
        if child.tag == w("ins"):
            if not offset <= cursor <= offset + len(old):
                raise ValueError("Word insertion aligned outside the selection")
        elif child.tag == w("del"):
            stop = cursor + sum(len(t.text or "") for t in child.iter(w("delText")))
            if not offset <= cursor < stop <= offset + len(old):
                raise ValueError("Word deletion aligned outside the selection")
            cursor = stop
        else:
            cursor += sum(len(t.text or "") for t in child.iter(w("t")))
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
    """Inventory, check a quote or prepare a scoped working draft. No retained files."""
    fmt, raw = _upload(payload)
    quote, locator = payload.get("quote", ""), payload.get("locator", "")
    edit = "replacement" in payload
    new = payload.get("replacement", "")
    if ("quote" in payload or locator or edit) and (not quote.strip() or len(quote) > MAX_QUOTE_LENGTH):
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
        state, matches = _evidence(units, quote, locator) if quote else ("not_requested", [])
        if state in ("missing", "ambiguous"):
            blockers.append("quote_" + state)
        if (edit or "sha256" in payload) and payload.get("sha256") != digest:
            blockers.append("source_hash_missing_or_stale")
        if edit and state != "matched_exact":
            blockers.append("exact_quote_required")
        if edit and fmt == "pdf":
            blockers.append("pdf_read_only")
        result = {**DRAFT_FLAGS, "name": payload["name"], "sha256": digest, "format": fmt, "units": units,
                  "quote_status": state, "matches": matches, "blockers": blockers, "note": note,
                  "status": "blocked" if blockers else "ok"}
        if edit and not blockers:
            index = next(i for i, unit in enumerate(units) if unit["locator"] == matches[0])
            offset = lines[index].index(quote)
            old_line = lines[index]
            new_line = old_line.replace(quote, new, 1)
            if fmt == "txt":
                pos = sum(map(len, text.splitlines(keepends=True)[:index])) + offset
                revised = text[:pos] + new + text[pos + len(quote):]
                clean = revised.encode()
            else:
                clean, tracked = _edited_word(source, parsed, index, offset, quote, new)
                result["redline"] = b64encode(tracked).decode()
                text = "\n".join(lines)
                lines[index] = new_line
                revised = "\n".join(lines)
            result["clean"] = b64encode(clean).decode()
            result["clean_sha256"] = sha256(clean).hexdigest()
            # A whole-document sequence matcher can align a repeated line with
            # its neighbour. Pin the comparison to the verified unit instead.
            comparison = compare_texts(old_line, new_line)
            comparison.update(version_a_sha256=sha256(text.encode()).hexdigest(),
                              version_b_sha256=sha256(revised.encode()).hexdigest(),
                              a_line_count=len(lines), b_line_count=len(lines),
                              changes=[{"op": "replace", "version_a_lines": [index + 1, index + 1],
                                        "version_b_lines": [index + 1, index + 1],
                                        "removed": [old_line], "added": [new_line]}])
            result["comparison"] = comparison
        return result
