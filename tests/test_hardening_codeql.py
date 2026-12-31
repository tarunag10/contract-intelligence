"""Regression tests for the CodeQL findings in workspace_app and clause_dependencies."""
import re
import time
import unittest

from contract_intelligence.clause_dependencies import _of_end
from contract_intelligence.workspace_app import _attachment_filename

_LEGACY_OF = re.compile(r"\s+of\b(?:\s+the\b)?\s*", re.I)


class AttachmentFilenameTests(unittest.TestCase):
    def test_safe_name_is_returned_unchanged(self):
        self.assertEqual(_attachment_filename("m01-abc-r2-export.zip"), "m01-abc-r2-export.zip")

    def test_header_splitting_characters_are_removed(self):
        self.assertEqual(_attachment_filename("a\r\nb.zip"), "ab.zip")

    def test_invalid_characters_and_dot_names_are_rejected(self):
        for bad in ('a\r\nX-Evil: 1"b.zip', "a b.zip", "a/b.zip", "a\x00b.zip", "..", ".", "a:b.zip", "x" * 129):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    _attachment_filename(bad)


class OfQualifierTests(unittest.TestCase):
    CASES = [
        (" of the Charges", "of the Charges"),
        (" of Charges", "of Charges"),
        ("of Charges", None),  # requires leading whitespace
        ("  OF   THE   Charges", "of the Charges"),
        (" oft Charges", None),  # 'of' must end at a word boundary
        (" of_theory Charges", None),
        (" of ", "of "),
        (" of the", "of the"),
        (" of theories", "of theories"),
        ("\t\nof\tCharges", "of\tCharges"),
    ]

    def test_matches_legacy_regex(self):
        for text, _ in self.CASES:
            with self.subTest(text=text):
                legacy = _LEGACY_OF.match(text)
                got = _of_end(text, 0)
                self.assertEqual(got, legacy.end() if legacy else None)

    def test_long_whitespace_run_is_linear(self):
        text = " " * 200_000 + "x"
        start = time.perf_counter()
        self.assertIsNone(_of_end(text, 0))
        start2 = time.perf_counter()
        self.assertIsNotNone(_of_end(" " * 200_000 + "of the Charges", 0))
        self.assertLess(time.perf_counter() - start, 2.0)
        self.assertLess(time.perf_counter() - start2, 2.0)


if __name__ == "__main__":
    unittest.main()
