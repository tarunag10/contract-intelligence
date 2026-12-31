"""Local, owner-operated snapshot, migration and access controls for fictional data."""
from __future__ import annotations

import hashlib
import os
import re
import secrets
import sqlite3
from pathlib import Path
from contextlib import closing
from typing import Any

from .workspace_store import Store, _MEMBERS, _identifier, _canonical, _private, _safe_path, _schema_version

ROLES = ("viewer", "editor", "reviewer", "admin")


def _user(user: str) -> None:
    if (not isinstance(user, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", user)
            or user.lower() in {"system", "owner"}):
        raise ValueError("Use a non-reserved username of 1 to 64 ASCII letters, digits, dots, underscores or hyphens")


_TOKEN = re.compile(r"(?:([0-9a-f]{32})[.])?[A-Za-z0-9_-]{43}")


def authenticated_scope(token: str) -> str | None:
    """Extract scope only after authenticating this exact token on this request."""
    match = _TOKEN.fullmatch(token) if isinstance(token, str) else None
    if not match:
        raise ValueError("Malformed workspace credential")
    return match[1]


def grant(store: Store, user: str, role: str, *, matter_id: str | None = None) -> str:
    """Create or rotate a workspace-local capability. Only return the token once."""
    _user(user)
    if role not in ROLES:
        raise ValueError("Invalid workspace role")
    token = secrets.token_urlsafe(32)
    with store._db(write=True) as db:
        if _schema_version(db) != 2:
            raise ValueError("Migrate this workspace first")
        if matter_id is not None:
            _identifier(matter_id)
            if not db.execute("SELECT 1 FROM heads WHERE id=?", (matter_id,)).fetchone():
                raise ValueError("Unknown matter")
            # Bind the scope into the stored digest. Never hash only the random suffix.
            token = matter_id + "." + token
        db.execute("INSERT INTO members VALUES (?,?,?) ON CONFLICT(username) DO UPDATE SET "
                   "role=excluded.role,token_hash=excluded.token_hash",
                   (user, role, hashlib.sha256(token.encode()).hexdigest()))
    return token


def revoke(store: Store, user: str) -> None:
    _user(user)
    with store._db(write=True) as db:
        if _schema_version(db) != 2 or not db.execute("DELETE FROM members WHERE username=?", (user,)).rowcount:
            raise ValueError("No matching workspace member")


def authenticate(store: Store, token: str) -> tuple[str, str] | None:
    if not isinstance(token, str) or not _TOKEN.fullmatch(token):
        return None
    with store._db() as db:
        if _schema_version(db) != 2:
            return None
        row = db.execute("SELECT username,role FROM members WHERE token_hash=?",
                         (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
        if row is None or row[1] not in ROLES:
            return None
        scope = authenticated_scope(token)
        if scope is not None and not db.execute("SELECT 1 FROM heads WHERE id=?", (scope,)).fetchone():
            return None
        _user(row[0])
        return row[0], row[1]


def _existing(root: Path) -> Store:
    root = Path(root).absolute()
    _safe_path(root)
    if not (root / "workspace.sqlite3").is_file():
        raise ValueError("No workspace at source")
    return Store(root)


def _fresh(source: Path, destination: Path) -> Path:
    target = Path(destination).absolute()
    _safe_path(target)
    if target.is_relative_to(source):
        raise ValueError("Choose a separate destination")
    try:
        target.mkdir(mode=0o700)
        _private(target, directory=True)
    except OSError as exc:
        raise ValueError("Choose a new directory under an existing private parent") from exc
    return target


def _copy(source: sqlite3.Connection, target: sqlite3.Connection) -> tuple[int, int]:
    """Rebuild from verified immutable records only. Never copy grants or free pages."""
    matters = revisions = 0
    for (key,) in source.execute("SELECT id FROM heads UNION SELECT id FROM revisions ORDER BY id"):
        matters += 1
        for record in Store._read(source, key):
            target.execute("INSERT INTO revisions VALUES (:id,:revision,:title,:actor,:created_at,:data,:sha256)",
                           dict(record, data=_canonical(record["data"])))
            revisions += 1
        target.execute("INSERT INTO heads VALUES (:id,:revision,:sha256)", record)
    return matters, revisions


def _audit(db: sqlite3.Connection) -> tuple[int, int]:
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Invalid workspace snapshot")
    matters = revisions = 0
    for (key,) in db.execute("SELECT id FROM heads UNION SELECT id FROM revisions"):
        matters += 1
        for _ in Store._read(db, key):
            revisions += 1
    return matters, revisions


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _snapshot(db: sqlite3.Connection, root: Path, destination: Path) -> dict[str, Any]:
    version = _schema_version(db)
    target = _fresh(root, destination)
    copy = Store(target, _create_version=version)
    with copy._db(write=True) as out:
        counts = _copy(db, out)
    with copy._db() as out:
        if _audit(out) != counts:
            raise ValueError("Backup verification failed")
    snapshot = target / "snapshot.sqlite3"
    copy.path.rename(snapshot)
    manifest = {"format": "M01-backup-1", "schema": version, "matters": counts[0],
                "revisions": counts[1], "sha256": _hash(snapshot)}
    with open(target / "manifest.json", "x", encoding="utf-8",
                                         opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
        stream.write(_canonical(manifest))
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(target, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    _verify(target)
    return manifest


def _verify(root: Path) -> tuple[Path, dict[str, Any]]:
    _safe_path(root)
    snapshot = root / "snapshot.sqlite3"
    manifest = root / "manifest.json"
    try:
        _private(root, directory=True)
        _private(snapshot)
        _private(manifest)
        if manifest.stat().st_size > 4096:
            raise ValueError("Invalid snapshot manifest")
        with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            version = _schema_version(db)
            if version == 2 and db.execute("SELECT 1 FROM members LIMIT 1").fetchone():
                raise ValueError("Backup must exclude access grants")
            matters, revisions = _audit(db)
        expected = {"format": "M01-backup-1", "schema": version, "matters": matters,
                    "revisions": revisions, "sha256": _hash(snapshot)}
        if manifest.read_bytes() != _canonical(expected).encode():
            raise ValueError("Backup checksum mismatch")
        return snapshot, expected
    except (OSError, sqlite3.Error) as exc:
        raise ValueError("Backup unavailable or damaged") from exc


def backup(root: Path, destination: Path) -> dict[str, Any]:
    store = _existing(root)
    with store._db() as db:
        return _snapshot(db, store.root, destination)


def restore(source: Path, destination: Path) -> dict[str, Any]:
    source = Path(source).absolute()
    snapshot, manifest = _verify(source)
    target = _fresh(source, destination)
    staging = target / ".restoring"
    with snapshot.open("rb") as src, open(staging, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as out:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            out.write(chunk)
        out.flush()
        os.fsync(out.fileno())
    if _hash(staging) != manifest["sha256"]:
        raise ValueError("Restore checksum mismatch")
    os.link(staging, target / "workspace.sqlite3")
    staging.unlink()
    with _existing(target)._db() as db:
        if _audit(db) != (manifest["matters"], manifest["revisions"]):
            raise ValueError("Restore verification failed")
    return manifest


def migrate(root: Path, destination: Path) -> dict[str, Any]:
    """Keep a verified schema-1 backup and commit schema 2 only after replay."""
    store = _existing(root)
    with store._db(write=True) as db:
        if _schema_version(db) != 1:
            raise ValueError("Migration requires schema 1")
        snapshot = _snapshot(db, store.root, destination)
        db.execute(_MEMBERS)
        db.execute("PRAGMA user_version=2")
        if _schema_version(db) != 2 or _audit(db) != (snapshot["matters"], snapshot["revisions"]):
            raise ValueError("Migration verification failed")
        return {"schema": 2, "backup": snapshot}
