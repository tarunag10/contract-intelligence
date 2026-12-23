"""Produce only fictional Word controls for a separate desktop acceptance test."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

import docx
from lxml import etree

from contract_intelligence import word_check, word_redline
from tools import check_desktop_word


def _canonical(path: Path) -> None:
    # Fix container timestamps and the fictional revision clock only.
    with ZipFile(path) as archive:
        data = {name: archive.read(name) for name in archive.namelist()}
    if path.name == "tracked.docx":
        root = etree.fromstring(data[word_redline.D])
        for tag in ("ins", "del"):
            for node in root.iter(word_redline.w(tag)):
                node.set(word_redline.w("date"), "2025-01-01T12:00:00Z")
        data[word_redline.D] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(path, "w") as archive:
        for name in sorted(data):
            info = ZipInfo(name)
            info.create_system = 3
            archive.writestr(info, data[name], compress_type=ZIP_DEFLATED)


def _structural_check(folder: Path, source: Path) -> str:
    malformed = folder / "extra-row.docx"
    output = folder / "forbidden.docx"
    doc = docx.Document(source)
    doc.tables[0].add_row().cells[0].text = "Unagreed term"
    doc.save(malformed)
    try:
        word_redline.redline_word(source, malformed, output)
    except ValueError as error:
        if str(error) != "different paragraph structure is unsupported" or output.exists():
            raise RuntimeError("Structural refusal was ambiguous or left output") from error
    else:
        raise RuntimeError("Unsupported table row accepted")
    malformed.unlink()
    return "extra_row_refused_without_output"


def generate(folder: Path) -> dict:
    folder.mkdir(mode=0o700)
    try:
        files = check_desktop_word._fixtures(folder)
        for file in files.values():
            _canonical(file)
        check = word_check.verify({
            ("clean" if name == "revised" else name): b64encode(file.read_bytes()).decode("ascii")
            for name, file in files.items()
        })
        if check["status"] != "ok" or check["changed_paragraphs"] != [1, 5]:
            raise RuntimeError("Incorrect synthetic Word projections or target locations")
        return {
            "status": "fixtures_only", "structural_check": _structural_check(folder, files["original"]),
            "python": platform.python_version(), "python_docx": docx.__version__, "lxml": etree.__version__,
            "files": {name: sha256(path.read_bytes()).hexdigest() for name, path in files.items()},
            "code": {path.name: sha256(path.read_bytes()).hexdigest() for path in (
                Path(__file__), Path(check_desktop_word.__file__), Path(word_check.__file__),
                Path(word_redline.__file__), Path(__file__).with_name("check_native_word.ps1"))},
        }
    except BaseException:
        shutil.rmtree(folder)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    print(json.dumps(generate(parser.parse_args().new_directory), sort_keys=True))
