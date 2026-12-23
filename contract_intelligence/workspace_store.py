"""Offline POSIX workspace. Checksums detect damage, not deliberate database forgery."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import stat
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .validation import load_json_strict

_SCHEMA = {
    "revisions": "CREATE TABLE revisions (id TEXT NOT NULL, revision INTEGER NOT NULL, title TEXT NOT NULL, "
                 "actor TEXT NOT NULL, created_at TEXT NOT NULL, data TEXT NOT NULL, sha256 TEXT NOT NULL, "
                 "PRIMARY KEY(id, revision)) WITHOUT ROWID",
    "heads": "CREATE TABLE heads (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, sha256 TEXT NOT NULL) WITHOUT ROWID",
}
_MEMBERS = ("CREATE TABLE members (username TEXT PRIMARY KEY, role TEXT NOT NULL "
            "CHECK(role IN ('viewer','editor','reviewer','admin')), token_hash TEXT UNIQUE NOT NULL) WITHOUT ROWID")
_SCHEMAS = {1: _SCHEMA, 2: {**_SCHEMA, "members": _MEMBERS}}
Record = dict[str, Any]


def _schema_version(db: sqlite3.Connection) -> int:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    actual = dict(db.execute("SELECT name,sql FROM sqlite_master WHERE sql IS NOT NULL"))
    if version not in _SCHEMAS or actual != _SCHEMAS[version]:
        raise ValueError("Unsupported or damaged workspace schema")
    return version


class ConflictError(Exception):
    """The caller's base revision is no longer current."""


def _canonical(obj: Any) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, RecursionError, OverflowError) as error:
        raise ValueError("Expected JSON data") from error


def record_digest(record: Record, previous: str = "") -> str:
    body = {k: v for k, v in record.items() if k != "sha256"}
    return hashlib.sha256(_canonical(dict(body, previous=previous)).encode()).hexdigest()


def _label(value: str) -> None:
    if not isinstance(value, str) or len(value) > 256 or not value.strip() or not value.isprintable():
        raise ValueError("Expected a short printable title or actor")


def _revision(value: int) -> None:
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError("Invalid revision")


def _identifier(key: str) -> None:
    if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{32}", key):
        raise ValueError("Invalid matter ID")


def _private(path: Path, directory: bool = False) -> None:
    info = path.lstat()
    if (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != (0o700 if directory else 0o600)
            or (not stat.S_ISDIR(info.st_mode) if directory else not stat.S_ISREG(info.st_mode) or info.st_nlink != 1)):
        raise ValueError("Expected private owner-only workspace directory and regular files")


def _safe_path(root: Path) -> None:
    checkout = Path(__file__).resolve().parents[1]
    if ".." in root.parts or root.is_relative_to(checkout):
        raise ValueError("Use a workspace outside the checkout")
    for path in (*reversed(root.parents), root):
        if path.is_symlink() or (path / ".git").exists():
            raise ValueError("Workspace cannot use symbolic links or a Git checkout")


