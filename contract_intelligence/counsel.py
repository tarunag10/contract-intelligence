"""Join a bounded commercial review to separately evidenced jurisdiction questions."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from typing import Any

from .jurisdiction import MODULES, _impact
from .source_review import review as source_review

# These are research directions, never self-executing legal rules. Additional pinpoints
# must be checked separately from the module's primary source-review record.
_CHECKS = {
    "england-wales": (
        "Confirm business liability, statutory scope and whether personal injury or death from negligence is caught. "
        "If section 2 applies, distinguish the prohibition for that loss from the reasonableness test for other loss.",
        "Record available resources, the practical availability of insurance and bargaining evidence at formation. "
        "Check total recoverability after indemnities and service credits have consumed the aggregate.",
        "UCTA 1977 s 11(1), (4)", "https://www.legislation.gov.uk/ukpga/1977/50/section/11", "INSURANCE INDEMNITY-IP CREDIT"),
    "singapore": (
        "Check business liability and the local Act’s scope and exemptions before relying on an exclusion. "
        "A Singapore seat alone cannot establish the substantive law.",
        "For covered data intermediaries, check the reason-to-believe trigger, the section 26E exception and notice "
        "without undue delay. Do not let a fixed contractual deadline postpone an earlier duty.",
        "Personal Data Protection Act 2012 s 26C(3)", "https://sso.agc.gov.sg/Act/PDPA2012?ProvIds=pr26C-", "INCIDENT DATA-PROCESSING"),
    "india": (
        "Separate ordinary loss and loss contemplated when contracting from remote loss. Identify contemporaneous "
        "records of the operational dependency, mitigation options and replacement cost.",
        "For sums stipulated on breach, test reasonable compensation against the named ceiling, exceptions and "
        "applicable case law. Distinguish a price adjustment from a breach remedy before using credits as damages.",
        "Indian Contract Act 1872 s 74", "https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf#page=31",
        "LIAB-CAP PAYMENT"),
    "european-union": (
        "Identify actual controller and processor functions, territorial scope, transfer instructions and "
        "the exception for processing required by applicable law. Identify the relevant national law separately.",
        "Check notification to the controller without undue delay after processor awareness. Do not substitute "
        "a controller’s regulatory reporting period for the processor’s contractual escalation time.",
        "GDPR art 33(2)", "https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/", "INCIDENT SECURITY"),
    "us-new-york": (
        "Check whether this is a sale of goods and whether exclusivity is express. Test repeated repair failure "
        "against the promised commercial result.",
        "Identify a usable replacement or refund route. Assess any consequential damages exclusion separately, "
        "including the transaction type and unconscionability. Do not infer the outcome of one test from the other.",
        "NY UCC § 2-719(1)–(3)", "https://www.nysenate.gov/legislation/laws/UCC/2-719", "LIAB-CAP DELIVERY"),
    "us-federal": (
        "Check the commerce or maritime connection and the actual written arbitration agreement. Identify the "
        "state contract defences, the parties, the covered disputes and any competing forum selection.",
        "Check statutory exclusions and the chapter 4 qualification before proposing arbitration. Record the seat, "
        "institution, scope and who decides threshold objections.",
        "9 USC §§ 1–2", "https://uscode.house.gov/us/usc/t9/chapter1.html", "NOTICES"),
    "uae-mainland": (
        "Record the basis for mainland treatment. Separate formation, performance, amendment and dispute dates. "
        "Check controlling Arabic text and transitional rules for each event.",
        "Review legacy code references before carrying them into an amendment. Do not decide the governing "
        "regime from Dubai performance alone.",
        "Federal Decree by Law 25 of 2025 arts 1–3", "https://uaelegislation.gov.ae/en/legislations/4011/download",
        "DISPUTE-RESOLUTION"),
}


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _date(raw: Any) -> str:
    if not isinstance(raw, str) or date.fromisoformat(raw).isoformat() != raw:
        raise ValueError("Use YYYY-MM-DD")
    return raw


def _anchor(fact: Any, docs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if (not isinstance(fact, dict) or set(fact) != {"document_id", "version", "quote"}
            or any(not isinstance(x, str) or not x.strip() for x in fact.values())
            or len(fact["quote"]) > 500):
        raise ValueError("Expected a document ID, version and short quotation")
    doc = docs.get(fact["document_id"])
    if not doc or doc["version"] != fact["version"]:
        raise ValueError("Unrecognised evidence version")
    text = doc["text"]
    if "sha256" in doc and doc["sha256"] != sha256(text.encode()).hexdigest():
        raise ValueError("Evidence hash mismatch")
    quote = fact["quote"]
    start = text.find(quote)
    if start < 0 or start != text.rfind(quote):
        raise ValueError("Expected one exact fact quotation")
    return {**fact, "start": start, "end": start + len(quote), "sha256": sha256(text.encode()).hexdigest()}


def _route(item: Any, report: dict[str, Any], docs: dict[str, dict[str, Any]], as_of: str) -> dict[str, Any]:
    if (not isinstance(item, dict) or set(item) != {"id", "answer", "fact", "source_record", "event_date"}
            or not isinstance(item["id"], str) or item["id"] not in MODULES
            or item["answer"] not in ("yes", "no", "unknown", "contested")):
        raise ValueError("Expected a registered question and explicit answer")
    key = item["id"]
    module = MODULES[key]
    fact = _anchor(item["fact"], docs) if item["fact"] is not None else None
    if fact and not any(row["state"] in ("manual", "flagged")
                        and row["document_id"] == fact["document_id"] and row["sha256"] == fact["sha256"]
                        and row["start"] <= fact["start"] < fact["end"] <= row["end"] for row in report["coverage"]):
        raise ValueError("Fact must belong to one usable source unit")
    when = None if item["event_date"] is None else _date(item["event_date"])
    problems = []
    if not fact or item["answer"] in ("unknown", "contested"):
        problems.append("unresolved_fact")
    if not when:
        problems.append("missing_event_date")
    if module["kind"] != "legislation":
        problems.append("operative_primary_text_needed")
    checked = None
    record = item["source_record"]
    if record is not None:
        if (not isinstance(record, dict) or record.get("action") != "review" or record.get("id") != key
                or record.get("as_of") != as_of):
            raise ValueError("Source record must match the regime and assessment date")
        checked = source_review(record)
        problems.extend(checked["blockers"])
        if when:
            src = record["source"]
            if not src["effective_from"] or not src["expires_on"] or not src["effective_from"] <= when < src["expires_on"]:
                problems.append("event_outside_recorded_window")
    else:
        problems.append("no_source_record")
    if key == "uae-mainland" and when:
        problems.append("pre_commencement_review" if when < "2026-06-01" else "check_transition_and_prior_obligations")
    impact = _impact(key)
    codes = set(impact["candidate_clauses"])
    directions = [module["instruction"]]
    links = [{"pinpoint": module["pinpoint"], "url": module["url"]}]
    if key in _CHECKS:
        primary, additional, pinpoint, url, families = _CHECKS[key]
        directions.extend([primary, additional])
        links.append({"pinpoint": pinpoint, "url": url})
        codes.update("PB-" + x for x in families.split())
        problems.append("additional_pinpoint_needs_review")
    matches = [issue["id"] for issue in report["issues"] if issue["clause_id"] in codes]
    return {"id": key, "question": module["question"], "answer": item["answer"], "event_date": when,
            "fact": fact, "sources": links, "source_kind": module["kind"], "source_check": checked,
            "drafting_checks": directions, "related_issue_ids": matches, "candidate_clauses": sorted(codes),
            "open_checks": problems, "applicability_decided": False, "current_law_verified": False}


def advise(payload: dict[str, Any]) -> dict[str, Any]:
    from .commercial_review import review
    if payload == {"action": "example"}:
        return {"action": "advise", "as_of": "2026-12-23", "commercial": review({"action": "example"}),
                "questions": [{"id": "england-wales", "answer": "unknown", "fact": None,
                               "event_date": None, "source_record": None}]}
    if (not isinstance(payload, dict) or set(payload) != {"action", "as_of", "commercial", "questions"}
            or payload["action"] != "advise" or not isinstance(payload["commercial"], dict)
            or payload["commercial"].get("action") != "review" or not isinstance(payload["questions"], list)
            or len(payload["questions"]) > len(MODULES)):
        raise ValueError("Expected a commercial request and jurisdiction questions")
    request = payload["commercial"]
    report = review(request)
    as_of = _date(payload["as_of"])
    docs = {d["id"]: d for d in request["documents"]}
    if len(docs) != len(request["documents"]) and any(isinstance(q, dict) and q.get("fact") for q in payload["questions"]):
        raise ValueError("Ambiguous evidence set")
    routes = [_route(item, report, docs, as_of) for item in payload["questions"]]
    if len({r["id"] for r in routes}) != len(routes):
        raise ValueError("Duplicate jurisdiction")
    lines = [report["narrative"], "", "Authority questions for local counsel"]
    if not routes:
        lines.append("No jurisdictions selected. The analysis is commercial only.")
    for route in routes:
        lines.extend(["", route["id"].upper(), route["question"], "Reported answer — " + route["answer"]])
        lines.extend(route["drafting_checks"])
        lines.extend(s["pinpoint"] + " · " + s["url"] for s in route["sources"])
        lines.extend("Open · " + reason.replace("_", " ") for reason in route["open_checks"])
    lines.append("Internal draft. Independent verification of law, scope, authority and proposed wording remains outstanding.")
    return {"status": report["status"], "commercial": report, "as_of": as_of, "questions": routes,
            "request_sha256": _digest(payload), "narrative": "\n".join(lines), "blockers": report["blockers"],
            "legal_blockers": [f"{r['id']} · {reason}" for r in routes for reason in r["open_checks"]]
                              + ["independent_legal_review_required"],
            "legal_status": "unverified", "current_law_verified": False, "legal_approval": False,
            "external_action_authorised": False, "human_approval_required": True, "draft_only": True}
