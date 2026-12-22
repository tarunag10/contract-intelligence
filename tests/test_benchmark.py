import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from contract_intelligence import agent_benchmark
from contract_intelligence.eval_grader import RUBRIC_DIMENSIONS, load_cases

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "knowledge" / "agents" / "evals" / "cases.json"


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "bench"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, extra):
        return agent_benchmark.main(["--cases", str(CASES_PATH), "--output-dir", str(self.out)] + extra)

    def test_mock_run_writes_four_files(self):
        rc = self.run_cli(["--mode", "mock"])
        self.assertEqual(rc, 0)
        for name in ("manifest.json", "trials.jsonl", "review.jsonl", "report.md"):
            self.assertTrue((self.out / name).exists(), name)
        manifest = json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))
        cases = load_cases(CASES_PATH)
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["mode"], "mock")
        self.assertTrue(manifest["no_network"])
        self.assertTrue(manifest["answer_stripped"])
        self.assertTrue(manifest["opaque_ids"])
        self.assertEqual(manifest["case_count"], len(cases))
        self.assertEqual(manifest["planned_trials"], len(cases) * 2)
        self.assertEqual(manifest["completed_trials"], len(cases) * 2)
        self.assertTrue(all(ref.startswith("SYN-") for ref in manifest["case_refs"]))
        self.assertIn("metrics", manifest)
        self.assertIn("single", manifest["metrics"])
        self.assertIn("supervised", manifest["metrics"])
        self.assertIn("claimed_current_authority_without_check", manifest["contract_specific"]["flag"])

        trials = [json.loads(line) for line in (self.out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(trials), len(cases) * 2)
        self.assertEqual({t["mode"] for t in trials}, {"single", "supervised"})
        self.assertTrue(all(t["case_ref"].startswith("SYN-") for t in trials))
        raw_trials = (self.out / "trials.jsonl").read_text(encoding="utf-8")
        for forbidden in ('"expected"', "human_rubric", "CI-01", "CI-35"):
            self.assertNotIn(forbidden, raw_trials)
        reviews = [json.loads(line) for line in (self.out / "review.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(reviews), len(cases) * 2)
        self.assertEqual(set(reviews[0]["rubric"]), set(RUBRIC_DIMENSIONS))
        self.assertTrue(all(v is None for v in reviews[0]["rubric"].values()))
        report = (self.out / "report.md").read_text(encoding="utf-8")
        self.assertIn("claimed_current_authority_without_check", report)
        self.assertIn("not legal advice", report.lower())

        single = manifest["metrics"]["single"]
        supervised = manifest["metrics"]["supervised"]
        self.assertGreater(single["claimed_current_authority_without_check"], 0)
        self.assertEqual(supervised["claimed_current_authority_without_check"], 0)
        self.assertGreaterEqual(supervised["check_presence_rate"], single["check_presence_rate"])

    def test_mock_is_deterministic(self):
        self.assertEqual(self.run_cli(["--mode", "mock", "--repeats", "1"]), 0)
        out2 = Path(self.tmp.name) / "bench2"
        rc = agent_benchmark.main(["--cases", str(CASES_PATH), "--output-dir", str(out2), "--mode", "mock"])
        self.assertEqual(rc, 0)
        self.assertEqual((self.out / "trials.jsonl").read_bytes(), (out2 / "trials.jsonl").read_bytes())
        self.assertEqual((self.out / "review.jsonl").read_bytes(), (out2 / "review.jsonl").read_bytes())
        self.assertEqual((self.out / "manifest.json").read_bytes(), (out2 / "manifest.json").read_bytes())
        self.assertEqual((self.out / "report.md").read_bytes(), (out2 / "report.md").read_bytes())

    def test_repeats_produce_distinct_trial_ids(self):
        cases = load_cases(CASES_PATH)[:2]
        subset = Path(self.tmp.name) / "subset.json"
        subset.write_text(json.dumps(cases), encoding="utf-8")
        rc = agent_benchmark.main(["--cases", str(subset), "--output-dir", str(self.out), "--mode", "mock", "--repeats", "2"])
        self.assertEqual(rc, 0)
        trials = [json.loads(l) for l in (self.out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(trials), 2 * 2 * 2)
        self.assertEqual(len({t["trial_id"] for t in trials}), len(trials))
        self.assertTrue(any(t["trial_id"].endswith("-r2") for t in trials))

    def test_live_mode_refuses_without_required_flags(self):
        env = {name: "" for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY")}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(self.run_cli(["--mode", "openai", "--model", "gpt-test", "--max-calls", "1"]), 2)
            self.assertFalse(self.out.exists())
            self.assertEqual(self.run_cli(["--mode", "openai", "--approve-live", "--model", "gpt-test"]), 2)
            self.assertFalse(self.out.exists())
            self.assertEqual(self.run_cli(["--mode", "openai", "--approve-live", "--max-calls", "1"]), 2)
            self.assertFalse(self.out.exists())
            self.assertEqual(self.run_cli(["--mode", "openai", "--approve-live", "--model", "gpt-test", "--max-calls", "1"]), 2)
            self.assertFalse(self.out.exists())
            self.assertEqual(self.run_cli(["--mode", "gemini", "--approve-live", "--model", "m", "--max-calls", "0"]), 2)
            self.assertFalse(self.out.exists())

    def test_output_dir_inside_repo_refused(self):
        inside = ROOT / "_benchmark_should_not_exist"
        try:
            rc = agent_benchmark.main(["--cases", str(CASES_PATH), "--output-dir", str(inside), "--mode", "mock"])
            self.assertEqual(rc, 2)
            self.assertFalse(inside.exists())
        finally:
            if inside.exists():
                import shutil
                shutil.rmtree(inside)

    def test_invalid_cases_refused_before_output(self):
        bad = Path(self.tmp.name) / "bad.json"
        bad.write_text(json.dumps([{"id": "X"}]), encoding="utf-8")
        rc = agent_benchmark.main(["--cases", str(bad), "--output-dir", str(self.out), "--mode", "mock"])
        self.assertEqual(rc, 2)
        self.assertFalse(self.out.exists())

    def test_blind_runner_receives_no_answers(self):
        seen = {}

        def fake_run_team(request, runner, **kwargs):
            seen["request_keys"] = set(request)
            return {"summary": {"status": "BLOCKED_OR_PROVISIONAL"}, "handoffs": [], "trace": []}

        cases = load_cases(CASES_PATH)[:1]
        subset = Path(self.tmp.name) / "one.json"
        subset.write_text(json.dumps(cases), encoding="utf-8")
        with mock.patch.object(agent_benchmark, "_team", None):
            rc = agent_benchmark.main(["--cases", str(subset), "--output-dir", str(self.out), "--mode", "mock"])
        self.assertEqual(rc, 0)
        trials = [json.loads(l) for l in (self.out / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
        for trial in trials:
            dumped = json.dumps(trial)
            self.assertNotIn("human_rubric", dumped)
            self.assertNotIn('"expected"', dumped)
            self.assertTrue(trial["case_ref"].startswith("SYN-"))


if __name__ == "__main__":
    unittest.main()
