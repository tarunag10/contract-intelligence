"""Opt-in Windows Word round trip. This runner accepts no input files."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

BOUNDARY = (
    "Generated DOCX only. Main-story text, tables, primary header and footer, "
    "and selected direct formatting. No visual layout, arbitrary files or legal verification."
)


def _fixtures(folder: Path) -> dict[str, Path]:
    from docx import Document
    from contract_intelligence.word_redline import redline_word

    files = {name: folder / (name + ".docx") for name in ("original", "revised", "tracked")}
    for name, term, amount in (("original", "30", "100"), ("revised", "45", "250")):
        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "Synthetic service order"
        doc.sections[0].footer.paragraphs[0].text = "Fictional exercise"
        para = doc.add_paragraph()
        para.add_run("Café services").bold = True
        para.add_run(" cost £" + amount + ".")
        table = doc.add_table(rows=2, cols=2)
        table.style = "Table Grid"
        table.cell(0, 0).text = "Obligation"
        table.cell(0, 1).text = "Period"
        table.cell(1, 0).text = "Payment"
        value = table.cell(1, 1).paragraphs[0]
        value.add_run(term).bold = True
        value.add_run(" days").italic = True
        doc.add_paragraph().add_run("Independent period: 30 days.").underline = True
        doc.save(files[name])
    redline_word(files["original"], files["revised"], files["tracked"])
    return files


def _visible(region):
    mode = region.TextRetrievalMode
    mode.IncludeHiddenText = False
    mode.IncludeFieldCodes = False
    return region.Text


def _snapshot(doc):
    if doc.Revisions.Count:
        raise ValueError("Expected a document with no outstanding revisions")
    tables = []
    for n in range(1, doc.Tables.Count + 1):
        table = doc.Tables.Item(n)
        tables.append([[_visible(table.Cell(i, j).Range) for j in range(1, table.Columns.Count + 1)]
                       for i in range(1, table.Rows.Count + 1)])
    if len(tables) != 1 or len(tables[0]) != 2 or any(len(row) != 2 for row in tables[0]):
        raise ValueError("Unexpected table structure")
    section = doc.Sections.Item(1)
    payment = doc.Tables.Item(1).Cell(2, 2).Range
    # The controlled fixture uses two-digit periods and the same styled suffix.
    formatting = {
        "first_word_bold": doc.Content.Characters.Item(1).Font.Bold,
        "last_paragraph_underline": doc.Paragraphs.Last.Range.Characters.Item(1).Font.Underline,
        "period_bold": payment.Characters.Item(1).Font.Bold,
        "days_italic": payment.Characters.Item(4).Font.Italic,
    }
    return {"text": _visible(doc.Content), "tables": tables, "formatting": formatting,
            "header": _visible(section.Headers.Item(1).Range), "footer": _visible(section.Footers.Item(1).Range)}


def _compare(expected, observed):
    differences = [key for key in expected if expected[key] != observed.get(key)]
    if differences:
        raise ValueError("Word round trip mismatch in " + ", ".join(differences))


@contextmanager
def _open(app, path, *, writable=False):
    doc = app.Documents.OpenNoRepairDialog(
        FileName=str(path), ConfirmConversions=False, ReadOnly=not writable,
        AddToRecentFiles=False, Visible=False, OpenAndRepair=False, NoEncodingDialog=True,
    )
    try:
        yield doc
    finally:
        doc.Close(SaveChanges=0)


def _exercise(app, folder, files):
    results = []
    for action, baseline in (("accept", "revised"), ("reject", "original")):
        with _open(app, files[baseline]) as doc:
            expected = _snapshot(doc)
        working = folder / (action + ".docx")
        shutil.copyfile(files["tracked"], working)
        with _open(app, working, writable=True) as doc:
            count = doc.Revisions.Count
            if not count:
                raise ValueError("Word did not recognise tracked revisions")
            doc.TrackRevisions = False
            if action == "accept":
                doc.AcceptAllRevisions()
            else:
                doc.RejectAllRevisions()
            if doc.Revisions.Count:
                raise ValueError("Word retained revisions")
            doc.Save()
        with _open(app, working) as doc:
            _compare(expected, _snapshot(doc))
        results.append({"action": action, "baseline": baseline, "revision_count": count,
                        "saved_sha256": sha256(working.read_bytes()).hexdigest(), "result": "matched"})
    return results


def _run():
    import pythoncom
    from win32com.client import DispatchEx

    pythoncom.CoInitialize()
    try:
        with TemporaryDirectory(prefix="synthetic-word-") as directory:
            folder = Path(directory)
            files = _fixtures(folder)
            app = DispatchEx("Word.Application")
            try:
                app.AutomationSecurity = 3  # msoAutomationSecurityForceDisable
                if app.AutomationSecurity != 3:
                    raise RuntimeError("Word macro protection unavailable")
                app.Visible = False
                app.DisplayAlerts = 0
                info = {"word_version": str(app.Version), "word_build": str(app.Build),
                        "boundary": BOUNDARY, "fixture_sha256": {
                            key: sha256(path.read_bytes()).hexdigest() for key, path in files.items()}}
                print(json.dumps(info), flush=True)
                results = _exercise(app, folder, files)
            finally:
                app.Quit(SaveChanges=0)
    finally:
        pythoncom.CoUninitialize()
    print(json.dumps({"result": "matched", "checks": results}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--offline-desktop", action="store_true",
                        help="Confirm an isolated offline Windows desktop, local TEMP, and no enabled add-ins")
    args = parser.parse_args(argv)
    if not args.offline_desktop or os.name != "nt":
        parser.error("Requires Windows and explicit --offline-desktop confirmation")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        _run()
    except Exception as exc:
        print(json.dumps({"result": "failed", "error": type(exc).__name__,
                          "detail": str(exc) if isinstance(exc, ValueError) else "Word check did not finish",
                          "boundary": BOUNDARY}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
