"""Optional SQLCipher-backed local workspace. No automatic plaintext conversion."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .workspace_store import Store


def _driver() -> Any:
    try:
        import sqlcipher3  # type: ignore[import-untyped]
    except (ImportError, OSError):
        raise ImportError("Live encryption requires sqlcipher3 with SQLCipher 4 and set_key support") from None
    return sqlcipher3


def _require_cipher(db: Any) -> None:
    version = db.execute("PRAGMA cipher_version").fetchone()
    if not version or not str(version[0]).startswith("4.") or not callable(getattr(db, "set_key", None)):
        raise ValueError("SQLCipher 4 with native key support is required")


class _EncryptedStore(Store):
    _filename = "workspace.sqlcipher"
    _other_format = "workspace.sqlite3"

    def __init__(self, root: Path, password: str, create_version: int):
        self._driver = _driver()
        self._driver_error = self._driver.Error
        # Verify the optional binding before creating anything at the destination.
        try:
            probe = self._driver.connect(":memory:")
            try:
                _require_cipher(probe)
            finally:
                probe.close()
        except self._driver_error:
            raise ValueError("SQLCipher driver unavailable") from None
        self._password = password.encode("utf-8")
        super().__init__(root, _create_version=create_version)

    def _connect(self) -> Any:
        db = self._driver.connect(self.path.as_uri() + "?mode=rw", uri=True, isolation_level=None)
        try:
            db.set_key(self._password)
            _require_cipher(db)
            db.execute("PRAGMA temp_store=MEMORY")
            # SQLCipher defers passphrase validation until the first page is read.
            db.execute("SELECT count(*) FROM sqlite_master").fetchone()
            db.row_factory = self._driver.Row
            return db
        except BaseException:
            db.close()
            raise


def open_encrypted(root: Path, password: str, *, _create_version: int = 2) -> Store:
    """Open a private, native SQLCipher workspace or fail without trying SQLite."""
    if (not isinstance(password, str) or not 12 <= len(password) <= 1024 or not password.strip()
            or "\x00" in password or re.fullmatch(r"[xX]'[0-9A-Fa-f]+'", password)):
        raise ValueError("Use a nonblank text passphrase of 12 to 1024 characters")
    return _EncryptedStore(root, password, _create_version)
