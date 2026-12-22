"""Document extraction candidates. Extraction is not authentication."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

MAX_EXTRACT_BYTES = 25 * 1024 * 1024
MAX_TEXT_CHARS = 1_000_000


def extract_document(path: str | Path, *, ocr: bool = False, document_id: str | None = None) -> dict[str, Any]:
    """Return extraction candidates from a text, PDF or DOCX file.

    Signatures, authority, completeness and execution status are not verified.
    """
    source = Path(path)
    if not source.is_file():
        raise ValueError(f"input file does not exist: {source}")
    size = source.stat().st_size
    if size > MAX_EXTRACT_BYTES:
        raise ValueError(f"input exceeds the {MAX_EXTRACT_BYTES} byte extraction limit")
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    suffix = source.suffix.lower()
    if ocr and suffix != ".pdf":
        raise ValueError("--ocr is supported only for PDF input; refusing to silently skip OCR")
    doc_id = document_id or source.stem
    base: dict[str, Any] = {
        "document_id": doc_id,
        "source_file": source.name,
        "sha256": digest,
        "byte_size": size,
        "extraction_status": "candidates_unverified",
        "does_not_authenticate": True,
        "note": "Extraction returns candidates only. It does not authenticate signatures, authority, completeness or execution.",
        "human_review_required": True,
    }
    if suffix == ".pdf":
        from .pdf_ingest import extract_pdf

        report = extract_pdf(source, doc_id)
        base.update(
            {
                "format": "pdf",
                "extraction_status": report.get("status", "candidates_unverified"),
                "page_count": report.get("page_count"),
                "pages": report.get("pages", []),
                "ocr_used": False,
            }
        )
        if ocr:
            from .ocr import ocr_pdf
            import tempfile

            pages = report.get("pages", [])
            page_count = report.get("page_count") or len(pages)
            if not isinstance(page_count, int) or page_count < 1:
                raise ValueError("cannot determine PDF page count for OCR")
            with tempfile.TemporaryDirectory(prefix="contract-intel-ocr-") as scratch:
                ocr_report = ocr_pdf(source, doc_id, Path(scratch), 1, page_count, "eng")
            base["ocr_used"] = True
            base["ocr_report"] = {
                "status": ocr_report.get("status", "ocr_text_unverified"),
                "pages": ocr_report.get("pages", []),
                "note": "OCR output is unverified and requires page-by-page human review.",
            }
        return base
    if suffix == ".docx":
        try:
            import docx  # type: ignore
        except ImportError as exc:
            raise ValueError("python-docx is not installed; DOCX extraction is unavailable") from exc
        document = docx.Document(str(source))
        paragraphs = [p.text for p in document.paragraphs]
        tables = []
        for table in document.tables:
            for row in table.rows:
                tables.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(paragraphs + tables)
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError("extracted text exceeds the bounded limit")
        return base | {
            "format": "docx",
            "paragraph_count": len(paragraphs),
            "table_row_count": len(tables),
            "text": text,
            "comments_checked": False,
            "tracked_changes_checked": False,
        }
    if suffix in (".txt", ".md", ".text", ".csv"):
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("text input is not valid UTF-8") from exc
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError("text exceeds the bounded limit")
        return base | {"format": "text", "text": text, "line_count": len(text.splitlines())}
    raise ValueError(f"unsupported file type for extraction: {suffix or '(none)'}")
