from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from contract_intelligence.services_rounds import review_rounds
from contract_intelligence.workspace_export import export_revision


def load(name):
    return json.loads((Path(__file__).resolve().parents[1] / "examples/matters/M01" / f"{name}.json").read_bytes())


def revision(decisions="pending"):
    request, counter, history = load("request"), load("counter"), load(decisions)
    history[-1]["reason"] = "INTERNAL-ONLY"
    data = dict(request=request, counter=counter, history=history, report=review_rounds(request, counter, history))
    return dict(id="sample-1", title="../../other.zip", revision=3, actor="Reviewer", created_at="2027-01-01T00:00:00Z",
                sha256="a" * 64, data=data)


class WorkspaceExportTests(unittest.TestCase):
    def test_exact_pending_review_private_metadata_and_digests(self):
        record = revision()
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            payload = export_revision(record)
        self.assertEqual(payload, export_revision(record))
        with ZipFile(BytesIO(payload)) as archive:
            self.assertEqual(sorted(archive.namelist()), [
                "internal/history.json", "internal/request.json", "internal/review.html", "internal/review.json", "manifest.json"])
            report = json.loads(archive.read("internal/review.json"))
            self.assertEqual(record["data"]["report"], report)
            manifest = json.loads(archive.read("manifest.json"))
            for key in ("id", "title", "revision", "actor", "created_at", "sha256"):
                self.assertEqual(manifest[key], record[key])
            self.assertEqual(manifest["audience"], "internal")
            self.assertFalse(manifest["external_action_authorised"])
            self.assertTrue(manifest["blockers"])
            self.assertEqual(report["blockers"], manifest["blockers"])
            self.assertIn(b"Consolidation withheld", archive.read("internal/review.html"))
            self.assertEqual(manifest["files"], {
                name: sha256(archive.read(name)).hexdigest() for name in archive.namelist() if name != "manifest.json"})
            for info in archive.infolist():
                self.assertEqual(info.external_attr >> 16 & 0o777, 0o600)

    def test_completed_review_keeps_internal_reasons_out_of_drafts(self):
        record = revision("decisions")
        with ZipFile(BytesIO(export_revision(record, word=True))) as archive:
            self.assertIn(b"INTERNAL-ONLY", archive.read("internal/review.json"))
            drafts = record["data"]["report"]["versions"]["v4"]
            self.assertEqual(len(drafts), 10)
            for key, value in drafts.items():
                content = archive.read(f"v4/{key}.txt")
                self.assertEqual(value.encode(), content)
                self.assertNotIn(b"INTERNAL-ONLY", content)
            self.assertIn("word/SLA-v4.docx", archive.namelist())
            for name in archive.namelist():
                if name.startswith("word/"):
                    with ZipFile(BytesIO(archive.read(name))) as doc:
                        for part in doc.namelist():
                            self.assertNotIn(b"INTERNAL-ONLY", doc.read(part))

    def test_no_stale_files_or_cross_revision_leakage(self):
        earlier = revision()
        later = revision("decisions")
        later["title"] = "Different title"
        export_revision(later, word=True)
        with ZipFile(BytesIO(export_revision(earlier, word=True))) as archive:
            self.assertIn("word/SLA-v2-v3.docx", archive.namelist())
            self.assertFalse(any("v4" in name for name in archive.namelist()))
            self.assertNotIn(b"Different title", archive.read("manifest.json"))

    def test_replay_drift_including_boolean_type(self):
        record = revision()
        record["data"]["report"]["draft_only"] = 1
        with self.assertRaises(ValueError):
            export_revision(record)
        record = revision()
        record["data"]["counter"]["MSA"] += "\n9.1 Unreviewed addition."
        with self.assertRaises(ValueError):
            export_revision(record)

    def test_structure_blockers_suppress_word_and_clean_files(self):
        record = revision()
        data = record["data"]
        del data["counter"]["SLA"]
        from contract_intelligence.workspace_service import _data
        data["report"] = _data(data["request"], data["counter"], data["history"])["report"]
        with ZipFile(BytesIO(export_revision(record, word=True))) as archive:
            self.assertTrue(json.loads(archive.read("manifest.json"))["blockers"])
            self.assertFalse(any(name.startswith(("word/", "v4/")) for name in archive.namelist()))

    def test_unexpected_word_path_is_rejected(self):
        with patch("contract_intelligence.round_word.export_round_word", return_value=["../other.docx"]):
            with self.assertRaisesRegex(ValueError, "Unexpected Word"):
                export_revision(revision(), word=True)
