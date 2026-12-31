"""Private M01 round exports from plain-text drafts. Never edit uploaded DOCX files."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

_DOCUMENTS = ("MSA", "SLA")


def _write_draft(path: Path, text: str) -> None:
    from docx import Document  # type: ignore

    if not isinstance(text, str) or not text.strip() or len(text) > 100_000:
        raise ValueError("Expected nonblank draft text of at most 100,000 characters")
    lines = text.split("\n")
    if len(lines) > 1000 or any(len(line) > 4000 or not line.isprintable() for line in lines):
        raise ValueError("Expected at most 1,000 LF-separated lines of up to 4,000 printable characters")
    doc = Document()
    props = doc.core_properties
    props.author = props.last_modified_by = "Contract Intelligence"
    props.comments = props.title = props.subject = props.keywords = ""
    for index, line in enumerate(lines):
        doc.add_paragraph(line, style="Title" if index == 0 else "Normal")
    with path.open("xb") as stream:
        doc.save(stream)
    path.chmod(0o600)


def export_round_word(root: Path, versions: dict[str, dict[str, str]]) -> list[str]:
    """Publish one new word/ directory after every requested comparison succeeds."""
    from .word_redline import redline_word

    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected a private output directory without symlinks")
    target = root / "word"
    if target.is_symlink() or target.exists():
        raise FileExistsError("Word export destination already exists")
    if not isinstance(versions, dict) or set(versions) not in (
        {"v1", "v2", "v3"}, {"v1", "v2", "v3", "v4"}
    ):
        raise ValueError("Expected v1, v2, v3 and optional v4")
    comparisons = [("v1", "v3"), ("v2", "v3")]
    if "v4" in versions:
        comparisons.append(("v3", "v4"))
    with TemporaryDirectory(dir=root) as directory:
        stage = Path(directory)
        outputs = stage / "outputs"
        outputs.mkdir(mode=0o700)
        drafts: dict[tuple[str, str], Path] = {}
        for version, pack in versions.items():
            if not isinstance(pack, dict) or not all(name in pack for name in _DOCUMENTS):
                raise ValueError("Expected MSA and SLA in every round")
            for name in _DOCUMENTS:
                path = (outputs if version == "v4" else stage) / f"{name}-{version}.docx"
                _write_draft(path, pack[name])
                drafts[version, name] = path
        for left, right in comparisons:
            for name in _DOCUMENTS:
                if versions[left][name] != versions[right][name]:
                    redline_word(drafts[left, name], drafts[right, name],
                                 outputs / f"{name}-{left}-{right}.docx")
        paths = sorted(f"word/{path.name}" for path in outputs.iterdir())
        if paths:
            outputs.rename(target)
        return paths
