"""Clean, single-story working copies and verified text-only change sets."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any


def _render(report, target):
    from docx import Document
    from docx.shared import Mm, Pt, RGBColor

    doc = Document()
    doc.core_properties.author = ""
    doc.core_properties.comments = ""
    doc.core_properties.title = report["title"]
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(23)
    section.top_margin = section.bottom_margin = Mm(22)
    for name, size, colour in (("Title", 24, "17344B"), ("Heading 1", 13, "135453"), ("Normal", 11, "202C35")):
        style = doc.styles[name]
        style.font.name = "Cambria"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(colour)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.13
    doc.add_paragraph(report["title"], "Title")
    for item in report["sections"]:
        heading = doc.add_paragraph(item["heading"], "Heading 1")
        heading.paragraph_format.keep_with_next = True
        if item["kind"] == "schedule":
            heading.paragraph_format.page_break_before = True
        for line in item["body"].splitlines():
            paragraph = doc.add_paragraph(line)
            paragraph.paragraph_format.widow_control = True
            if item["kind"] == "signature" and line.startswith("Signature"):
                paragraph.paragraph_format.keep_with_next = True
    doc.save(target)
    reopened = Document(target)
    if [p.text for p in reopened.paragraphs if p.text] != [x for x in report["text"].splitlines() if x]:
        raise ValueError("Word text mismatch")


def export(revised: dict[str, Any], original: dict[str, Any] | None) -> dict[str, Any]:
    from .word_redline import redline_word
    from .word_check import verify

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        clean = root / "clean.docx"
        _render(revised, clean)
        paths = {"clean": clean}
        if original:
            old, tracked = root / "original.docx", root / "tracked.docx"
            _render(original, old)
            redline_word(old, clean, tracked)
            paths.update(original=old, tracked=tracked)
        blobs = {k: p.read_bytes() for k, p in paths.items()}
        files = {k: b64encode(raw).decode("ascii") for k, raw in blobs.items()}
        check = verify(files) if original else None
        if check and check["status"] != "ok":
            raise ValueError("Word comparison withheld after verification failure")
        return dict(files=files, file_sha256={k: sha256(v).hexdigest() for k, v in blobs.items()},
                    word_check=check, desktop_word_verified=False)
