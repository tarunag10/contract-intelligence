"""Project tracked text independently of the Word comparison implementation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from contract_intelligence.round_word import export_round_word

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def projected_text(root, accepted):
    skip = W + ("del" if accepted else "ins")
    lines = []
    for paragraph in root.iter(W + "p"):
        lines.append("".join(node.text or "" for child in paragraph if child.tag != skip
                             for node in child.iter() if node.tag in (W + "t", W + "delText")))
    return "\n".join(lines)


class RoundWordTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        original = {"MSA": "MSA\n8.1 Fees paid.", "SLA": "SLA\n2.2 Other remedies apply.",
                    "NDA": "Internal sentinel"}
        self.versions = {
            "v1": original,
            "v2": dict(original, MSA="MSA\n8.1 Fees paid or £60,000."),
            "v3": dict(original, SLA="SLA\n2.2 Credits are exclusive."),
        }

    def test_rounds_and_clean_drafts(self):
        self.versions["v4"] = dict(self.versions["v3"], SLA="SLA\n2.2 Other remedies remain available.")
        expected = {
            "word/MSA-v2-v3.docx": ("MSA", "v2", "v3"),
            "word/SLA-v1-v3.docx": ("SLA", "v1", "v3"),
            "word/SLA-v2-v3.docx": ("SLA", "v2", "v3"),
            "word/SLA-v3-v4.docx": ("SLA", "v3", "v4"),
            "word/MSA-v4.docx": ("MSA", "v4", "v4"),
            "word/SLA-v4.docx": ("SLA", "v4", "v4"),
        }
        self.assertEqual(export_round_word(self.root, self.versions), sorted(expected))
        self.assertEqual(list(self.root.iterdir()), [self.root / "word"])
        self.assertEqual({p.name for p in (self.root / "word").iterdir()}, {Path(k).name for k in expected})
        for path, (name, left, right) in expected.items():
            with self.subTest(file=path), ZipFile(self.root / path) as archive:
                self.assertEqual((self.root / path).stat().st_mode & 0o777, 0o600)
                document = ET.fromstring(archive.read("word/document.xml"))
                self.assertEqual(projected_text(document, False), self.versions[left][name])
                self.assertEqual(projected_text(document, True), self.versions[right][name])
                revisions = [n for n in document.iter() if n.tag in (W + "ins", W + "del")]
                self.assertEqual(bool(revisions), left != right)
                for node in revisions:
                    self.assertEqual(node.get(W + "author"), "Contract Intelligence")
                props = ET.fromstring(archive.read("docProps/core.xml"))
                self.assertEqual(props.findtext("{*}creator"), "Contract Intelligence")
                self.assertEqual(props.findtext("{*}lastModifiedBy"), "Contract Intelligence")
                for part in archive.namelist():
                    self.assertNotIn(b"Internal sentinel", archive.read(part))

    def test_unresolved_round_has_no_clean_exports_or_overwrite(self):
        paths = export_round_word(self.root, self.versions)
        self.assertEqual(sorted(paths), ["word/MSA-v2-v3.docx", "word/SLA-v1-v3.docx", "word/SLA-v2-v3.docx"])
        with self.assertRaises(FileExistsError):
            export_round_word(self.root, self.versions)

    def test_unsupported_final_round_preserves_siblings_without_partial_exports(self):
        sibling = self.root / "review.json"
        sibling.write_text("untouched")
        self.versions["v4"] = dict(self.versions["v3"], SLA="SLA\n2.2 Changed.\n2.3 Added.")
        with self.assertRaisesRegex(ValueError, "structure"):
            export_round_word(self.root, self.versions)
        self.assertEqual(list(self.root.iterdir()), [sibling])
        self.assertEqual(sibling.read_text(), "untouched")

    def test_no_changes_and_bad_inputs(self):
        same = {v: self.versions["v1"] for v in self.versions}
        self.assertEqual(export_round_word(self.root, same), [])
        for invalid in ({"v1": {}}, dict(same, v3={}), dict(same, v4={"MSA": "x", "SLA": "a\tb"})):
            with self.assertRaises(ValueError):
                export_round_word(self.root, invalid)
        self.assertEqual(list(self.root.iterdir()), [])
