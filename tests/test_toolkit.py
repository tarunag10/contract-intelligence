import json
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from contract_intelligence.__main__ import make_redline, validate

ROOT = Path(__file__).resolve().parents[1]
class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.inside = False; self.tag = None; self.old = ''; self.new = ''
    def handle_starttag(self, tag, attrs):
        if tag == 'pre': self.inside = True
        elif self.inside and tag in ('ins', 'del'): self.tag = tag
    def handle_endtag(self, tag):
        if tag == 'pre': self.inside = False
        elif tag in ('ins', 'del'): self.tag = None
    def handle_data(self, data):
        if self.inside:
            if self.tag != 'ins': self.old += data
            if self.tag != 'del': self.new += data
class ToolkitTests(unittest.TestCase):
    def test_record_checks(self):
        record = json.loads((ROOT / 'examples/review.json').read_text())
        self.assertEqual(validate(record), [])
        record['issues'][0]['document_id'] = 'missing'; record['issues'][0]['risk'] = 'Critical'
        self.assertTrue(any('document_id' in e for e in validate(record)))
        self.assertTrue(any('risk' in e for e in validate(record)))
        self.assertTrue(validate({'documents': [None], 'issues': [None]}))
    def test_comparison_round_trip_and_escape(self):
        old = 'A <script>\nPrice 10 & 2\n'; new = 'A <script>\nPrice 20 & 2\nextra'
        result = make_redline(old, new); self.assertNotIn('<script>', result)
        p = TextParser(); p.feed(result)
        self.assertEqual(p.old, old); self.assertEqual(p.new, new)
    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            first = Path(d) / 'one.txt'; second = Path(d) / 'two.txt'
            first.write_text('original'); second.write_text('changed')
            p = subprocess.run([sys.executable, '-m', 'contract_intelligence', 'redline', str(first), str(second), str(first)], cwd=ROOT, capture_output=True)
            self.assertNotEqual(p.returncode, 0); self.assertEqual(first.read_text(), 'original')
    def test_packaging_references(self):
        for name in ('plugin.json', '.codex-plugin/plugin.json', '.claude-plugin/plugin.json'):
            json.loads((ROOT / name).read_text())
        for skill in (ROOT / 'skills').glob('*/SKILL.md'):
            text = skill.read_text(); self.assertTrue(text.startswith('---\nname: '))
            for link in re.findall(r'`(\.\./\.\./[^`]+)`', text):
                self.assertTrue((skill.parent / link).exists(), (skill, link))
if __name__ == '__main__': unittest.main()
