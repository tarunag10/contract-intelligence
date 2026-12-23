"""Offline, source-anchored commercial review of supplied services contract text."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import re
from typing import Any

from .clause_dependencies import clause_impact, _units
from .commercial_signals import INJECTION, SIGNALS, drafting_family, exclusive_credit
from .negotiation import negotiate_cap
from .readiness import BLOCKED, DRAFT
from .role_library import LIBRARY, role_options
from .services_workflow import FLAGS
from .term_logic import compare_terms

_CAP = ("The Supplier's total aggregate liability under this Agreement shall not exceed "
        "the Charges actually paid in the twelve months preceding the event giving rise to the claim.")
_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
_HIGH = {"PB-LIAB-CAP", "PB-INDEMNITY-IP", "PB-INCIDENT", "PB-SUSPEND", "PB-TRAINING", "PB-TERMINATION-BREACH"}
_PAID = re.compile(r"\b(?:fees|charges) (?:actually )?paid\b", re.I)
_CAP_MARKER = re.compile(r"\b(?:cap(?:ped)?|limit(?:ed)?|exceed|maximum|aggregate|uncapped|unlimited)\b", re.I)
# Presence suggests issues to reconcile. It does not establish which term prevails.
_PAIRS = (
    ("cap_indemnity", "LIAB-CAP", "INDEMNITY-IP",
     "Test whether defence costs and indemnity payments consume the same pool. Make any separate limit explicit."),
    ("cap_credits", "LIAB-CAP", "CREDIT",
     "Specify whether credits reduce the loss or erode the aggregate. Applying both adjustments may count the same credit twice."),
    ("credits_termination", "CREDIT", "CHRONIC",
     "Check whether the credit wording displaces the right to exit after persistent failure. Preserve a separate termination route."),
    ("dispute_suspension", "DISPUTE", "SUSPEND",
     "Separate disputed charges from overdue undisputed debt before suspension. Protect data access while the dispute is resolved."),
    ("ip_licence", "IP", "LICENCE",
     "Reconcile ownership with the licence to embedded materials. Check whether a replacement provider can maintain the work."),
    ("exit_deletion", "EXIT", "RETURN",
     "Sequence export, verification and erasure. Immediate deletion can frustrate migration."),
    ("acceptance_payment", "ACCEPT", "PAYMENT",
     "Compare the invoice trigger with successful testing. Identify any sums payable before defects can be rejected."),
    ("processing_training", "DATA-PROCESSING", "TRAINING",
     "Check whether training reuses data outside the documented purpose. Separate any additional permission."),
    ("outsourced_security", "SECURITY", "SUBCONTRACT",
     "Check which controls bind subcontractors and which party remains responsible for incident response."),
    ("warranty_cure", "WARRANTY", "CURE",
     "Compare the warranty period and correction timetable. Avoid losing the remedy while a reported defect is being repaired."),
)


def _example() -> dict[str, Any]:
    return {"action": "review", "role": "customer", "objective": "Protect early recovery and preserve an exit for repeated failures.",
            "expected": ["MSA", "SLA"],
            "scenario": {"paid_gbp": 10000, "floor_gbp": 60000, "claim_gbp": 80000, "prior_gbp": 0},
            "documents": [
                {"id": "MSA", "version": "v1", "text": '1.1 "Charges" means the monthly service fees.\n8.1 ' + _CAP +
                 "\n8.2 The Supplier shall indemnify the Customer for third-party IP infringement."},
                {"id": "SLA", "version": "v1", "text": "2.2 Service credits are the sole and exclusive remedy for downtime."
                 "\n3.1 The Customer may terminate for repeated service failures."}]}


def _inputs(payload, blockers):
    required = {"action", "role", "objective", "documents"}
    if (not isinstance(payload, dict) or not required <= payload.keys() <= required | {"expected", "scope", "scenario"}
            or payload["action"] != "review" or payload["role"] not in ("supplier", "customer")):
        raise ValueError("Supply a commercial review request with an explicit customer or supplier role")
    objective = payload["objective"]
    if not isinstance(objective, str) or not objective.strip() or len(objective) > 500 or not objective.isprintable():
        raise ValueError("Supply a concise, single-line objective")
    docs = payload["documents"]
    if not isinstance(docs, list) or not 1 <= len(docs) <= 32:
        raise ValueError("Supply 1 to 32 documents")
    counts: Counter[str] = Counter()
    total = 0
    for doc in docs:
        keys = {"id", "version", "text"}
        if (not isinstance(doc, dict) or not keys <= doc.keys() <= keys | {"sha256"}
                or not all(isinstance(v, str) for v in doc.values())
                or not _ID.fullmatch(doc["id"]) or not _ID.fullmatch(doc["version"])):
            raise ValueError("Supply document id, version, text and optional sha256")
        total += len(doc["text"])
        counts[doc["id"]] += 1
    if total > 500_000:
        raise ValueError("Commercial review text limit exceeded")
    expected = payload.get("expected", list(counts))
    if (not isinstance(expected, list) or not 1 <= len(expected) <= 64
            or not all(isinstance(x, str) and _ID.fullmatch(x) for x in expected) or len(set(expected)) != len(expected)):
        raise ValueError("Specify unique expected document IDs")
    scope = payload.get("scope", [])
    if "scope" in payload and (not isinstance(scope, list) or not 1 <= len(scope) <= 128
                               or not all(isinstance(x, str) and 0 < len(x) <= 128 for x in scope)
                               or len(set(scope)) != len(scope)):
        raise ValueError("Specify distinct requested units")
    sources = {}
    excluded = []
    for doc in docs:
        name, text = doc["id"], doc["text"]
        digest = hashlib.sha256(text.encode()).hexdigest()
        reason = None
        if counts[name] > 1:
            reason = "duplicate_document"
        elif name not in expected:
            reason = "unexpected_document"
        elif not text.strip() or "\x00" in text:
            reason = "unreadable"
        elif digest != doc.get("sha256", digest):
            reason = "hash_mismatch"
        if reason:
            blockers.append(f"{reason}: {name}")
            excluded.append({"document_id": name, "version": doc["version"], "sha256": digest,
                             "state": reason, "start": 0, "end": len(text), "unit": None})
        else:
            sources[name] = dict(doc, sha256=digest)
    for name in expected:
        if name not in counts:
            blockers.append(f"missing_document: {name}")
            excluded.append({"document_id": name, "state": "missing", "unit": None})
    return sources, excluded, scope


def _inventory(sources, blockers):
    if not sources:
        return [], []
    first = _units(next(iter(sources.values())))[0]["id"]
    graph = clause_impact({"documents": list(sources.values()), "expected": list(sources),
                           "terms": [], "changed": [first]})
    for item in graph["findings"]:
        if item["code"] in {"no_headings", "unknown_change"}:
            continue  # Allow a standalone unnumbered clause as a preamble.
        ref = item.get("unit") or item.get("source") or item.get("path", ["?"])[0]
        blockers.append(f"{item['code']}: {ref} {item.get('token', '')}".rstrip())
    if len(graph["units"]) > 2000:
        raise ValueError("Split the pack into smaller reviews")
    return graph["units"], graph["edges"]


def _evidence(unit, text, match, content_start):
    # Anchor the quote on the matching expression, including where it falls after 500 characters.
    offset = max(unit["start"], min(unit["end"] - 500, content_start + match.start() - 100))
    quote = text[offset:min(unit["end"], offset + 500)]
    return {**{k: unit[k] for k in ("document_id", "version", "sha256")},
            "unit": unit["id"], "quote": quote, "start": offset, "end": offset + len(quote)}


def _pairs(index):
    pairs = []
    for code, left, right, message in _PAIRS:
        a, b = index["PB-" + left], list(index["PB-" + right])
        if code == "credits_termination":
            b += index["PB-TERMINATION-BREACH"]
        if a and b:
            pairs.append({"code": code, "units": list(dict.fromkeys(a + b)), "message": message})
    return pairs


def _draft(issue, line, heading, role, cap):
    family = issue["clause_id"]
    options = role_options(family, role)
    clause = options["wording"]
    if family == "PB-LIAB-CAP" and cap:
        options = cap
        clause = cap["wording"].split(" ", 1)[1]
    elif family == "PB-CREDIT" and exclusive_credit(line):
        clause = ("Service credits shall reduce damages only for the same loss and shall not limit any right to terminate."
                  if role == "customer" else
                  "Credits are the sole financial remedy for the same availability shortfall, without prejudice to express termination rights.")
    replacement = heading + clause
    return {"issue_id": issue["id"], "unit": issue["unit"], "clause_id": family,
            "before": line, "replacement": replacement, "preferred": options["preferred"],
            "rationale": options["rationale"], "acceptable": options["acceptable"],
            "fallback": options["fallback"], "concession": options["concession_sought"],
            "escalation": options["walk_away"], "illustrative": True}


def review(payload: dict[str, Any]) -> dict[str, Any]:
    """Surface issues and draft alternatives without applying any change to the source."""
    if payload == {"action": "example"}:
        return _example()
    blockers: list[str] = []
    sources, coverage, scope = _inputs(payload, blockers)
    role, objective = payload["role"], payload["objective"]
    scenario = payload.get("scenario")
    cap = None
    if "scenario" in payload:
        if not isinstance(scenario, dict) or "role" in scenario:
            raise ValueError("Supply only the four whole-pound scenario amounts")
        cap = negotiate_cap(dict(scenario, role=role))
    units, references = _inventory(sources, blockers)
    counts = Counter(u["id"] for u in units)
    for key in scope:
        if counts[key] != 1:
            blockers.append(f"unknown_scope: {key}")
    issues: list[dict[str, Any]] = []
    index: dict[str, list[str]] = defaultdict(list)
    candidates = {}
    manual_drafting = []
    objective_signals = {k for k, pattern in SIGNALS.items() if pattern.search(objective)}
    if re.search(r"\b(?:recover\w*|cap|exposure)\b", objective, re.I):
        objective_signals.add("PB-LIAB-CAP")
    cap_units = []
    matched_caps = set()
    for unit in units:
        text = sources[unit["document_id"]]["text"]
        key = unit["id"]
        original = text[unit["start"]:unit["end"]].rstrip("\r\n")
        content = text[unit["body_start"]:unit["end"]].strip()
        body = text[unit["body_start"]:unit["end"]]
        content_start = unit["body_start"] + len(body) - len(body.lstrip())
        heading = text[unit["start"]:content_start]
        row = {k: unit[k] for k in ("document_id", "version", "sha256", "start", "end")}
        row.update(unit=key, state="manual", clause_ids=[])
        coverage.append(row)
        if INJECTION.search(original):
            blockers.append(f"embedded_instruction: {key}")
            row["state"] = "quarantined"
            continue
        if counts[key] != 1:
            row["state"] = "ambiguous"
            continue
        if not content and unit["kind"] == "clause":
            blockers.append(f"empty_clause: {key}")
            continue
        matches = {k: m for k, pattern in SIGNALS.items() if (m := pattern.search(content))}
        if "PB-LIAB-CAP" in matches and _CAP_MARKER.search(content):
            cap_units.append(key)
            if content == _CAP:
                matched_caps.add(key)
        if "PB-INDEMNITY-IP" in matches and not re.search(r"\b(?:IP|intellectual property|infringement|patent|copyright)\b", content, re.I):
            # Do not turn a general indemnity into an IP defence mechanism.
            del matches["PB-INDEMNITY-IP"]
            blockers.append(f"indemnity_scope: {key} needs a separate check of covered claims and cap treatment")
        for family, match in matches.items():
            if len(issues) >= 1000:
                raise ValueError("Too many review signals. Split the pack by transaction.")
            index[family].append(key)
            options = LIBRARY[family]
            focus = family in objective_signals
            exclusive = family == "PB-CREDIT" and exclusive_credit(content)
            paid = family == "PB-LIAB-CAP" and bool(_PAID.search(content))
            observation = f"Review {options['title']} against the transaction."
            consequence = options["condition"]
            if paid:
                observation = "Check the paid-fee basis and measurement date before accepting the liability ceiling."
                consequence = ("Early failure may leave little capacity to fund a replacement." if role == "customer" else
                               "A rolling reference event may reopen exposure unless one shared limit is clearly defined.")
            if exclusive:
                observation = "Check whether the remedy restriction also cuts across termination or damages."
                consequence = ("A credit may cover only a fraction of disruption costs." if role == "customer" else
                               "A broad exclusion may undermine an agreed exit right and make the remedy difficult to negotiate.")
            need = options["asks"][role]
            evidence = _evidence(unit, text, match, content_start)
            issues.append({"id": f"I{len(issues)+1}", "unit": key, "clause_id": family,
                           "priority": "R3" if family in _HIGH or exclusive or focus else "R2",
                           "issue": observation, "impact": consequence + f" For the {role}, test {need}.",
                           "objective_match": focus, "evidence": [evidence]})
        if matches:
            row.update(state="flagged", clause_ids=list(matches))
            selected = drafting_family(content, set(matches), content == _CAP)
            if (selected and unit["kind"] in {"clause", "preamble"} and len(original) <= 2000
                    and len(original.splitlines()) == 1):
                candidates[key] = (original, heading, selected)
            elif not scope:
                manual_drafting.append(key)
    if len(cap_units) > 1:
        blockers.append("ambiguous_cap: reconcile competing limits and any distinct subcaps before redrafting")
    if cap and (len(matched_caps) != 1 or len(cap_units) != 1):
        blockers.append("scenario_unmatched: this calculation requires the exact supported aggregate paid-fee provision")
        cap = None
    if cap and cap["calculations"]["paid_only"]["prior_excess_gbp"]:
        blockers.append("prior_excess: reconcile prior use against the current pool")
    timing = compare_terms(sources, coverage, role)
    for conflict in timing:
        blockers.append("timing_review: " + conflict["message"])
    interactions = _pairs(index)
    issues.sort(key=lambda i: (not i["objective_match"], i["priority"] != "R3",
                               i["clause_id"] not in {"PB-LIAB-CAP", "PB-CREDIT", "PB-DISPUTE", "PB-INDEMNITY-IP"}))
    decisions = ["Confirm the mandate, dependencies and any exceptions with the represented party before offering terms.",
                 "Check party names, defined terms, governing law and current authority separately."]
    if cap:
        decisions.extend(cap["warnings"])
    recommendations = []
    handled = set()
    for issue in issues:
        key = issue["unit"]
        if blockers or key in handled or (scope and key not in scope) or key not in candidates:
            continue
        original, heading, selected = candidates[key]
        if issue["clause_id"] != selected:
            continue
        draft = _draft(issue, original, heading, role, cap if key in matched_caps else None)
        if draft["replacement"] != original:
            recommendations.append(draft)
        handled.add(key)
    if manual_drafting:
        decisions.append("Draft manually to preserve the obligor, qualifications and linked duties: "
                         + ", ".join(manual_drafting))
    if recommendations:
        decisions.append("Each alternative is illustrative. Reconcile any new numbers or defined terms with the brief and check retained protections.")
    if scope:
        for key in scope:
            if key not in handled:
                decisions.append(f"{key} requires manual drafting. No alternative was selected.")
    display = objective if len(objective.split()) <= 30 else " ".join(objective.split()[:30]) + "…"
    summary = f"Representing the {role}. Objective: {display}"
    if blockers:
        summary += f" Resolve {len(set(blockers))} blocker(s) before redrafting."
    elif issues:
        summary += f" Start with {issues[0]['unit']}. {issues[0]['issue']}"
    else:
        summary += " No configured review signal matched. Review the wording manually."
    if cap:
        pools = cap["calculations"]
        summary += (f" On the supplied assumptions, GBP {pools['paid_only']['above_cap_gbp']:,} lies above the remaining ceiling, "
                    f"compared with GBP {pools['with_floor']['above_cap_gbp']:,} under the proposed floor. Recovery remains uncertain.")
    manual = sum(row["state"] == "manual" for row in coverage)
    if manual:
        decisions.append(f"Read the {manual} unmatched unit(s) manually. Absence of a signal cannot establish clearance.")
    narrative = [summary, *dict.fromkeys(blockers)]
    narrative.extend(x["strategy"] for x in timing)
    if issues:
        narrative.append("Issues and consequences")
        narrative.extend(f"{i['unit']} · {i['priority']} · {i['issue']} {i['impact']}" for i in issues[:5])
        narrative.extend(p["message"] for p in interactions)
    if recommendations:
        narrative.append("Illustrative alternatives for review")
        narrative.extend(f"{r['unit']} · {r['replacement']}\n{r['fallback']}" for r in recommendations[:3])
    narrative.extend(["Open decisions", *decisions])
    return {"role": role, "objective": objective, "executive_summary": summary, "narrative": "\n\n".join(narrative),
            "status": "blocked" if blockers else "draft", "readiness": BLOCKED if blockers else DRAFT,
            "coverage": coverage, "issues": issues, "references": references, "interactions": interactions, "timing": timing,
            "key_terms": [{"unit": i["unit"], "title": LIBRARY[i["clause_id"]]["title"],
                           "quote": i["evidence"][0]["quote"]} for i in issues],
            "recommendations": recommendations, "calculations": cap["calculations"] if cap else {},
            "assumptions": cap["assumptions"] if cap else {}, "limitations": cap["limitations"] if cap else [],
            "blockers": list(dict.fromkeys(blockers)), "decisions": decisions, "review_complete": False,
            "mandate_confirmed": False, "authorities": [], **FLAGS}
