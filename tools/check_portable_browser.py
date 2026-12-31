"""Optional offline browser parity check. Install Playwright and Chromium first."""
from pathlib import Path
import argparse
from copy import deepcopy
from itertools import product
import json
from tempfile import TemporaryDirectory
from io import BytesIO
import sys
from unicodedata import normalize

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from contract_intelligence.template_compiler import studio
from contract_intelligence.agreement import compile_pack


def agreement_matrix():
    """Compare all registered elections for both parties, and independent boundary fixtures."""
    forms = compile_pack({"action": "catalogue"})["forms"]
    valid = [dict(f["example"], role=role, variants=dict(zip((o["id"] for o in f["options"]), elections, strict=True)))
             for f in forms for role in f["roles"] for elections in product(*(o["choices"] for o in f["options"]))]
    cases = json.loads((ROOT / "tests/fixtures/portable_agreement_validation.json").read_text(encoding="utf-8"))
    boundaries = []
    for case in cases:
        req = compile_pack({"action": "example", "form_id": case["form_id"]})
        req["answers"].update(case["answers"])
        report = compile_pack(req)
        assert (report["status"] == "draft") == case["valid"], case
        if "message" in case:
            assert any(case["message"] in issue for issue in report["blockers"]), case
        boundaries.append(req)
    invalid = []
    for f in forms:
        for key in ("answers", "variants"):
            for field in f["example"][key]:
                req = deepcopy(f["example"])
                del req[key][field]
                invalid.append(req)
        for patch in ({"party_b": f["example"]["answers"]["party_a"]}, {"law": "TBD"},
                      {"start_date": "2027-02-29"}, {"end_date": "2026-12-31"},
                      {"address_a": "line\nbreak"}, {"address_a": "x" * 501},
                      {"address_a": "[draft]"}, {"party_a": "  A"},
                      {"start_date": "0000-01-01"}):
            req = deepcopy(f["example"])
            req["answers"].update(patch)
            invalid.append(req)
        for field in f["fields"]:
            if field["type"] == "integer":
                for value in (0, -1, 1.5, True, "1", 10**12 + 1):
                    req = deepcopy(f["example"])
                    req["answers"][field["id"]] = value
                    invalid.append(req)
        req = deepcopy(f["example"])
        req["variants"][f["options"][0]["id"]] = "unsupported"
        invalid.append(req)
    return valid, boundaries, invalid


def report_projection(report):
    """No claim about Python hashes, request hashing or Word/OOXML verification."""
    return {k: v for k, v in report.items() if k not in ("sha256", "request_sha256")}


