"""Smoke-test a fresh standalone archive with Playwright and local Chromium.

Run python tools/check_workspace_browser.py [--browser /path/to/chromium].
Uses the shipped fictional examples and a disposable database. No other
installation of the repository, user token or existing workspace is used.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from playwright.sync_api import Page, expect, sync_playwright

from build_services_app import build


def evidence(page: Page, label: str = "Save evidence record") -> dict:
    with page.expect_download() as download:
        page.get_by_role("button", name=label, exact=True).click()
    return json.loads(download.value.path().read_bytes())


def exercise(page: Page) -> None:
    work = page.locator("#work")

    def click(label: str) -> None:
        work.get_by_role("button", name=label, exact=True).click()

    def visible(text: str) -> None:
        expect(work.get_by_text(text, exact=True)).to_be_visible()
        if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            raise AssertionError(f"Horizontal overflow at {text}")

    page.click("#counsel")
    for role in ("customer", "supplier"):
        if role == "supplier":
            work.get_by_label("Acting for").select_option(role)
            expect(work.get_by_text("Save internal draft")).to_be_hidden()
        click("Review documents")
        visible("Save internal draft")
        report = evidence(page)
        if report["commercial"]["role"] != role or "MSA:8.1" not in report["narrative"]:
            raise AssertionError(f"Wrong role or missing source in {role} review")

    page.click("#agreement")
    work.get_by_label("Instrument").select_option("TEC-01")
    click("Run check")
    visible("Save internal draft")
    click("Use this draft as baseline")
    work.get_by_label("Access measurement").select_option("concurrent")
    click("Run check")
    click("Prepare verified redline")
    visible("Download tracked Word file")
    comparison = evidence(page, "Save comparison evidence")
    if (not comparison["word_check"]["accepted_matches_clean"]
            or not comparison["word_check"]["rejected_matches_original"] or not comparison["changes"]):
        raise AssertionError("Failed agreement comparison")
    work.get_by_label("Severe outage credit percentage").fill("1")
    expect(work.get_by_text("Download tracked Word file")).to_be_hidden()
    click("Run check")
    expect(work).to_contain_text("severe outage credit")
    expect(work.get_by_text("Save internal draft")).to_have_count(0)
    page.click("#transaction")
    click("Run check")
    visible("Save internal draft")
    work.get_by_label("Payment structure").select_option("retention")
    expect(work.get_by_text("Save internal draft")).to_be_hidden()
    expect(work.get_by_label("Amount retained in whole GBP")).to_be_visible()
    work.get_by_label("Acting for").select_option("seller")
    click("Run check")
    result = evidence(page)
    if result["role"] != "seller" or result["status"] != "draft":
        raise AssertionError("Retention variant did not regenerate for the seller")
    click("Compare with reported execution")
    intake = json.loads(work.get_by_label("Editable example").input_value())
    if intake["baseline_sha256"] != result["sha256"] or intake["executed_text"] or intake["register_statement"]:
        raise AssertionError("Draft provenance lost or execution evidence invented")
    page.click("#intake")
    click("Run check")
    visible("Save replay input")
    page.click("#monitor")
    click("Run check")
    visible("Result · unchanged")
    editor = work.get_by_label("Editable example")
    batch = json.loads(editor.input_value())
    batch["as_of"] = "2028-01-01"
    editor.fill(json.dumps(batch))
    click("Run check")
    visible("Result · blocked")

    page.click("#bank")
    work.get_by_label("Filter by title, group or identifier").fill("CB-SOURCE-ESCROW")
    click("Review options")
    click("Compare with a document")
    work.get_by_label("Source file").set_input_files({
        "name": "test.txt", "mimeType": "text/plain", "buffer": b"1.1 Source code retained.\n1.2 Separate term."})
    click("Inspect document")
    work.get_by_label("Limit to one location").select_option("line 1")
    click("Stage clause at selected location")
    click("Preview replacement")
    with page.expect_download() as saved:
        click("Download clean copy")
    lines = saved.value.path().read_text().splitlines()
    if len(lines) != 2 or not lines[0].startswith("1.1 ") or lines[1] != "1.2 Separate term.":
        raise AssertionError("Exact clause scope mismatch")
    from io import BytesIO
    from docx import Document
    from zipfile import ZipFile
    doc = Document()
    doc.add_paragraph("1.1 Source code retained.")
    cell = doc.add_table(rows=1, cols=2).rows[0].cells
    cell[0].text = "1.1 Source code retained."
    cell[1].text = "Keep this cell."
    raw = BytesIO()
    doc.save(raw)
    work.get_by_label("Source file").set_input_files({
        "name": "table.docx", "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "buffer": raw.getvalue()})
    click("Inspect document")
    work.get_by_label("Limit to one location").select_option("paragraph 2")
    click("Stage clause at selected location")
    click("Preview replacement")
    with page.expect_download() as clean:
        click("Download clean copy")
    with page.expect_download() as tracked:
        click("Download tracked Word copy")
    revised = Document(clean.value.path())
    if (revised.paragraphs[0].text != "1.1 Source code retained." or revised.tables[0].cell(0, 1).text != "Keep this cell."
            or revised.tables[0].cell(0, 0).text != lines[0]):
        raise AssertionError("Table edit affected another location")
    with ZipFile(tracked.value.path()) as archive:
        xml = archive.read("word/document.xml")
        if b"<w:ins " not in xml or b"<w:del " not in xml:
            raise AssertionError("Native revision tags missing")
    page.click("#precedents")
    work.get_by_label("Instrument").select_option("PRE-01")
    click("Run check")
    visible("Save internal draft")
    page.click("#pageCheck")
    visible("Reconcile pages")
    click("Run check")
    visible("Result · blocked")
    ocr = evidence(page)
    if ocr["authoritative_text"] is not None or "negation_mismatch" not in ocr["pages"][1]["issues"]:
        raise AssertionError("Conflicting OCR must be flagged and withheld")

    page.click("#exposure")
    visible("Model exposure")
    click("Run check")
    visible("Result · ok")
    scenario = evidence(page)
    expected = {"covered_total": 60000, "nested_total": 30000, "excluded_total": 45000, "remaining": 0}
    if any(scenario[key] != value for key, value in expected.items()):
        raise AssertionError("Exposure allocation differs from the fictional baseline")

    page.click("#evaluate")
    click("Run 40 cases")
    visible("40 of 40 passed")
    results = evidence(page, "Save results")["results"]
    if len(results) != 40 or not all(case["passed"] for case in results):
        raise AssertionError("Downloaded results do not match the summary")

    page.click("#life")
    click("Preview assessment")
    visible("blocked · 2027-05-16")
    click("Save lifecycle matter")
    visible("Revision history · 1")
    page.click("#portfolio")
    visible("blocked · as of 2027-05-16")
    work.get_by_role("button", name=re.compile(r" · r1$")).click()
    work.get_by_text("Update evidence or assessment date", exact=True).click()
    work.get_by_label("Review as of").fill("2027-07-20")
    click("Save new revision")
    visible("Revision history · 2")
    visible("blocked · 2027-07-20")
    expect(work).to_contain_text("version mismatch")
    work.get_by_text("Revision history · 2", exact=True).click()
    work.get_by_role("button", name=re.compile(r"^r1 · ")).click()
    visible("Open latest revision")
    visible("blocked · 2027-05-16")
    expect(work.get_by_text("Save new revision")).to_have_count(0)


def check(browser: str | None) -> None:
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as driver:
        root = Path(tmp).resolve()
        archive = root / "workspace.pyz"
        build(archive)
        command = [sys.executable, "-I", str(archive), "app", "--data-dir", str(root / "workspace")]
        with subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, text=True) as server:
            try:
                url = server.stdout.readline().strip().removeprefix("Open ")
                token = server.stdout.readline().strip().removeprefix("Workspace token: ")
                if not re.fullmatch(r"http://127\.0\.0\.1:\d+/", url) or not token:
                    raise RuntimeError("Standalone application failed to start on loopback")
                app = driver.chromium.launch(executable_path=browser, args=["--disable-gpu"])
                errors = []
                page = app.new_page(viewport={"width": 360, "height": 780}, service_workers="block")
                page.set_default_timeout(6000)

                def restrict(route):
                    if route.request.url.startswith(url):
                        route.continue_()
                    else:
                        errors.append("Unexpected external request blocked")
                        route.abort()

                page.context.route("**/*", restrict)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("response", lambda r: errors.append(f"HTTP {r.status}") if r.status >= 400 else None)
                page.goto(url)
                page.fill("#token", token)
                page.press("#token", "Enter")
                expect(page.get_by_text("Create matter", exact=True)).to_be_visible()
                exercise(page)
                app.close()
                if errors:
                    raise AssertionError(errors)
                print(f"Chromium {app.version} passed commercial, drafting, scoped Word, OCR, exposure, evaluation and lifecycle checks.")
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Local Chromium executable (defaults to Playwright Chromium)")
    check(parser.parse_args().browser)
