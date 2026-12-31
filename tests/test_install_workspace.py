"""Exercise the installed launcher in a disposable per-user directory."""
from hashlib import sha256
from http.client import HTTPConnection
import os
from pathlib import Path
import select
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import install_workspace as installer


@unittest.skipUnless(os.name == "posix", "The local workspace requires POSIX permissions")
class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.folder = self.home / "New user's workspace $1"
        self.env = dict(os.environ, HOME=str(self.home), PYTHONPATH=str(self.home))

    def run_launcher(self, *args):
        return subprocess.run([str(self.folder / "start"), *args], cwd=self.home, env=self.env,
                              text=True, capture_output=True, timeout=10)

    def test_package_check_and_real_loopback(self):
        # A checkout import must not be required by the installed app.
        (self.home / "contract_intelligence.py").write_text("raise RuntimeError('shadow import')")
        cmd = [sys.executable, "-I", installer.__file__, str(self.folder)]
        subprocess.run(cmd, env=self.env, cwd=self.home, capture_output=True, check=True, timeout=45)
        start = self.folder / "start"
        archive = self.folder / "program" / "workspace.pyz"
        data = self.folder / "data"
        for path, mode in ((self.folder, 0o700), (archive.parent, 0o700), (data, 0o700),
                           (start, 0o500), (archive, 0o400), (archive.parent / "SHA256SUMS", 0o400)):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)
        result = self.run_launcher("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(sha256(archive.read_bytes()).hexdigest(), result.stdout)
        self.assertNotEqual(self.run_launcher("--data-dir", str(self.home)).returncode, 0)
        self.assertFalse(list(data.iterdir()))
        with subprocess.Popen([str(start)], env=self.env, cwd=self.home, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as app:
            try:
                self.assertTrue(select.select([app.stdout], [], [], 10)[0])
                url = app.stdout.readline().strip()
                self.assertRegex(url, r"^Open http://127\.0\.0\.1:\d+/$")
                self.assertTrue(app.stdout.readline().startswith("Workspace token: "))
                local = HTTPConnection("127.0.0.1", int(url.rsplit(":", 1)[1][:-1]), timeout=5)
                try:
                    local.request("GET", "/")
                    response = local.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertIn(b'id="token"', response.read())
                finally:
                    local.close()
                self.assertEqual(stat.S_IMODE((data / "workspace.sqlite3").stat().st_mode), 0o600)
            finally:
                app.terminate()
                try:
                    app.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    app.kill()

    def test_embedded_checksum_and_path_substitution(self):
        installer.install(self.folder)
        program = self.folder / "program"
        archive = program / "workspace.pyz"
        manifest = program / "SHA256SUMS"
        original = archive.read_bytes()
        for path, content in ((archive, original + b"damage"),
                              (manifest, f"{sha256(original + b'damage').hexdigest()}  workspace.pyz\n".encode())):
            path.chmod(0o600)
            path.write_bytes(content)
            path.chmod(0o400)
            result = self.run_launcher()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("integrity check failed", result.stderr)
            self.assertNotIn("Workspace token", result.stdout)
        self.assertFalse(list((self.folder / "data").iterdir()))
        archive.unlink()
        archive.symlink_to(self.home / "absent")
        self.assertNotEqual(self.run_launcher("--check").returncode, 0)

    def test_reject_unsafe_paths_and_existing_directories(self):
        self.folder.mkdir()
        link = self.home / "linked"
        link.symlink_to(self.folder)
        checkout = self.home / "repo"
        checkout.mkdir()
        (checkout / ".git").touch()
        shared = self.home / "shared"
        shared.mkdir()
        shared.chmod(0o777)
        for path in (self.folder, link, link / "dir", checkout / "dir", shared / "dir",
                     installer.ROOT / "never-install", self.folder / ".." / "other"):
            with self.subTest(path=path), self.assertRaises((ValueError, FileExistsError)):
                installer.install(path)
        self.assertFalse(list(self.folder.iterdir()))

    def test_partial_build_is_never_published(self):
        def fail(archive):
            archive.write_bytes(b"incomplete")
            raise OSError("synthetic fault")

        with patch.object(installer, "build", side_effect=fail), self.assertRaisesRegex(OSError, "synthetic"):
            installer.install(self.folder)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_destination_created_during_build_is_preserved(self):
        def race(archive):
            self.folder.mkdir()
            archive.write_bytes(b"example")

        with patch.object(installer, "build", side_effect=race), patch.object(subprocess, "run"):
            with self.assertRaises(FileExistsError):
                installer.install(self.folder)
        self.assertEqual(list(self.home.iterdir()), [self.folder])
        self.assertEqual(list(self.folder.iterdir()), [])