class Store:
    _filename = "workspace.sqlite3"
    _other_format = "workspace.sqlcipher"
    _driver_error: type[Exception] = sqlite3.Error

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, isolation_level=None)
        db.row_factory = sqlite3.Row
        return db

    def __init__(self, root: Path, *, _create_version: int = 2):
        if os.name != "posix":
            raise ValueError("Local workspace requires POSIX permissions")
        self.root = Path(root).absolute()
        self.path = self.root / self._filename
        with self._db(init=True, create_version=_create_version):
            pass

    @contextmanager
    def _db(self, init: bool = False, write: bool = False, create_version: int = 2) -> Iterator[sqlite3.Connection]:
        import fcntl

        try:
            _safe_path(self.root)
            if init:
                self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            _private(self.root, directory=True)
            fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                # Serialise first-open file creation and sidecar checks across processes.
                fcntl.flock(fd, fcntl.LOCK_EX if init or write else fcntl.LOCK_SH)
                if any(os.path.lexists(self.root / name) for name in ("snapshot.sqlite3", "workspace.vault", ".restoring")):
                    raise ValueError("Snapshot or incomplete restore. Open a verified workspace instead")
                if any(os.path.lexists(self.root / (self._other_format + suffix))
                       for suffix in ("", "-journal", "-wal", "-shm")):
                    raise ValueError("Workspace storage format mismatch")
                new = init and not os.path.lexists(self.path)
                for suffix in ("-journal", "-shm", "-wal"):
                    sidecar = Path(str(self.path) + suffix)
                    if os.path.lexists(sidecar):
                        _private(sidecar)
                        if new:
                            raise ValueError("Orphaned database sidecar")
                if new:
                    os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600))
                _private(self.path)
                db = self._connect()
                try:
                    db.execute("PRAGMA trusted_schema=OFF")
                    db.execute("PRAGMA temp_store=MEMORY")
                    db.execute("BEGIN IMMEDIATE" if init or write else "BEGIN")
                    if new:
                        for sql in _SCHEMAS[create_version].values():
                            db.execute(sql)
                        db.execute(f"PRAGMA user_version={create_version}")
                    _schema_version(db)
                    if init and db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                        raise ValueError("Workspace integrity check failed")
                    yield db
                    db.commit()
                finally:
                    db.close()  # An exceptional exit rolls back the transaction.
            finally:
                os.close(fd)
        except (OSError, self._driver_error):
            raise ValueError("Workspace storage unavailable or damaged") from None

    @staticmethod
    def _read(db: sqlite3.Connection, key: str) -> Iterator[Record]:
        _identifier(key)
        head = db.execute("SELECT revision,sha256 FROM heads WHERE id=?", (key,)).fetchone()
        previous = ""
        number = 0
        for row in db.execute("SELECT * FROM revisions WHERE id=? ORDER BY revision", (key,)):
            number += 1
            record = dict(row)
            record["data"] = load_json_strict(record["data"])
            if (record["revision"] != number or not isinstance(record["data"], dict)
                    or record["sha256"] != record_digest(record, previous)):
                raise ValueError("Damaged workspace revision")
            previous = record["sha256"]
            yield record
        if head is None and not number:
            raise KeyError(key)
        if head is None or tuple(head) != (number, previous):
            raise ValueError("Damaged workspace history")

    @staticmethod
    def _insert(db: sqlite3.Connection, key: str, title: str, data: Record, actor: str,
                revision: int = 1, previous: str = "") -> Record:
        _label(title)
        _label(actor)
        encoded = _canonical(data)
        if not isinstance(data, dict) or len(encoded.encode()) > 16_000_000:
            raise ValueError("Expected a bounded JSON object")
        snapshot = load_json_strict(encoded)
        if snapshot != data:
            raise ValueError("Expected JSON-compatible values and string keys")
        record = dict(id=key, title=title, revision=revision, actor=actor, data=snapshot,
                      created_at=datetime.now(timezone.utc).isoformat())
        record["sha256"] = record_digest(record, previous)
        db.execute("INSERT INTO revisions VALUES (:id,:revision,:title,:actor,:created_at,:data,:sha256)",
                   dict(record, data=encoded))
        db.execute("INSERT INTO heads VALUES (:id,:revision,:sha256) ON CONFLICT(id) DO UPDATE SET "
                   "revision=excluded.revision,sha256=excluded.sha256", record)
        return record

    def create(self, title: str, data: Record, actor: str) -> Record:
        with self._db(write=True) as db:
            return self._insert(db, uuid.uuid4().hex, title, data, actor)

    def get(self, matter_id: str, revision: int | None = None) -> Record:
        if revision is not None:
            _revision(revision)
        with self._db() as db:
            result = None
            for row in self._read(db, matter_id):
                if revision is None or row["revision"] == revision:
                    result = row
            if result is None:
                raise KeyError(matter_id)
            return result

    def history(self, matter_id: str) -> list[Record]:
        with self._db() as db:
            return [{k: v for k, v in row.items() if k != "data"} for row in self._read(db, matter_id)]

    def list_matters(self) -> list[Record]:
        with self._db() as db:
            results = []
            for (key,) in db.execute("SELECT id FROM heads UNION SELECT id FROM revisions"):
                for row in self._read(db, key):
                    latest = row
                results.append({k: v for k, v in latest.items() if k != "data"})
            return sorted(results, key=lambda r: (r["created_at"], r["id"]), reverse=True)

    def append(self, matter_id: str, expected: int, data: Record, actor: str) -> Record:
        _revision(expected)
        with self._db(write=True) as db:
            for row in self._read(db, matter_id):
                latest = row
            if latest["revision"] != expected:
                raise ConflictError("Stale matter revision")
            return self._insert(db, matter_id, latest["title"], data, actor, expected + 1, latest["sha256"])
