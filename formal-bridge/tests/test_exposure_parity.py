"""Compile closed equalities against the actual Lean model for bounded, generated vectors."""
import os
from pathlib import Path
import random
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from contract_intelligence.exposure import calculate

FORMAL = Path(__file__).resolve().parents[2] / "formal"


def vectors():
    base = calculate({"action": "example"})
    yield base
    yield dict(base, fees=[], claims=[], floor=0, notice_days=365)
    yield dict(base, fees=[{"day": 1, "amount": 10**12}], floor=0, notice_days=366)
    rng = random.Random(190)
    for _ in range(36):
        fees = [{"day": day, "amount": rng.randrange(50)} for day in (0, 1, 2, 3, 4)]
        claims = [{"kind": rng.choice(["ordinary", "nested", "excluded"]), "amount": rng.randrange(60)}
                  for _ in range(4)]
        yield dict(base, window_start=1, window_end=4, fees=fees, floor=rng.randrange(100),
                   subcap=rng.randrange(120), claims=claims, notice_days=rng.randrange(400))


def checks(request):
    # Only internally generated integers and enum literals enter the Lean source.
    result = calculate(request)
    fee_rows = ", ".join(f"({f['day']}, {f['amount']})" for f in request["fees"])
    fee_expr = f"fees {request['window_start']} {request['window_end']} [{fee_rows}]"
    yield f"{fee_expr} = {result['fee_total']}"
    yield f"max {request['floor']} ({fee_expr}) = {result['aggregate']}"
    cap, sub = result["aggregate"], request["subcap"]
    initial = f"⟨{cap}, {sub}, 0, 0, 0⟩"
    claims = []
    for claim, row in zip(request["claims"], result["allocations"], strict=True):
        claims.append(f"(.{claim['kind']}, {claim['amount']})")
        partial = f"settle {initial} [{', '.join(claims)}]"
        yield f"({partial}).remaining = {row['remaining']}"
        yield f"({partial}).subcap = {row['subcap_remaining']}"
    expected = ", ".join(str(result[k]) for k in (
        "remaining", "subcap_remaining", "covered_total", "nested_total", "excluded_total"))
    yield f"settle {initial} [{', '.join(claims)}] = ⟨{expected}⟩"
    cutoff = "none" if result["notice_cutoff"] is None else f"some {result['notice_cutoff']}"
    yield f"cutoff {request['renewal_day']} {request['notice_days']} = {cutoff}"


class ExposureParityTests(unittest.TestCase):
    def test_generated_lean_equalities(self):
        if not shutil.which("lake") or not (FORMAL / ".lake/build/lib/lean/ContractReview/Exposure.olean").is_file():
            if os.environ.get("CONTRACTREVIEW_REQUIRE_REAL_BINARY") == "1":
                self.fail("Pinned Lake build required")
            self.skipTest("Run lake build in formal and add lake to PATH")
        source = ["import ContractReview.Exposure", "open ContractReview.Exposure"]
        for request in vectors():
            source.extend(f"example : {eq} := by decide" for eq in checks(request))
        with TemporaryDirectory() as folder:
            file = Path(folder) / "ExposureParity.lean"
            file.write_text("\n".join(source) + "\n", encoding="utf-8")
            completed = subprocess.run(["lake", "env", "lean", str(file)], cwd=FORMAL,
                                       capture_output=True, text=True, timeout=120)
            self.assertEqual(completed.returncode, 0, (completed.stdout + completed.stderr)[:2000])
