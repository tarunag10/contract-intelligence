"""Offline, instrument-specific drafting fragments for supervised incorporation."""
from hashlib import sha256
from typing import Any
import unicodedata

from .precedent_terms import BARGAINS, TERMS
from .readiness import BLOCKED, DRAFT


# Context question, synthetic context, possible conditional exchange, remaining work.
_GROUP = {
    "PRE": ("Opportunity and purpose", "evaluation of project Cedar",
            "Offer a shorter restriction in exchange for a named access list.",
            "duration, authorised recipients and binding exceptions"),
    "COM": ("Order or programme", "procurement programme P1",
            "Trade volume flexibility for a minimum commitment with a defined price band.",
            "price, quantities, delivery, risk transfer, hierarchy and title"),
    "TEC": ("Product and environment", "Cedar test environment",
            "Accept a narrow service exclusion for traceable event logs and a repeat-failure remedy.",
            "users, measurement windows, acceptance, licence limits and remedies"),
    "DAT": ("Data and use case", "synthetic catalogue records for testing",
            "Permit a limited test run against segregation, deletion evidence and a ban on onward training.",
            "data roles, permitted purposes, training, locations and subprocessors"),
    "COR": ("Transaction reference", "Cedar acquisition project",
            "Allow staged delivery against a holdback released on production of specified evidence.",
            "structure, approvals, valuation, cap table, disclosures and closing conditions"),
    "FIN": ("Financing reference", "facility F2",
            "Offer a finite grace period for early reporting and a documented remediation plan.",
            "amount, currency, maturity, draw conditions, security and payment schedule"),
    "EMP": ("Employment reference", "operations role E2",
            "Consider a trial period for the proposed change with an agreed review and reversion date.",
            "actual status, workplace, pay, notice and mandatory local protections"),
    "CON": ("Engagement", "design project C7",
            "Allow personnel changes subject to equivalent qualifications and handover at no extra cost.",
            "control, substitution, milestones, actual working practices, tax and IP"),
    "IPR": ("Rights portfolio", "Cedar portfolio release 2",
            "Consider a wider field against separate pricing and records distinguishing background rights.",
            "chain of title, field, territory, duration and improvements"),
    "BLD": ("Site and project", "Unit 2 refurbishment",
            "Allow more time for evidenced access delay against prompt notice and mitigation records.",
            "site, programme, design responsibility, delay, retention and certification"),
    "REA": ("Property reference", "Unit 4, Fictional Park",
            "Consider a short completion extension against a fixed date for delivery of outstanding evidence.",
            "plan, title, use, term, rent, registration and local formalities"),
    "TRD": ("Shipment or trade programme", "shipment series C",
            "Allow a substitute route only against written confirmation of insurance and incremental cost.",
            "named place, risk, insurance, customs and sanctions screening"),
    "JVT": ("Venture", "Cedar collaboration",
            "Limit vetoes to exceptional commitments in exchange for timely financial reporting.",
            "contributions, approvals, deadlock, funding and exit"),
    "DSP": ("Dispute and scope", "order 81 delivery dispute",
            "If a release is sought, link its effect to cleared payment and preserve enforcement rights.",
            "claims, limitation dates, payment, costs, releases and reservations"),
    "LIF": ("Underlying instrument and version", "services agreement S1 version 3",
            "If timing is disputed, seek a written standstill while preserving existing deadlines.",
            "operative text, effective dates, authority, consent and evidence of delivery"),
}
_ROWS = {key: rest for key, *rest in (row.split("|") for row in TERMS.strip().splitlines())}


def _field(key: str, label: str, sample: str) -> dict:
    return dict(id=key, label=label, type="text", sample=sample, required=True)


