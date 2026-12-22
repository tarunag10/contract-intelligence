"""Bounded Markdown-to-DOCX and template-fill utilities."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def _require_docx():
    try:
        import docx  # type: ignore
    except ImportError as exc:
        raise ValueError("python-docx is not installed; DOCX features are unavailable") from exc
    return docx


def _prepare_output(output: str | Path, inputs: list[Path]) -> Path:
    path = Path(output)
    resolved = path.resolve()
    for item in inputs:
        if resolved == item.resolve():
            raise ValueError("output must differ from all input files")
    if path.exists():
        raise FileExistsError(f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def markdown_to_docx(input_path: str | Path, output_path: str | Path) -> Path:
    docx = _require_docx()
    source = Path(input_path)
    if not source.is_file():
        raise ValueError("Markdown input does not exist")
    output = _prepare_output(output_path, [source])
    text = source.read_text(encoding="utf-8")
    document = docx.Document()
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if line.startswith("### "):
            document.add_heading(line[4:].strip(), level=3)
        elif line.startswith("## "):
            document.add_heading(line[3:].strip(), level=2)
        elif line.startswith("# "):
            document.add_heading(line[2:].strip(), level=1)
        elif line.lstrip().startswith(("- ", "* ")):
            document.add_paragraph(line.lstrip()[2:].strip(), style="List Bullet")
        else:
            document.add_paragraph(line)
    document.save(str(output))
    return output


def _replace_in_paragraph(paragraph: Any, values: dict[str, str]) -> int:
    original = paragraph.text
    if "{{" not in original:
        return 0
    replaced = PLACEHOLDER.sub(lambda m: values.get(m.group(1), m.group(0)), original)
    if replaced != original:
        # Rebuild the paragraph text; formatting is intentionally not preserved.
        if paragraph.runs:
            paragraph.runs[0].text = replaced
            for run in paragraph.runs[1:]:
                run.text = ""
        else:
            paragraph.text = replaced
    return len(PLACEHOLDER.findall(replaced))


def _iter_paragraphs(container: Any):
    for paragraph in container.paragraphs:
        yield paragraph
    for table in getattr(container, "tables", []):
        for row in table.rows:
            for cell in row.cells:
                yield from _iter_paragraphs(cell)


def fill_docx(template_path: str | Path, values_path: str | Path, output_path: str | Path) -> Path:
    docx = _require_docx()
    from .validation import load_json_file_strict

    template = Path(template_path)
    if not template.is_file():
        raise ValueError("DOCX template does not exist")
    data = load_json_file_strict(values_path)
    if not isinstance(data, dict):
        raise ValueError("values file must be a JSON object")
    values: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
            raise ValueError(f"invalid placeholder key: {key!r}")
        if isinstance(value, bool) or value is None:
            values[key] = str(value)
        elif isinstance(value, (str, int, float)):
            values[key] = str(value)
        else:
            raise ValueError(f"placeholder value for {key!r} must be a scalar")
    output = _prepare_output(output_path, [template, Path(values_path)])
    document = docx.Document(str(template))
    for paragraph in _iter_paragraphs(document):
        _replace_in_paragraph(paragraph, values)
    unresolved: set[str] = set()
    for paragraph in _iter_paragraphs(document):
        for match in PLACEHOLDER.finditer(paragraph.text):
            unresolved.add(match.group(1))
    if unresolved:
        raise ValueError("unresolved placeholders: " + ", ".join(sorted(unresolved)))
    document.save(str(output))
    return output
