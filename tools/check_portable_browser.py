"""Optional offline browser parity check. Install Playwright and Chromium first."""
from pathlib import Path
import argparse
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from contract_intelligence.template_compiler import studio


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
        assert not errors, errors
        app.close()
    print(f"Verified {len(forms) * 3} draft outputs, local download, invalid inputs, text ambiguity and catalogues offline")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", nargs="?", default=ROOT / "OPEN.html", type=Path)
    parser.add_argument("--browser")
    args = parser.parse_args()
    check(args.html, args.browser)
