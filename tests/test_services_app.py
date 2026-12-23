import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class AppTests(unittest.TestCase):
    def test_isolated_reproducible_app(self):
        repo = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for name in ("first.pyz", "second.pyz"):
                subprocess.run([sys.executable, "-I", str(repo / "tools/build_services_app.py"), name],
                               cwd=work, check=True)
            self.assertEqual((work / "first.pyz").read_bytes(), (work / "second.pyz").read_bytes())
            request = repo / "examples/matters/M01/request.json"
            args = [sys.executable, "-I", "-S", "first.pyz", str(request), "output"]
            for flags in ([], ["--check"]):
                result = subprocess.run(args + flags, cwd=work, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((work / "output/review.html").is_file())
            (work / "output/drafts/SLA.txt").unlink()
            self.assertEqual(subprocess.run(args + ["--check"], cwd=work, capture_output=True).returncode, 1)
