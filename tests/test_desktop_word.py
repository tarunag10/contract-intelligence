"""Offline checks of the harness, without creating any Microsoft Word session."""
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from tools import check_desktop_word as harness


class DesktopHarnessTests(unittest.TestCase):
    def test_opt_in_and_no_document_arguments(self):
        with patch.object(harness, "_run") as run, redirect_stderr(StringIO()):
            for args in ([], ["--offline-desktop", "input.docx"], ["--offline"]):
                with self.assertRaises(SystemExit) as failure:
                    harness.main(args)
                self.assertEqual(failure.exception.code, 2)
            with patch.object(harness.os, "name", "posix"), self.assertRaises(SystemExit):
                harness.main(["--offline-desktop"])
            run.assert_not_called()

    def test_fixture_contains_real_insertions_and_deletions_in_body_and_table(self):
        with TemporaryDirectory() as folder:
            files = harness._fixtures(Path(folder))
            with ZipFile(files["tracked"]) as package:
                root = ET.fromstring(package.read("word/document.xml"))
                for path in (".//{*}body/{*}p", ".//{*}tbl/{*}tr[2]/{*}tc[2]/{*}p"):
                    self.assertIsNotNone(root.find(path + "/{*}ins"))
                    self.assertIsNotNone(root.find(path + "/{*}del"))
                self.assertFalse(any(n.endswith(".bin") for n in package.namelist()))
                for name in package.namelist():
                    if name.endswith(".rels"):
                        self.assertNotIn(b'TargetMode="External"', package.read(name))
        self.assertFalse(Path(folder).exists())

    def test_comparison_detects_each_boundary(self):
        expected = {"text": "service", "tables": [["30 days"]], "formatting": {"bold": -1},
                    "header": "Header", "footer": "Footer"}
        harness._compare(expected, expected.copy())
        for key in expected:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                harness._compare(expected, {**expected, key: None})
