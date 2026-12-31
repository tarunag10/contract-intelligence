"""Generate a local synthetic training ZIP with clean copies, redlines and separate reviewer notes."""
from __future__ import annotations

import argparse
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contract_intelligence.agreement import compile_pack


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")


def build(destination: Path) -> None:
    files = {"README.txt": (
        "Fictional training materials for professional review only. No signature, approval or legal clearance.\n"
        "Each folder contains two alternative drafts and the tracked comparison. The second version changes "
        "the first negotiating choice only. Neither version is an agreed position. Review the evidence and "
        "inspect both revision outcomes in Word. Keep the internal folder private.\n"
    ).encode()}
    catalogue = compile_pack({"action": "catalogue"})["forms"]
    if len(catalogue) != 10:
        raise ValueError("Check catalogue before publication")
    for form in catalogue:
        original = form["example"]
        first = form["options"][0]
        alternate = dict(original, variants={**original["variants"], first["id"]: first["choices"][1]})
        initial = compile_pack(original)
        request = dict(action="compare", original=original, original_sha256=initial["sha256"], draft=alternate)
        report = compile_pack(request)
        if report["blockers"] or report["word_check"]["status"] != "ok":
            raise ValueError("Comparison blocked")
        folder = form["id"] + "/"
        for label, data in report.pop("files").items():
            raw = b64decode(data, validate=True)
            if sha256(raw).hexdigest() != report["file_sha256"][label]:
                raise ValueError("File digest mismatch")
            files[folder + label + ".docx"] = raw
        files[folder + "internal/compare.json"] = _json(request)
        files[folder + "internal/report.json"] = _json(report)
        files[folder + "internal/original.json"] = _json(original)
        files[folder + "internal/alternate.json"] = _json(alternate)
    files["manifest.json"] = _json({name: sha256(data).hexdigest() for name, data in files.items()})
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name, body in sorted(files.items()):
            archive.writestr(name, body)
    with ZipFile(buffer) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive integrity check failed")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(buffer.getvalue())
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    try:
        build(parser.parse_args().destination)
    except (ValueError, ImportError, OSError) as exc:
        parser.exit(1, f"Examples withheld: {exc}\n")
