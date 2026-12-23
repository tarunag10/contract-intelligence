"""Opt-in transport checks of fixed public research links. No matter inputs."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request
from typing import Any

from .counsel import _CHECKS
from .jurisdiction import MODULES, _impact
from .validation import load_json_file_strict

_MAX = 12 * 1024 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _fetch(url: str) -> bytes:
    if urllib.parse.urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": "ContractIntelligence/1 (source monitoring)"})
    with opener.open(request, timeout=12) as response:
        if response.status != 200 or response.geturl() != url or response.headers.get("Content-Range"):
            raise ValueError("Unexpected response")
        data = response.read(_MAX + 1)
        if response.headers.get("Content-Length") and len(data) != int(response.headers["Content-Length"]):
            raise ValueError("Partial response")
        return data


def scan(ids: list[str], baseline: dict[str, str], *, allow_network: bool = False, fetch=_fetch) -> dict[str, Any]:
    if type(allow_network) is not bool:
        raise ValueError("Network permission must be boolean")
    if not ids or any(key not in MODULES for key in ids) or len(set(ids)) != len(ids):
        raise ValueError("Select distinct registered jurisdictions")
    if not isinstance(baseline, dict) or not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in baseline.values()):
        raise ValueError("Expected an object of reviewed fingerprints")
    rows: list[dict[str, Any]] = []
    candidates: dict[str, str] = {}
    cache: dict[str, bytes] = {}
    for key in ids:
        module = MODULES[key]
        links = [(module["url"], module["pinpoint"])]
        if key in _CHECKS:
            links.append((_CHECKS[key][3], _CHECKS[key][2]))
        for index, (link, pinpoint) in enumerate(links):
            source = f"{key}.{index}"
            url = urllib.parse.urldefrag(link)[0]
            state = "offline"
            if allow_network:
                try:
                    if url not in cache:
                        cache[url] = fetch(url)
                    data = cache[url]
                    start = data[:8192].lower()
                    if (not 256 <= len(data) <= _MAX or not (data.startswith(b"%PDF-") or b"<html" in start)
                            or any(x in start for x in (b"captcha", b"just a moment", b"access denied", b"request blocked"))):
                        raise ValueError("Unsupported or incomplete resource")
                    fingerprint = sha256(link.encode() + b"\0" + pinpoint.encode() + b"\0" + data).hexdigest()
                    candidates[source] = fingerprint
                    state = ("unreviewed" if source not in baseline else
                             "unchanged_bytes" if fingerprint == baseline[source] else "changed")
                except (OSError, ValueError, HTTPException, EOFError):
                    state = "unavailable"
            rows.append({"id": source, "link": link, "pinpoint": pinpoint, "state": state,
                         "previous": baseline.get(source), "observed": candidates.get(source),
                         "impact": _impact(key), "review": module["instruction"]})
    blockers = [row["id"] + " " + row["state"] for row in rows if row["state"] != "unchanged_bytes"]
    blockers.extend("unobserved " + key for key in sorted(set(baseline) - {row["id"] for row in rows}))
    return {"status": "blocked" if blockers else "unchanged_bytes", "blockers": blockers,
            "checked_at": datetime.now(timezone.utc).isoformat(), "rows": rows, "candidate_pins": candidates,
            "current_law_verified": False, "legal_approval": False, "automatic_updates": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+", choices=list(MODULES))
    parser.add_argument("--allow-network", action="store_true")
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    try:
        result = scan(args.ids, load_json_file_strict(args.baseline) if args.baseline else {}, allow_network=args.allow_network)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
