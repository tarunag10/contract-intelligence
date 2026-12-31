"""Build an offline per-user POSIX workspace in a new directory."""
from __future__ import annotations

import argparse
from hashlib import sha256
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.build_services_app import build


# Embed a second copy of the expected digest in the launcher. Replacing both
# archive and checksum file must still fail. No checkout imports at run time.
_VERIFY = r'''
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def private(path, mode):
    info = path.lstat()
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == mode and (
        stat.S_ISDIR(info.st_mode) if mode == 0o700 else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    ), "Unsafe workspace permissions or file type")

require(sys.argv[2:] in ([], ["--check"]), "Usage: start [--check]")
launcher = Path(sys.argv[1]).absolute()
root = launcher.parent
program = root / "program"
archive = program / "workspace.pyz"
manifest = program / "SHA256SUMS"
data = root / "data"
try:
    for item in (*root.parents, root, program, data):
        require(not item.is_symlink() and not os.path.lexists(item / ".git"), "Unsafe workspace location")
    for folder in (root, program, data):
        private(folder, 0o700)
    for item, mode in ((launcher, 0o500), (archive, 0o400), (manifest, 0o400)):
        private(item, mode)
    require(manifest.read_bytes() == (expected + "  workspace.pyz\n").encode("ascii")
            and sha256(archive.read_bytes()).hexdigest() == expected, "Workspace integrity check failed")
except OSError:
    raise SystemExit("Missing or unreadable workspace installation")
if sys.argv[2:]:
    print("Verified workspace.pyz " + expected)
else:
    os.umask(0o077)
    os.execv(sys.executable, [sys.executable, "-I", str(archive), "app", "--data-dir", str(data)])
'''


def _target(destination: Path) -> Path:
    target = destination.expanduser().absolute()
    if ".." in target.parts or target.is_relative_to(ROOT) or not str(target).isprintable():
        raise ValueError("Choose a new local directory outside the checkout")
    if os.path.lexists(target):
        raise FileExistsError("Destination already exists")
    for parent in reversed(target.parents):
        info = parent.lstat()
        if (not stat.S_ISDIR(info.st_mode) or os.path.lexists(parent / ".git")
                or info.st_uid not in (0, os.getuid())
                or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX)):
            raise ValueError("Unsafe parent, symbolic link or Git checkout")
    owner = target.parent.stat()
    if owner.st_uid != os.getuid() or owner.st_mode & 0o022:
        raise ValueError("Use an existing parent owned by you without group or public write access")
    return target


def install(destination: Path) -> Path:
    if os.name != "posix" or sys.version_info < (3, 10):
        raise ValueError("Requires POSIX and Python 3.10 or newer")
    import fcntl

    target = _target(destination)
    stage = Path(tempfile.mkdtemp(prefix=".workspace-", dir=target.parent))
    try:
        program = stage / "program"
        program.mkdir(mode=0o700)
        (stage / "data").mkdir(mode=0o700)
        archive = program / "workspace.pyz"
        build(archive)
        archive.chmod(0o400)
        digest = sha256(archive.read_bytes()).hexdigest()
        manifest = program / "SHA256SUMS"
        manifest.write_bytes(f"{digest}  workspace.pyz\n".encode("ascii"))
        manifest.chmod(0o400)
        script = f"expected = {digest!r}\n" + _VERIFY
        command = shlex.join([sys.executable, "-I", "-c", script])
        launcher = stage / "start"
        launcher.write_text('#!/bin/sh\nexec ' + command + ' "$0" "$@"\n', encoding="utf-8")
        launcher.chmod(0o500)
        # Exercise the real isolated launcher and import the archive without
        # starting a listener or creating a database during installation.
        for args in ([str(launcher), "--check"], [sys.executable, "-I", str(archive), "app", "--help"]):
            subprocess.run(args, cwd=stage, check=True, stdout=subprocess.DEVNULL, timeout=30)
        # Coordinate concurrent installers and publish in a single same-filesystem rename.
        fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            _target(target)
            stage.rename(target)
        finally:
            os.close(fd)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return target / "start"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("directory", nargs="?", type=Path, default=Path.home() / "Contract-Workspace")
    try:
        start = install(parser.parse_args().directory)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Installation failed: {exc}\n")
    print("Installed for fictional data only. Storage is unencrypted.")
    print("Launch with", shlex.quote(str(start)))
