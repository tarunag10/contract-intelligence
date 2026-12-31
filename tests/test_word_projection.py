"""Independent, fixture-only projection of both views of simple Word text revisions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from contract_intelligence.word_redline import redline_word


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
MAIN = "word/document.xml"


def parts(path):
    with ZipFile(path) as package:
        return {name: package.read(name) for name in package.namelist()}


def project(root, accept):
    """Keep ordered XML structure. Compare styled characters independent of run splits."""
    def visit(element):
        attrs = tuple(sorted(element.attrib.items()))
        if element.tag != W + "p":
            return element.tag, attrs, element.text, tuple(visit(child) for child in element)
        content = []
        for node in element:
            if node.tag == W + "pPr":
                content.append(visit(node))
                continue
            deleting = node.tag == W + "del"
            if deleting or node.tag == W + "ins":
                if deleting == accept:
                    continue
                runs = list(node)
            else:
                runs = [node]
            for run in runs:
                if run.tag != W + "r":
                    raise AssertionError("unexpected paragraph content")
                style = (tuple(sorted(run.attrib.items())), tuple(
                    visit(prop) for prop in run.findall(W + "rPr")
                ))
                for item in run:
                    if item.tag == W + "rPr":
                        continue
                    if item.tag != W + ("delText" if deleting else "t"):
                        raise AssertionError("incorrect revision text element")
                    text = item.text or ""
                    if text != text.strip() and item.get(SPACE) != "preserve":
                        raise AssertionError("unprotected edge whitespace")
                    content.extend((char, style) for char in text)
        return element.tag, attrs, tuple(content)

    return visit(root)


def table_document(days, split=False):
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "Synthetic services agreement"
    doc.sections[0].footer.paragraphs[0].text = "Schedule 1"
    doc.add_paragraph("Café — fees £100.  Due date below.")
    table = doc.add_table(rows=2, cols=2)
    table.style = "Table Grid"
    table.cell(0, 0).text = "Term"
    table.cell(0, 1).text = "Period"
    table.cell(1, 0).text = "Invoice"
    para = table.cell(1, 1).paragraphs[0]
    for value in list(days) if split else [days]:
        para.add_run(value).bold = True
    para.add_run(" days").italic = True
    doc.add_paragraph("Unrelated period: 30 days")
    return doc


class WordProjectionTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old, self.new, self.out = [
            Path(folder.name) / name for name in ("old.docx", "new.docx", "out.docx")
        ]

    def test_both_views_preserve_table_coordinates_styles_and_package(self):
        table_document("30").save(self.old)
        table_document("45", split=True).save(self.new)
        old, new = parts(self.old), parts(self.new)
        count = redline_word(self.old, self.new, self.out, author="Fixture Reviewer")
        result = parts(self.out)
        self.assertEqual(old, parts(self.old))
        self.assertEqual(new, parts(self.new))
        self.assertEqual(old.keys(), result.keys())
        for name in old.keys() - {MAIN}:
            self.assertEqual(old[name], result[name], name)
        root = ET.fromstring(result[MAIN])
        revisions = [node for node in root.iter() if node.tag in (W + "ins", W + "del")]
        self.assertEqual(count, len(revisions))
        self.assertEqual(count, len({int(node.attrib[W + "id"]) for node in revisions}))
        self.assertEqual({"Fixture Reviewer"}, {node.get(W + "author") for node in revisions})
        target = root.find(f".//{W}tbl/{W}tr[2]/{W}tc[2]/{W}p")
        self.assertEqual(revisions, [target.find(W + "del"), target.find(W + "ins")])
        accepted = project(ET.fromstring(new[MAIN]), True)
        rejected = project(ET.fromstring(old[MAIN]), False)
        self.assertEqual(accepted, project(root, True))
        self.assertEqual(rejected, project(root, False))
        # Removing the insertion's bold property leaves the text intact.
        # Only the accepted view should detect this mutation.
        revisions[1].find(W + "r").remove(revisions[1].find(".//" + W + "rPr"))
        self.assertNotEqual(accepted, project(root, True))
        self.assertEqual(rejected, project(root, False))

    def test_added_table_row_refused_before_any_output(self):
        table_document("30").save(self.old)
        edited = table_document("45")
        edited.tables[0].add_row()
        edited.save(self.new)
        with self.assertRaisesRegex(ValueError, "different paragraph structure"):
            redline_word(self.old, self.new, self.out)
        self.assertFalse(self.out.exists())

    def test_preexisting_table_revisions_on_both_sides_are_not_clean_inputs(self):
        for tag in ("cellIns", "cellDel", "cellMerge", "tblGridChange", "tblPrExChange"):
            with self.subTest(revision=tag):
                for days, path in (("30", self.old), ("45", self.new)):
                    doc = table_document(days)
                    marker = OxmlElement("w:" + tag)
                    marker.set(qn("w:id"), "0")
                    marker.set(qn("w:author"), "Earlier Reviewer")
                    table = doc.tables[0]
                    if tag == "tblGridChange":
                        marker.append(OxmlElement("w:tblGrid"))
                        table._tbl.tblGrid.append(marker)
                    elif tag == "tblPrExChange":
                        marker.append(OxmlElement("w:tblPrEx"))
                        exceptions = OxmlElement("w:tblPrEx")
                        exceptions.append(marker)
                        table.rows[1]._tr.insert(0, exceptions)
                    else:
                        table.cell(1, 1)._tc.get_or_add_tcPr().append(marker)
                    doc.save(path)
                with self.assertRaisesRegex(ValueError, "existing revisions"):
                    redline_word(self.old, self.new)
                with self.assertRaisesRegex(ValueError, "existing revisions"):
                    redline_word(self.old, self.new, self.out)
                self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
