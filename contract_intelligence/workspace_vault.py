"""Optional password-encrypted backups of local revision histories only."""
from __future__ import annotations

import hashlib
import io
import os
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .validation import load_json_strict
from .workspace_admin import _audit, _copy, _existing, _fresh
from .workspace_store import Store, _SCHEMAS, _canonical, _private, _safe_path, _schema_version

_MAGIC = b"M01-VAULT-1\x00"
_SALT, _NONCE, _TAG = 16, 12, 16
_HEADER = len(_MAGIC) + _SALT + _NONCE
_LIMIT = 64 * 1024 * 1024
_FILE = "workspace.vault"


def _cipher(password: str, salt: bytes) -> Any:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

    if not isinstance(password, str) or not 12 <= len(password) <= 1024 or not password.strip():
        raise ValueError("Use a nonblank passphrase of 12 to 1024 characters")
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode("utf-8"))
    return AESGCM(key)


def _summary(version: int, matters: int, revisions: int, envelope: bytes) -> dict[str, Any]:
    return {"format": "M01-VAULT-1", "schema": version, "matters": matters, "revisions": revisions,
            "sha256": hashlib.sha256(envelope).hexdigest()}


def seal(root: Path | Store, destination: Path, password: str) -> dict[str, Any]:
    """Read verified revisions in one transaction and publish ciphertext only."""
    store = root if isinstance(root, Store) else _existing(root)
    salt, nonce = secrets.token_bytes(_SALT), secrets.token_bytes(_NONCE)
    cipher = _cipher(password, salt)
    header = _MAGIC + salt + nonce
    body = io.BytesIO()
    matters = revisions = 0
    with store._db() as db:
        version = _schema_version(db)
        body.write(f"{version}\n".encode())
        for (key,) in db.execute("SELECT id FROM heads UNION SELECT id FROM revisions ORDER BY id"):
            matters += 1
            for record in Store._read(db, key):
                line = _canonical(record).encode() + b"\n"
                if body.tell() + len(line) > _LIMIT:
                    raise ValueError("Workspace exceeds encrypted snapshot limit")
                body.write(line)
                revisions += 1
    envelope = header + cipher.encrypt(nonce, body.getvalue(), header)
    body.close()
    target = _fresh(store.root, destination)
    path = target / _FILE
    with open(path, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as stream:
        stream.write(envelope)
        stream.flush()
        os.fsync(stream.fileno())
    if _read_envelope(target) != envelope:
        raise ValueError("Encrypted snapshot verification failed")
    return _summary(version, matters, revisions, envelope)


def _read_envelope(root: Path) -> bytes:
    _safe_path(root)
    path = root / _FILE
    try:
        _private(root, directory=True)
        _private(path)
        with open(path, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as stream:
            if os.fstat(stream.fileno()).st_size > _HEADER + _LIMIT + _TAG:
                raise ValueError("Encrypted backup too large")
            envelope = stream.read(_HEADER + _LIMIT + _TAG + 1)
    except OSError as exc:
        raise ValueError("Encrypted backup unavailable") from exc
    if not envelope.startswith(_MAGIC) or not _HEADER + _TAG < len(envelope) <= _HEADER + _LIMIT + _TAG:
        raise ValueError("Invalid encrypted backup format")
    return envelope


def _rebuild(db: sqlite3.Connection, data: bytes) -> int:
    """Read plain JSON records into a trusted in-memory schema. Never execute backup SQL."""
    stream = io.BytesIO(data)
    schema = stream.readline(3)
    if schema not in (b"1\n", b"2\n"):
        raise ValueError("Unsupported encrypted backup schema")
    version = int(schema)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA temp_store=MEMORY")
    for sql in _SCHEMAS[version].values():
        db.execute(sql)
    for line in stream:
        row = load_json_strict(line.decode())
        if (not isinstance(row, dict) or set(row) != {"id", "revision", "title", "actor", "created_at", "data", "sha256"}
                or type(row["revision"]) is not int or not 0 < row["revision"] < 2**63
                or not isinstance(row["data"], dict)
                or any(not isinstance(row[k], str) for k in ("id", "actor", "created_at", "title", "sha256"))):
            raise ValueError("Invalid backup revision")
        db.execute("INSERT INTO revisions VALUES (:id,:revision,:title,:actor,:created_at,:data,:sha256)",
                   dict(row, data=_canonical(row["data"])))
        db.execute("INSERT OR REPLACE INTO heads VALUES (:id,:revision,:sha256)", row)
    return version


def unseal(root: Path, destination: Path, password: str, *, live_password: str | None = None) -> dict[str, Any]:
    """Authenticate and validate before creating a fresh workspace in the explicitly requested mode."""
    from cryptography.exceptions import InvalidTag

    source = Path(root).absolute()
    envelope = _read_envelope(source)
    header = envelope[:_HEADER]
    cipher = _cipher(password, header[len(_MAGIC):-_NONCE])
    try:
        plaintext = cipher.decrypt(header[-_NONCE:], envelope[_HEADER:], header)
    except InvalidTag:
        raise ValueError("Cannot authenticate encrypted backup") from None
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            version = _rebuild(db, plaintext)
            counts = _audit(db)
            if live_password is None:
                store = Store(_fresh(source, destination), _create_version=version)
            else:
                from .live_store import open_encrypted
                store = open_encrypted(_fresh(source, destination), live_password, _create_version=version)
            with store._db(write=True) as restored:
                if _copy(db, restored) != counts or _audit(restored) != counts:
                    raise ValueError("Restore verification failed")
    except sqlite3.Error as exc:
        raise ValueError("Invalid encrypted backup data") from exc
    return _summary(version, *counts, envelope)
