"""Linux fixture, negative control and package safety checks. No Word COM here."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from tools import native_word_fixtures as fixtures


class NativeWordTests(unittest.TestCase):
    def test_repeatable_controls_and_exact_negative(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            first = fixtures.generate(root / "one")
            self.assertEqual(first, fixtures.generate(root / "two"))
            self.assertEqual(first["status"], "fixtures_only")
            self.assertEqual(first["structural_check"], "extra_row_refused_without_output")
            self.assertEqual({p.name for p in (root / "one").iterdir()},
                             {"original.docx", "revised.docx", "tracked.docx"})
            for key, digest in first["files"].items():
                file = root / "one" / (key + ".docx")
                self.assertEqual(sha256(file.read_bytes()).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                fixtures.generate(root / "one")
            self.assertTrue((root / "one" / "tracked.docx").is_file())

    def test_failure_withholds_controls(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "fixtures"
            with patch.object(fixtures.word_check, "verify", return_value={"status": "blocked"}):
                with self.assertRaisesRegex(RuntimeError, "projections"):
                    fixtures.generate(folder)
            self.assertFalse(folder.exists())

    def test_wrong_refusal_or_partial_output_is_not_success(self):
        def partial(source, revised, output):
            output.write_bytes(b"partial")
            raise ValueError("different paragraph structure is unsupported")

        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = fixtures.check_desktop_word._fixtures(root)["original"]
            for error in (None, ValueError("unrelated error"), partial):
                with self.subTest(error=error), patch.object(fixtures.word_redline, "redline_word", side_effect=error):
                    with self.assertRaises(RuntimeError):
                        fixtures._structural_check(root, source)

    def test_direct_api_refuses_matching_unsafe_parts_before_output(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            controls = fixtures.check_desktop_word._fixtures(root)
            for mutation in ("binary", "external", "doctype"):
                edited = []
                for key in ("original", "revised"):
                    path = root / (key + "-changed.docx")
                    with ZipFile(controls[key]) as z:
                        parts = {name: z.read(name) for name in z.namelist()}
                    if mutation == "binary":
                        parts["word/vbaProject.bin"] = b"synthetic"
                    elif mutation == "external":
                        parts["_rels/.rels"] = parts["_rels/.rels"].replace(
                            b"<Relationship ", b'<Relationship TargetMode="External" ', 1)
                    else:
                        parts["extra.xml"] = b"<!DOCTYPE extra><extra/>"
                    with ZipFile(path, "w", ZIP_DEFLATED) as z:
                        for name, data in parts.items():
                            z.writestr(name, data)
                    edited.append(path)
                output = root / "forbidden.docx"
                with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, "unsupported"):
                    fixtures.word_redline.redline_word(*edited, output)
                self.assertFalse(output.exists())