def check_agreements(tab, app):
    valid, boundaries, invalid = agreement_matrix()
    tab.click("#agreement")
    requests = valid + boundaries + invalid
    results = tab.evaluate("(requests)=>requests.map(compileAgreement)", requests)
    for req, actual in zip(requests, results, strict=True):
        assert actual == report_projection(compile_pack(req)), (req, actual)
    # Exercise the actual UI for every valid role/election combination.
    previous = None
    for req in valid:
        if previous != req["form_id"]:
            tab.get_by_label("Choose an agreement").select_option(req["form_id"])
            previous = req["form_id"]
        target = compile_pack(req)
        tab.evaluate("""req=>{
            const role=document.querySelector('#agreement-role');role.value=req.role;
            for(const [key,value] of Object.entries(req.variants))
                document.querySelector('[data-option="'+key+'"]').value=value;
            role.dispatchEvent(new Event('input',{bubbles:true}))
        }""", req)
        assert tab.locator("#agreement-paper").text_content() == target["text"], req
        assert tab.locator("#agreement-review").locator("h2").text_content().endswith(req["role"])
        for note in target["negotiation"]:
            assert note["position"] in tab.locator("#agreement-review").text_content()
            assert note["counterparty"] in tab.locator("#agreement-review").text_content()
        assert tab.get_by_role("button", name="Download agreement text").is_enabled()
        assert tab.evaluate("document.documentElement.scrollWidth") == 360
    # Complete local downloads/reopens on each form; compare exported requests with Python.
    for f in compile_pack({"action": "catalogue"})["forms"]:
        tab.get_by_label("Choose an agreement").select_option(f["id"])
        tab.get_by_role("button", name="Reset fictional example").click()
        target = compile_pack(f["example"])
        with tab.expect_download() as dl:
            tab.get_by_role("button", name="Download agreement text").click()
        assert dl.value.path().read_text(encoding="utf-8") == target["text"]
        with tab.expect_download() as dl:
            tab.get_by_role("button", name="Save agreement request").click()
        raw = dl.value.path().read_bytes()
        assert json.loads(raw) == f["example"]
        with tab.expect_download() as dl:
            tab.get_by_role("button", name="Download printable HTML").click()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.html"
            path.write_bytes(dl.value.path().read_bytes())
            exported = app.new_page(offline=True)
            requests = []
            exported.on("request", lambda req, urls=requests: urls.append(req.url))
            exported.goto(path.as_uri())
            assert exported.locator("main").text_content() == target["text"]
            assert exported.locator("script").count() == 0
            assert exported.locator(".schedule").count() == sum(s["kind"] == "schedule" for s in target["sections"])
            assert exported.locator(".signature").count() == 2
            pdf = exported.pdf(prefer_css_page_size=True)
            assert pdf.startswith(b"%PDF-")
            try:
                from pypdf import PdfReader
            except ImportError:
                pass  # Optional: PDF extraction is not needed to run the browser rehearsal.
            else:
                reader = PdfReader(BytesIO(pdf))
                visible = normalize("NFKC", " ".join(" ".join(page.extract_text().split()) for page in reader.pages))
                for section in target["sections"]:
                    assert normalize("NFKC", section["heading"]) in visible, section["id"]
                assert len(reader.pages) >= sum(s["kind"] == "schedule" for s in target["sections"])

            assert all(url.startswith("file:") for url in requests)
            exported.close()
        with tab.expect_download() as dl:
            tab.get_by_role("button", name="Download internal review notes").click()
        notes = dl.value.path().read_text(encoding="utf-8")
        for note in target["negotiation"]:
            assert note["position"] in notes and note["counterparty"] in notes
        tab.emulate_media(media="print")
        assert not tab.locator("#agreement-review").is_visible()
        assert tab.locator("#agreement-paper").is_visible()
        tab.emulate_media(media="screen")
        # Reopen a request after changing an answer. Import is compare-before-load.
        field = tab.locator('[data-field="party_a"]')
        field.fill("Another Fictional Ltd")
        assert "Another Fictional Ltd" in tab.locator("#agreement-paper").text_content()
        box = tab.get_by_text("Reopen an agreement request")
        box.click()
        upload = tab.get_by_label("Saved agreement request")
        upload.set_input_files({"name": "sample.json", "mimeType": "application/json", "buffer": raw})
        tab.get_by_text("1 difference", exact=True).wait_for()
        assert "Another Fictional Ltd" in tab.locator("#agreement-paper").text_content()
        tab.get_by_role("button", name="Load agreement answers").click()
        assert tab.locator("#agreement-paper").text_content() == target["text"]
        field = tab.locator('[data-field="party_a"]')
        field.fill("")
        assert not tab.locator("#agreement-paper").text_content()
        for name in ("Download agreement text", "Save agreement request", "Download printable HTML", "Print / PDF", "Download internal review notes"):
            assert not tab.get_by_role("button", name=name, exact=True).is_enabled()
        tab.get_by_role("button", name="Reset fictional example").click()
    # Security and compatibility: noncanonical Python JSON, duplicate keys, unknown and blocked requests.
    tab.get_by_label("Choose an agreement").select_option("PRE-01")
    f = compile_pack({"action": "example", "form_id": "PRE-01"})
    f["role"] = "Party B"
    f["variants"]["exposure"] = "uncapped"
    f["answers"]["address_a"] = "<img src=x onerror=alert(1)> & café"
    tab.get_by_text("Reopen an agreement request").click()
    upload = tab.get_by_label("Saved agreement request")
    for raw in (b'{"action":"draft","action":"draft"}',
                json.dumps(dict(f, role="unknown")).encode(),
                json.dumps(dict(f, answers=dict(f["answers"], cap=0))).encode(),
                json.dumps(dict(f, answers=dict(f["answers"], extra="x"))).encode(),
                b"x" * 65537, b"\xff"):
        upload.set_input_files({"name": "bad.json", "mimeType": "application/json", "buffer": raw})
        tab.get_by_text("Cannot read this agreement request", exact=False).wait_for()
    # Duplicate complete key, including escaped key spelling.
    raw = json.dumps(f).replace('"role":', '"role":"Party A","r\\u006fle":', 1).encode()
    upload.set_input_files({"name": "duplicate.json", "mimeType": "application/json", "buffer": raw})
    tab.get_by_text("Cannot read this agreement request", exact=False).wait_for()
    upload.set_input_files({"name": "python.json", "mimeType": "application/json", "buffer": json.dumps(f).encode()})
    tab.get_by_text("3 differences", exact=True).wait_for()
    # Changing the form between comparison and load must invalidate the comparison.
    tab.locator('[data-field="party_a"]').fill("Changed after comparison")
    tab.get_by_role("button", name="Load agreement answers").click()
    tab.get_by_text("Your answers changed", exact=False).wait_for()
    upload.set_input_files({"name": "python.json", "mimeType": "application/json", "buffer": json.dumps(f).encode()})
    tab.get_by_role("button", name="Load agreement answers").click()
    assert tab.locator("#agreement-paper").text_content() == compile_pack(f)["text"]
    assert tab.locator("img").count() == 0
    with tab.expect_download() as dl:
        tab.get_by_role("button", name="Download printable HTML").click()
    assert b"&lt;img" in dl.value.path().read_bytes()
    tab.get_by_role("button", name="Start empty questionnaire").click()
    assert not tab.get_by_role("button", name="Save agreement request").is_enabled()
    assert tab.locator("#agreement-paper").text_content() == ""
    tab.get_by_role("button", name="Reset fictional example").click()
    # Saved requests can switch agreement types only after explicit confirmation.
    cross = compile_pack({"action": "example", "form_id": "TEC-01"})
    cross["variants"]["metric"] = "concurrent"
    tab.get_by_text("Reopen an agreement request").click()
    tab.get_by_label("Saved agreement request").set_input_files(
        {"name": "other-agreement.json", "mimeType": "application/json", "buffer": json.dumps(cross).encode()})
    tab.get_by_text("1 difference", exact=True).wait_for()
    assert tab.get_by_label("Choose an agreement").input_value() == "PRE-01"
    tab.get_by_role("button", name="Load agreement answers").click()
    assert tab.get_by_label("Choose an agreement").input_value() == "TEC-01"
    assert tab.locator("#agreement-paper").text_content() == compile_pack(cross)["text"]
    print(f"Verified {len(valid)} agreement UI and compiler outputs (both roles), {len(boundaries)} boundary cases, "
          f"{len(invalid)} invalid requests, all ten text/JSON/HTML/PDF print outputs, separate notes and reopens offline")


