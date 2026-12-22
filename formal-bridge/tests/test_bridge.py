"""Paired tests for the ContractReview formal bridge.

These tests exercise the Python bridge, its independent oracle, the fixed
executable boundary, and the axiom checker. They do not prove legal
correctness. Tests that need the real Lean binary skip when it is absent,
unless CONTRACTREVIEW_REQUIRE_REAL_BINARY=1 is set.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BRIDGE_DIR = Path(__file__).resolve().parent.parent
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

import check_axioms  # noqa: E402
import contractreview_bridge as bridge  # noqa: E402

BRIDGE_SCRIPT = BRIDGE_DIR / "contractreview_bridge.py"
EXAMPLE = BRIDGE_DIR / "examples" / "two-clauses.json"
GATES = bridge.GATE_KEYS
STATUSES = bridge.STATUSES


def make_instance(clauses: dict[str, str] | None = None, **gates: str) -> dict:
    if clauses is None:
        clauses = {"SYN-CLAUSE-01": "confirmed", "SYN-CLAUSE-02": "confirmed"}
    instance = {
        "schema_version": 1,
        "required_clauses": list(clauses.keys()),
        "clause_evidence": dict(clauses),
    }
    for gate in GATES:
        instance[gate] = gates.get(gate, "confirmed")
    return instance


def make_fake_executable(directory: str, body: str, name: str = "contractreview") -> Path:
    path = Path(directory) / name
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


AGREE_BODY = """
import json, sys
data = json.load(sys.stdin)
gates = ["parties_authority", "execution_method", "governing_law_review", "approval_decision"]
ok = bool(data["clause_evidence"]) and all(x == "confirmed" for x in data["clause_evidence"]) and all(data[k] == "confirmed" for k in gates)
print("conditions_satisfied" if ok else "blocked")
"""


class OracleAndValidationTests(unittest.TestCase):
    def test_positive_example_validates_and_agrees(self):
        instance = bridge.load_json_file(EXAMPLE)
        self.assertEqual(bridge.validate_instance(instance), [])
        self.assertEqual(bridge.oracle_status(instance), "conditions_satisfied")

    def test_each_non_confirmed_gate_blocks(self):
        for gate in GATES:
            for status in ("missing", "unknown", "contradictory"):
                with self.subTest(gate=gate, status=status):
                    instance = make_instance(**{gate: status})
                    self.assertEqual(bridge.validate_instance(instance), [])
                    self.assertEqual(bridge.oracle_status(instance), "blocked")

    def test_two_clause_state_matrix(self):
        for first in STATUSES:
            for second in STATUSES:
                with self.subTest(first=first, second=second):
                    instance = make_instance(
                        {"SYN-CLAUSE-01": first, "SYN-CLAUSE-02": second}
                    )
                    self.assertEqual(bridge.validate_instance(instance), [])
                    expected = (
                        "conditions_satisfied"
                        if first == "confirmed" and second == "confirmed"
                        else "blocked"
                    )
                    self.assertEqual(bridge.oracle_status(instance), expected)

    def test_invalid_inputs_rejected(self):
        base = make_instance()
        cases = []
        cases.append(("not object", []))
        cases.append(("missing key", {k: v for k, v in base.items() if k != "execution_method"}))
        cases.append(("extra key", {**base, "approved": True}))
        cases.append(("bool version", {**base, "schema_version": True}))
        cases.append(("wrong version", {**base, "schema_version": 2}))
        cases.append(("empty clauses", {**base, "required_clauses": [], "clause_evidence": {}}))
        cases.append(("duplicate clause", {**base, "required_clauses": ["SYN-A", "SYN-A"], "clause_evidence": {"SYN-A": "confirmed"}}))
        cases.append(("non synthetic", {**base, "required_clauses": ["CLAUSE-1"], "clause_evidence": {"CLAUSE-1": "confirmed"}}))
        cases.append(("mismatched keys", {**base, "clause_evidence": {"SYN-CLAUSE-01": "confirmed"}}))
        cases.append(("extra evidence key", {**base, "clause_evidence": {**base["clause_evidence"], "SYN-OTHER": "confirmed"}}))
        cases.append(("bad status", {**base, "parties_authority": "approved"}))
        cases.append(("bad clause status", {**base, "clause_evidence": {"SYN-CLAUSE-01": "ok", "SYN-CLAUSE-02": "confirmed"}}))
        cases.append(("too many clauses", {
            **base,
            "required_clauses": [f"SYN-C-{i:03d}" for i in range(101)],
            "clause_evidence": {f"SYN-C-{i:03d}": "confirmed" for i in range(101)},
        }))
        for label, instance in cases:
            with self.subTest(label=label):
                self.assertTrue(bridge.validate_instance(instance), label)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(bridge.DuplicateKeyError):
            bridge.load_json_text('{"a": 1, "a": 2}')
        with self.assertRaises(ValueError):
            bridge.load_json_text('{"a": NaN}')


class FixedExecutableBoundaryTests(unittest.TestCase):
    def test_model_agreement_with_fake_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, AGREE_BODY)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "model_agreement")
        self.assertEqual(result["oracle_status"], "conditions_satisfied")
        self.assertEqual(result["model_status"], "conditions_satisfied")
        self.assertIs(result["human_review_required"], True)
        self.assertIs(result["completion_authorised"], False)
        self.assertIs(result["legal_interpretation_verified"], False)

    def test_mismatch_when_fake_disagrees(self):
        body = 'print("blocked")\n'
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, body)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "mismatch")
        self.assertIs(result["completion_authorised"], False)

    def test_missing_binary_is_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"
            with mock.patch.object(bridge, "EXECUTABLE_PATH", missing):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "unavailable")
        self.assertIs(result["human_review_required"], True)

    def test_timeout_is_runtime_error(self):
        body = "import time\ntime.sleep(2)\nprint('blocked')\n"
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, body)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake), mock.patch.object(bridge, "TIMEOUT_SECONDS", 0.2):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "runtime_error")
        self.assertIn("timed out", result["detail"])

    def test_encoding_error_is_runtime_error(self):
        body = 'import sys\nsys.stdout.buffer.write(b"\\xff\\xfe\\n")\n'
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, body)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "runtime_error")
        self.assertIn("UTF-8", result["detail"])

    def test_nonzero_exit_is_runtime_error(self):
        body = "import sys\nsys.exit(3)\n"
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, body)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "runtime_error")
        self.assertEqual(result["exit_code"], 3)

    def test_unexpected_stdout_is_mismatch(self):
        body = 'print("maybe")\n'
        with tempfile.TemporaryDirectory() as tmp:
            fake = make_fake_executable(tmp, body)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "mismatch")
        self.assertIn("unexpected stdout", result["detail"])

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = make_fake_executable(tmp, AGREE_BODY, name="real")
            link = Path(tmp) / "link"
            link.symlink_to(real)
            with mock.patch.object(bridge, "EXECUTABLE_PATH", link):
                result = bridge.verify(make_instance())
        self.assertEqual(result["status"], "unavailable")
        self.assertIn("symlink", result["detail"])

    def test_invalid_input_never_executes(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ran"
            body = f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\nprint('blocked')\n"
            fake = make_fake_executable(tmp, body)
            bad = make_instance(parties_authority="approved")
            with mock.patch.object(bridge, "EXECUTABLE_PATH", fake):
                result = bridge.verify(bad)
            self.assertEqual(result["status"], "invalid_input")
            self.assertFalse(marker.exists(), "executable ran for invalid input")

    def test_cli_validate_and_inventory(self):
        proc = subprocess.run(
            [sys.executable, str(BRIDGE_SCRIPT), "validate", str(EXAMPLE)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "ok")
        inv = subprocess.run(
            [sys.executable, str(BRIDGE_SCRIPT), "inventory"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(inv.returncode, 0, inv.stderr)
        data = json.loads(inv.stdout)
        self.assertGreater(data["theorem_count"], 0)
        self.assertEqual(data["approved_legal_interpretations"], 0)
        self.assertIs(data["completion_authorised"], False)

    def test_cli_duplicate_keys_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dup.json"
            path.write_text('{"schema_version": 1, "schema_version": 1}', encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(BRIDGE_SCRIPT), "validate", str(path)],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(proc.returncode, 2)

    def test_schema_for_clauses(self):
        schema = bridge.schema_for_clauses(["SYN-A", "SYN-B"])
        self.assertEqual(schema["properties"]["required_clauses"]["items"], {"enum": ["SYN-A", "SYN-B"]})
        with self.assertRaises(ValueError):
            bridge.schema_for_clauses(["SYN-A", "SYN-A"])
        with self.assertRaises(ValueError):
            bridge.schema_for_clauses([])

    def test_rule_mapping_candidates(self):
        mapping = bridge.load_json_file(bridge.RULE_MAPPING_PATH)
        ids = {entry["rule_id"] for entry in mapping["entries"]}
        required = {
            "r-limitation-simple", "r-limitation-deed", "r-third-party-rights",
            "r-ucta-reasonableness", "r-cra-unfair-terms", "r-company-execution",
            "r-part36-costs", "r-cpr-disclosure",
        }
        self.assertTrue(required.issubset(ids))
        for entry in mapping["entries"]:
            self.assertEqual(entry["status"], "candidate")
            self.assertIs(entry["legal_reviewer_approved"], False)
            self.assertIn("rule", entry)
            self.assertIn("source", entry)
        self.assertEqual(mapping["approval"]["approved_legal_interpretations"], 0)


class AxiomCheckerTests(unittest.TestCase):
    def test_valid_axiom_output(self):
        text = (
            "'ContractReview.allConfirmed_head' depends on axioms: [propext]\n"
            "'ContractReview.dayAfter_zero' does not depend on any axioms\n"
        )
        self.assertEqual(check_axioms.check(text, require_all=False), [])

    def test_sorry_ax_rejected(self):
        text = "'ContractReview.x' depends on axioms: [sorryAx]\n"
        errors = check_axioms.check(text, require_all=False)
        self.assertTrue(any("sorryAx" in e for e in errors))

    def test_disallowed_axiom_rejected(self):
        text = "'ContractReview.x' depends on axioms: [propext, Lean.ofReduceBool]\n"
        errors = check_axioms.check(text, require_all=False)
        self.assertTrue(any("disallowed" in e for e in errors))

    def test_missing_expected_theorem_rejected(self):
        audit = BRIDGE_DIR.parent / "formal" / "Audit.lean"
        text = "'ContractReview.allConfirmed_head' depends on axioms: [propext]\n"
        errors = check_axioms.check(text, audit, require_all=True)
        self.assertTrue(any("missing theorem entries" in e for e in errors))

    def test_forbidden_source_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            formal = Path(tmp) / "formal"
            formal.mkdir()
            (formal / "Bad.lean").write_text("theorem x : True := by sorry\n", encoding="utf-8")
            errors = check_axioms.scan_sources(formal)
        self.assertTrue(any("sorry" in e for e in errors))


class RealBinaryTests(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("CONTRACTREVIEW_REQUIRE_REAL_BINARY") == "1",
        "set CONTRACTREVIEW_REQUIRE_REAL_BINARY=1 to require the real Lean binary",
    )
    def test_real_binary_agrees_with_oracle(self):
        available, reason = bridge._executable_available(Path(bridge.EXECUTABLE_PATH))
        self.assertTrue(available, f"real binary required but unavailable: {reason}")
        instance = bridge.load_json_file(EXAMPLE)
        result = bridge.verify(instance)
        self.assertEqual(result["status"], "model_agreement", result)

    @unittest.skipUnless(
        os.environ.get("CONTRACTREVIEW_REQUIRE_REAL_BINARY") != "1",
        "real binary test is controlled by CONTRACTREVIEW_REQUIRE_REAL_BINARY",
    )
    def test_real_binary_if_present(self):
        available, _ = bridge._executable_available(Path(bridge.EXECUTABLE_PATH))
        if not available:
            self.skipTest("Lean executable not built")
        result = bridge.verify(bridge.load_json_file(EXAMPLE))
        self.assertEqual(result["status"], "model_agreement", result)


if __name__ == "__main__":
    unittest.main()
