"""Exact three-way comparison for the fixed, single-schedule M01 text fixture."""
from __future__ import annotations

import hashlib
from itertools import zip_longest
from typing import Any

from .services_pack import assemble_pack

# Derive structure from the compiler rather than trusting any incoming round.
# These dummy answers do not supply commercial values for comparison.
_LAYOUT = {doc: text.splitlines() for doc, text in assemble_pack({
    "customer": "Sample A", "supplier": "Sample B", "start_date": "2000-01-01",
    "monthly_fee_gbp": 1, "term_months": 1,
}).items()}
_VERSIONS = ("v1", "v2", "v3")
_ALLOWED = {"v2": {"MSA:8.1"}, "v3": {"MSA:8.1", "SLA:2.2"}}


def _inventory(version: str, pack: dict[str, str], blockers: list[str]) -> dict[str, list[str]]:
    if (not isinstance(pack, dict) or len(pack) > 64
            or any(not isinstance(doc, str) or not doc or len(doc) > 128 or not isinstance(text, str)
                   for doc, text in pack.items())
            or sum(map(len, pack.values())) > 2_000_000):
        raise ValueError("Expected a bounded M01 text pack")
    for doc in sorted(_LAYOUT.keys() - pack.keys()):
        blockers.append(f"{version} missing document {doc}")
    for doc in sorted(pack.keys() - _LAYOUT.keys()):
        blockers.append(f"{version} unexpected document {doc}")
    raw = {doc: text.splitlines(keepends=True) for doc, text in pack.items()}
    if sum(map(len, raw.values())) > 10_000:
        raise ValueError("Too many lines in M01 text pack")
    for doc, expected in _LAYOUT.items():
        if doc not in raw:
            continue
        lines = raw[doc]
        if len(lines) != len(expected):
            blockers.append(f"{version} {doc} line count changed")
        if not lines or lines[0] != expected[0] + "\n":
            blockers.append(f"{version} {doc} heading changed")
        for index, template in enumerate(expected[1:], 1):
            label = template.split(" ", 1)[0]
            suffix = "\n" if index < len(expected) - 1 else ""
            # A target only authorises its body. All numbering and line endings are fixed.
            line = lines[index] if index < len(lines) else ""
            body = line.splitlines()[0] if line else ""
            prefix = label + " "
            if line != body + suffix or not body.startswith(prefix) or not body[len(prefix):].strip():
                blockers.append(f"{version} {doc}:{label} missing or malformed at line {index + 1}")
    return raw


def _state(original: str, offer: str, counter: str) -> str:
    if offer == original:
        return "new"
    if counter == original:
        return "reverted"
    if counter == offer:
        return "retained"
    return "countered"


def compare_rounds(v1: dict[str, str], v2: dict[str, str], v3: dict[str, str]) -> dict[str, Any]:
    """Return textual evidence only. Any blocker prevents safe positional consolidation.

    The caller must separately authenticate v1 and assess legal interactions.
    Pairwise evidence preserves even malformed or unaligned changes.
    """
    packs = dict(zip(_VERSIONS, (v1, v2, v3), strict=False))
    blockers: list[str] = []
    raw = {v: _inventory(v, pack, blockers) for v, pack in packs.items()}
    hashes = {v: {doc: hashlib.sha256(text.encode("utf-8")).hexdigest() for doc, text in pack.items()}
              for v, pack in packs.items()}
    comparisons: dict[str, list[dict[str, Any]]] = {}
    for first, last in (("v1", "v2"), ("v1", "v3"), ("v2", "v3")):
        evidence: list[dict[str, Any]] = []
        for doc in sorted(raw[first].keys() | raw[last].keys()):
            before = raw[first].get(doc, [])
            after = raw[last].get(doc, [])
            for n, (a, b) in enumerate(zip_longest(before, after), 1):
                if a != b:
                    evidence.append({"document": doc, "line": n, "before": a, "after": b})
        comparisons[f"{first}_to_{last}"] = evidence

    changes = []
    for doc, layout in _LAYOUT.items():
        if any(doc not in raw[v] for v in _VERSIONS):
            continue
        for index, template in enumerate(layout[1:], 1):
            number = template.split(" ", 1)[0]
            unit = f"{doc}:{number}"
            if any(index >= len(raw[v][doc]) or not raw[v][doc][index].startswith(number + " ") for v in _VERSIONS):
                continue  # Shape blocker already recorded. Do not guess which line moved.
            lines = {v: raw[v][doc][index].splitlines()[0] for v in _VERSIONS}
            if lines["v1"] == lines["v2"] == lines["v3"]:
                continue
            for version, allowed in _ALLOWED.items():
                if lines[version] != lines["v1"] and unit not in allowed:
                    blockers.append(f"{version} unexpected change to {unit}")
            changes.append({"unit": unit, **lines, "state": _state(lines["v1"], lines["v2"], lines["v3"])})
    return {"changes": changes, "blockers": blockers, "comparisons": comparisons, "hashes": hashes}