def _form(key: str) -> dict:
    title, capacities, label, sample, _, check = _ROWS[key]
    roles = capacities.split("/")
    context, subject, _, _ = _GROUP[key[:3]]
    fields = [_field(f"party_{i}", f"{role} — full name", name)
              for i, (role, name) in enumerate(zip(roles, ("Alex Example", "Kim Example", "Jo Example"), strict=False), 1)]
    fields.extend([_field("subject", context, subject), _field("term", label, sample),
                   _field("jurisdiction", "Jurisdiction for review", "England and Wales"),
                   _field("objective", "Negotiating instruction (private)", f"Resolve {check} before agreement")])
    example = dict(action="draft", form_id=key, role=roles[0],
                   answers={f["id"]: f["sample"] for f in fields})
    return dict(id=key, title=title, roles=roles, fields=fields, example=example,
                support_status="operative_fragment", review_dependency=check)


def _valid(value: Any) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= 1000 and value.strip() == value
            and value.casefold() not in {"tbd", "unknown", "tbc", "n/a", "-"}
            and not any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in value))


def compile_form(payload: dict) -> dict:
    """Return an editable questionnaire, a catalogue or a clean proposed extract."""
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    action = payload.get("action", "draft")
    if action == "catalogue" and set(payload) == {"action"}:
        return {"forms": [_form(k) for k in _ROWS], "support_status": "operative_fragment"}
    key = payload.get("form_id", "PRE-01" if action == "example" else None)
    if not isinstance(key, str) or key not in _ROWS:
        raise ValueError("Choose an exact form_id from the catalogue")
    form = _form(key)
    if action == "example" and set(payload) <= {"action", "form_id"}:
        return form["example"]
    if action != "draft" or set(payload) - {"action", "form_id", "role", "answers"}:
        raise ValueError("Expected draft, form_id, role and answers")
    role, answers = payload.get("role"), payload.get("answers", {})
    roles = form["roles"]
    if not isinstance(role, str) or role not in roles or not isinstance(answers, dict):
        raise ValueError("Choose a listed role and supply an answers object")
    if set(answers) - {f["id"] for f in form["fields"]}:
        raise ValueError("Unrecognised answer for this instrument")
    blockers = [f"Supply a single value for {f['label']}" for f in form["fields"]
                if not _valid(answers.get(f["id"]))]
    names = [answers.get(f"party_{i}", "") for i in range(1, len(roles) + 1)]
    if not blockers and len({unicodedata.normalize("NFKC", n).casefold() for n in names}) != len(names):
        blockers.append("Resolve overlapping party identities and authority before drafting")
    result = dict(status=BLOCKED, blockers=blockers, form_id=key, title=form["title"], role=role,
                  text="", sha256=None, decisions=[], negotiation=[], clauses=[], draft_only=True,
                  human_approval_required=True, external_action_authorised=False,
                  support_status=form["support_status"], legal_sources_checked=False)
    if blockers:
        return result
    title, _, label, _, wording, check = _ROWS[key]
    context, _, trade, remaining = _GROUP[key[:3]]
    parties = "\n".join(f"{r}: {n}" for r, n in zip(roles, names, strict=False))
    clause = wording.replace("@", answers["term"])
    text = f"{title}\n{parties}\n{context}: {answers['subject']}\n\n1. {label}\n{clause}"
    others = " and ".join(r for r in roles if r != role)
    decisions = [f"Resolve {check} before incorporating clause 1.",
                 f"Check {remaining} against the full transaction file.",
                 f"Obtain local review for {answers['jurisdiction']} including execution and mandatory rules."]
    if key in {"LIF-08", "LIF-09", "LIF-10", "LIF-11"}:
        decisions.insert(0, "Do not serve. Check contractual power, trigger, addressee, method and receipt deadline.")
    package = dict(issue=check, position=f"{role} instruction — {answers['objective']}",
                   counterparty=f"Ask {others} to specify any exception to {label.lower()} and its effect on {check}.",
                   fallback=BARGAINS.get(key, {}).get(role, trade), escalation=f"Refer any unresolved point on {check} to {role} and counsel.")
    result.update(status=DRAFT, text=text, sha256=sha256(text.encode()).hexdigest(),
                  clauses=[dict(number="1", title=label, text=clause)], decisions=decisions, negotiation=[package])
    return result