def check(html: Path, browser: str | None) -> None:
    errors = []
    with sync_playwright() as driver:
        app = driver.chromium.launch(executable_path=browser, args=["--disable-gpu"])
        tab = app.new_page(viewport={"width": 360, "height": 800}, offline=True)
        tab.set_default_timeout(3500)
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.on("request", lambda req: errors.append(req.url) if not req.url.startswith(("file:", "blob:")) else None)
        tab.goto(html.resolve().as_uri())
        forms = studio({"action": "catalogue"})["forms"]
        for n, form in enumerate(forms):
            tab.get_by_label("Choose a form").select_option(str(n))
            for role in ("balanced", "supplier", "customer"):
                if role != "balanced":
                    tab.locator("details select").evaluate_all(
                        "(inputs,v)=>inputs.forEach(i=>{i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))})", role)
                target = studio({"action": "render", "form_id": form["id"], "answers": form["example"],
                                 "variants": {k: role for k in form["clauses"]}})
                assert tab.locator("#paper").text_content() == target["text"], (form["id"], role)
            assert tab.evaluate("document.documentElement.scrollWidth") == 360
        tab.get_by_label("Choose a form").select_option("0")
        tab.get_by_label("Customer legal name").fill("")
        save = tab.get_by_role("button", name="Download draft")
        assert not save.is_enabled()
        tab.get_by_label("Customer legal name").fill("Fictional Co")
        with tab.expect_download() as download:
            save.click()
        assert "Fictional Co" in download.value.path().read_text()
        with tab.expect_download() as saved:
            tab.get_by_role("button", name="Save studio request").click()
        data = saved.value.path().read_bytes()
        target_text = tab.locator("#paper").text_content()
        tab.get_by_label("Customer legal name").fill("A second example")
        tab.get_by_text("Reopen a saved request").click()
        upload = tab.get_by_label("Saved studio request")
        upload.set_input_files({"name": "bad.json", "mimeType": "application/json", "buffer": b'{"action":"render"}'})
        tab.get_by_text("Cannot read this request", exact=False).wait_for()
        upload.set_input_files({"name": "ok.json", "mimeType": "application/json", "buffer": data})
        tab.get_by_text("1 difference").wait_for()
        tab.get_by_role("button", name="Load these answers").click()
        assert tab.locator("#paper").text_content() == target_text
        tab.click("#compare")
        assert tab.locator("option").count() == 45
        tab.click("#research")
        assert tab.locator("option").count() == 19
        tab.click("#edit")
        assert tab.locator("ins").text_content() == "45 days"
        tab.get_by_label("Original wording").fill("30 days or 30 days")
        assert tab.locator("ins").count() == 0
        check_agreements(tab, app)
        assert not errors, errors
        app.close()
    print(f"Verified {len(forms) * 3} draft outputs, local download, invalid inputs, text ambiguity and catalogues offline")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="?", default=ROOT / "OPEN.html", type=Path)
    parser.add_argument("--browser")
    args = parser.parse_args()
    check(args.html, args.browser)
