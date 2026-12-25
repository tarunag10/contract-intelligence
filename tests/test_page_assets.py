"""Validate the embedded browser assets served by the local workspace."""
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from contract_intelligence import counsel_page, lifecycle_page, studio_page, workspace_page


class _HtmlAudit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.scripts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "script" and "src" in values:
            self.scripts.append(values["src"])
        if tag == "link" and "href" in values:
            self.links.append(values["href"])


class PageAssetTests(unittest.TestCase):
    def test_embedded_scripts_parse(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("node unavailable")
        blocks = {
            "workspace_page.JS": workspace_page.JS,
            "studio_page.JS": studio_page.JS,
            "counsel_page.JS": counsel_page.JS,
            "lifecycle_page.JS": lifecycle_page.JS,
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, source in blocks.items():
                with self.subTest(block=name):
                    self.assertTrue(source.strip())
                    self.assertIn("'use strict'", source)
                    path = Path(tmp) / (name.split(".")[0] + ".js")
                    path.write_text(source, encoding="utf-8")
                    result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_html_has_no_duplicate_ids_and_assets_exist(self):
        audit = _HtmlAudit()
        audit.feed(workspace_page.HTML)
        self.assertTrue(audit.ids)
        self.assertEqual(len(audit.ids), len(set(audit.ids)), "duplicate HTML element ids")
        for reference in (*audit.scripts, *audit.links):
            with self.subTest(reference=reference):
                self.assertIn(reference, workspace_page.ASSETS)
        for name, (mime, body) in workspace_page.ASSETS.items():
            with self.subTest(asset=name):
                self.assertTrue(mime)
                self.assertTrue(body)

    def test_script_button_targets_exist_in_html(self):
        audit = _HtmlAudit()
        audit.feed(workspace_page.HTML)
        html_ids = set(audit.ids)
        for source in (workspace_page.JS, studio_page.JS, counsel_page.JS, lifecycle_page.JS):
            for identifier in _dollar_ids(source):
                with self.subTest(identifier=identifier):
                    self.assertIn(identifier, html_ids)


def _dollar_ids(source):
    # Collect literal $('id') lookups; concatenated or dynamic expressions are ignored.
    from re import findall
    return set(findall(r"\$\('([A-Za-z0-9_-]+)'\)", source))


if __name__ == "__main__":
    unittest.main()
