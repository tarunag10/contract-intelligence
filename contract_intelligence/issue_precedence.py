"""Deterministic grouping and precedence for overlapping contract findings.

The overlap rules here are structural prompts for human review. They are not
verified legal rules and do not decide liability or rights.
"""
from __future__ import annotations

from typing import Any

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
    "note": "Software check only. Not legal advice and not approval to sign, send, terminate, waive or pay.",
}
RISK_RANK = {"R0": 0, "R1": 1, "R2": 2, "R3": 3, "R4": 4}

# Each rule groups key aliases. Keys are matched exactly or by substring where
# noted in the rule. The descriptions are structural, not legal advice.
OVERLAP_RULES: list[dict[str, Any]] = [
    {
        "id": "indemnity_over_cap",
        "description": "An indemnity finding overlaps a liability cap finding; review whether the cap applies to the indemnity.",
        "left": ("risk.indemnity", "indemnity"),
        "right": ("risk.liability_cap", "liability_cap", "risk.cap", "liability cap"),
        "preferred": "left",
    },
    {
        "id": "exclusion_over_cap",
        "description": "A liability exclusion finding overlaps a liability cap finding; review the scope of each clause.",
        "left": ("risk.liability_exclusion", "liability_exclusion", "exclusion"),
        "right": ("risk.liability_cap", "liability_cap", "risk.cap", "liability cap"),
        "preferred": "left",
    },
    {
        "id": "notice_over_termination",
        "description": "A notice finding overlaps a termination finding; review whether notice is valid before termination.",
        "left": ("notice.method", "notice.deadline", "notice"),
        "right": ("termination.process", "termination.right", "termination", "breach_termination"),
        "preferred": "right",
    },
    {
        "id": "entire_agreement_over_incorporation",
        "description": "An entire agreement finding overlaps an incorporation finding; review which terms form the contract.",
        "left": ("clause.entire_agreement", "entire_agreement", "entire agreement"),
        "right": ("clause.incorporation", "incorporation", "incorporated terms"),
        "preferred": "left",
    },
    {
        "id": "duplicate_key",
        "description": "Two findings use the same issue key; review them together and keep source details.",
        "left": ("__same_key__",),
        "right": ("__same_key__",),
        "preferred": "risk",
    },
]


def _findings(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [f for f in payload if isinstance(f, dict)]
    if isinstance(payload, dict):
        for key in ("findings", "issues"):
            if isinstance(payload.get(key), list):
                return [f for f in payload[key] if isinstance(f, dict)]
        if isinstance(payload.get("handoffs"), list):
            out: list[dict[str, Any]] = []
            for handoff in payload["handoffs"]:
                if isinstance(handoff, dict) and isinstance(handoff.get("findings"), list):
                    out.extend(f for f in handoff["findings"] if isinstance(f, dict))
            return out
    return []


def _key(finding: dict[str, Any]) -> str:
    value = finding.get("key")
    return value.strip().lower() if isinstance(value, str) else ""


def _risk_levels(finding: dict[str, Any]) -> list[str]:
    levels: list[str] = []
    raw = finding.get("risk_levels")
    if isinstance(raw, list):
        levels.extend(str(x).upper() for x in raw if str(x).upper() in RISK_RANK)
    risk = finding.get("risk")
    if isinstance(risk, str) and risk.upper() in RISK_RANK:
        levels.append(risk.upper())
    return levels or ["R0"]


def _rank(finding: dict[str, Any]) -> int:
    return max(RISK_RANK.get(level, 0) for level in _risk_levels(finding))


def _matches(key: str, aliases: tuple[str, ...]) -> bool:
    if not key:
        return False
    for alias in aliases:
        if alias == "__same_key__":
            continue
        lowered = alias.lower()
        if key == lowered or lowered in key or key in lowered:
            return True
    return False


def _rule_matches(rule: dict[str, Any], left_key: str, right_key: str) -> bool:
    if rule["id"] == "duplicate_key":
        return bool(left_key) and left_key == right_key
    return (
        (_matches(left_key, rule["left"]) and _matches(right_key, rule["right"]))
        or (_matches(left_key, rule["right"]) and _matches(right_key, rule["left"]))
    )


def resolve_issues(payload: Any) -> dict[str, Any]:
    """Group overlapping findings and choose one stable primary per group.

    Selection uses risk rank (R4 highest) and then original order. Every
    original finding is kept in full inside the group or ungrouped list.
    """
    findings = _findings(payload)
    n = len(findings)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    pair_rule: dict[tuple[int, int], dict[str, Any]] = {}
    keys = [_key(f) for f in findings]
    for i in range(n):
        for j in range(i + 1, n):
            for rule in OVERLAP_RULES:
                if _rule_matches(rule, keys[i], keys[j]):
                    union(i, j)
                    pair_rule.setdefault((i, j), rule)
                    break

    groups_idx: dict[int, list[int]] = {}
    for i in range(n):
        groups_idx.setdefault(find(i), []).append(i)

    groups: list[dict[str, Any]] = []
    ungrouped: list[dict[str, Any]] = []
    for root in sorted(groups_idx):
        members = sorted(groups_idx[root])
        if len(members) == 1:
            ungrouped.append(findings[members[0]])
            continue
        applied: list[dict[str, Any]] = []
        for a in members:
            for b in members:
                if a < b and (a, b) in pair_rule:
                    rule = pair_rule[(a, b)]
                    if rule not in applied:
                        applied.append(rule)
        # Pick the primary by highest risk rank, then original order. If a
        # rule names a preferred side with equal risk, prefer that side.
        best = members[0]
        for idx in members[1:]:
            if _rank(findings[idx]) > _rank(findings[best]):
                best = idx
        best_rank = _rank(findings[best])
        tied = [idx for idx in members if _rank(findings[idx]) == best_rank]
        if len(tied) > 1:
            for rule in applied:
                chosen = None
                if rule["id"] == "duplicate_key":
                    chosen = min(tied)
                elif rule["preferred"] == "left":
                    lefts = [idx for idx in tied if _matches(keys[idx], rule["left"])]
                    chosen = min(lefts) if lefts else None
                elif rule["preferred"] == "right":
                    rights = [idx for idx in tied if _matches(keys[idx], rule["right"])]
                    chosen = min(rights) if rights else None
                if chosen is not None:
                    best = chosen
                    break
        related = [
            {
                "finding": findings[idx],
                "role": "related",
                "reason": "; ".join(rule["description"] for rule in applied if _matches(keys[idx], rule["left"]) or _matches(keys[idx], rule["right"])),
            }
            for idx in members
            if idx != best
        ]
        groups.append(
            {
                "primary": findings[best],
                "primary_index": best,
                "related": related,
                "rules": [{"id": rule["id"], "description": rule["description"]} for rule in applied],
                "rationale": "; ".join(rule["description"] for rule in applied),
                "risk_rank": best_rank,
                "review_status": "unverified_at_point_of_use",
                "note": "Structural grouping only. A qualified reviewer decides the legal effect.",
            }
        )

    groups.sort(key=lambda g: g["primary_index"])
    counts = {
        "input_findings": n,
        "groups": len(groups),
        "ungrouped": len(ungrouped),
        "related": sum(len(g["related"]) for g in groups),
    }
    return {
        "status": "review_required" if groups else "ok",
        "groups": groups,
        "ungrouped": ungrouped,
        "counts": counts,
        "rules_unverified": True,
        "rule_count": len(OVERLAP_RULES),
        "note": "Overlap rules are structural examples and are not verified legal rules.",
        **DRAFT_FLAGS,
    }
