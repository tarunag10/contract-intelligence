from copy import deepcopy
import unittest

from contract_intelligence.counsel_blind import digest
from contract_intelligence.counsel_eval import evaluate
from tests.test_counsel_eval import frozen


def setup(mode="pilot"):
    data = frozen(mode)
    pairs = {}
    metrics = {}
    for token, entry in data.pop("ratings").items():
        pairs[token] = [dict(output_sha256=entry["output_sha256"], scores=entry["scores"].copy(), critical=False,
                             reviewer=name, evidence_sha256=digest([token, name])) for name in ("R1", "R2")]
        metrics[token] = dict(cost_microunits=100, elapsed_ms=20)
    return dict(data, action="panel", reviews=pairs, metrics=metrics, adjudications={})


class Panel(unittest.TestCase):
    def test_dispute(self):
        data = setup()
        token = next(iter(data["reviews"]))
        a, b = data["reviews"][token]
        b["critical"] = True
        self.assertIn(token, evaluate(data)["pending"])
        data["adjudications"][token] = dict(a, reviewer="R3", evidence_sha256=digest("debrief"))
        report = evaluate(data)
        self.assertFalse(report["pending"])
        self.assertEqual(report["disputed"], [token])
        self.assertIn("pilot_only", report["blockers"])

    def test_full(self):
        report = evaluate(setup("full"))
        self.assertFalse(report["parity_verified"])
        self.assertFalse(report["blockers"])
        self.assertEqual(report["resources"]["C"]["attempts"], 120)

    def test_reused_evidence(self):
        data = setup()
        a, b = list(data["reviews"].values())[:2]
        b[0]["evidence_sha256"] = a[0]["evidence_sha256"]
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_invalid(self):
        data = setup()
        token = next(iter(data["reviews"]))
        for change in (dict(reviewer="r1"), dict(output_sha256=digest("x")), dict(critical=1)):
            case = deepcopy(data)
            case["reviews"][token][1].update(change)
            with self.assertRaises(ValueError):
                evaluate(case)
