"""Read-only source monitoring. A hash change is a review trigger, not a rule update."""
from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .validation import load_json_file_strict

ALLOWED_HOST_SUFFIXES = (
    "legislation.gov.uk",
    "nationalarchives.gov.uk",
    "findcaselaw.nationalarchives.gov.uk",
    "justice.gov.uk",
    "gov.uk",
    "ico.org.uk",
    "cma.gov.uk",
)

DEFAULT_TIMEOUT = 15


def _host_allowed(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    for suffix in ALLOWED_HOST_SUFFIXES:
        if host == suffix or host.endswith("." + suffix):
            return True
    return False


def _fingerprint(url: str, body: bytes) -> str:
    digest = hashlib.sha256(body).hexdigest()
    return hashlib.sha256(f"{url}\n{digest}".encode("utf-8")).hexdigest()


def _default_fetcher(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "contract-intelligence-source-watch/1.0 (read-only)"})
    with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:  # noqa: S310 - host checked before call
        return response.read(2 * 1024 * 1024)


def watch_sources(
    source_index_path: str | Path,
    *,
    allow_network: bool = False,
    cache_dir: str | Path = ".source-watch-cache",
    fetcher: Callable[[str], bytes] | None = None,
) -> dict[str, Any]:
    """Check source fingerprints. Offline by default; never edits rules."""
    path = Path(source_index_path)
    data = load_json_file_strict(path)
    sources = data if isinstance(data, list) else data.get("sources", []) if isinstance(data, dict) else []
    if not isinstance(sources, list):
        raise ValueError("source index must be a list or contain a sources list")
    cache = Path(cache_dir)
    fetch = fetcher or _default_fetcher
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    checked = 0
    for source in sources:
        if not isinstance(source, dict):
            continue
        sid = source.get("id")
        url = source.get("url")
        if not isinstance(sid, str) or not isinstance(url, str):
            continue
        if not allow_network:
            skipped.append({"id": sid, "reason": "offline_default"})
            continue
        if not _host_allowed(url):
            skipped.append({"id": sid, "reason": "host_not_allowlisted"})
            continue
        cache_file = cache / f"{hashlib.sha256(sid.encode('utf-8')).hexdigest()}.json"
        previous = None
        if cache_file.is_file():
            try:
                previous = load_json_file_strict(cache_file).get("fingerprint")
            except (OSError, ValueError):
                previous = None
        try:
            body = fetch(url)
        except Exception as exc:  # noqa: BLE001 - network boundary
            skipped.append({"id": sid, "reason": f"fetch_error:{type(exc).__name__}"})
            continue
        checked += 1
        current = _fingerprint(url, body)
        cache.mkdir(parents=True, exist_ok=True)
        temp = cache_file.with_suffix(".tmp")
        temp.write_text(
            json.dumps({"source_id": sid, "url": url, "fingerprint": current}, indent=2) + "\n",
            encoding="utf-8",
        )
        temp.replace(cache_file)
        if previous is None:
            candidates.append({"source_id": sid, "url": url, "change": "baseline_recorded"})
        elif previous != current:
            candidates.append({"source_id": sid, "url": url, "change": "content_fingerprint_changed"})
    return {
        "mode": "network_read_only" if allow_network else "offline",
        "network_used": bool(allow_network and checked),
        "checked": checked,
        "source_count": len([s for s in sources if isinstance(s, dict)]),
        "candidates": candidates,
        "skipped": skipped,
        "rule_updates_applied": False,
        "note": "Source monitoring is read-only. A fingerprint change is a review trigger, not a legal update. Use detect -> research -> approve -> publish with a qualified reviewer.",
        "human_review_required": True,
    }
