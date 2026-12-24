"""Compile bilateral working drafts, review notes and pinned comparisons offline."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
import re
from typing import Any
import unicodedata

from .pack_commercial import SPECS as COMMERCIAL
from .pack_confidential import SPECS as CONFIDENTIAL
from .pack_consultancy import SPECS as CONSULTANCY
from .pack_tech import SPECS as TECHNOLOGY
from .readiness import BLOCKED, DRAFT
from .services_workflow import FLAGS

SPECS: dict[str, Any] = {**CONFIDENTIAL, **COMMERCIAL, **TECHNOLOGY, **CONSULTANCY}
_VERSION = "1"
_GENERAL = [
    ("Notices", "A notice under this Agreement must be in writing, identify this Agreement and be delivered by hand or tracked courier to the relevant address in clause 1 or its replacement notified under this clause. It takes effect on recorded receipt. This clause does not govern service of court proceedings."),
    ("Transfer", "Neither party may assign or transfer its rights or obligations under this Agreement without the other’s prior written consent. A permitted assignment does not release the assigning party from its obligations."),
    ("Contract documents and changes", "The schedules form part of this Agreement. If inconsistent, the main terms prevail over the schedules to the extent of the inconsistency. A change must be recorded in writing and signed by authorised representatives of both parties. A failure or delay in exercising a right does not waive it."),
    ("Entire agreement and severability", "This Agreement records the entire agreement on its subject matter and replaces prior understandings on that subject. Nothing excludes liability for fraud or fraudulent misrepresentation. If a provision is unenforceable, the remainder continues to the extent it can operate independently."),
    ("Governing law and courts", "This Agreement and any non-contractual obligations arising out of or in connection with it are governed by the law of {law}. The courts of {forum} have exclusive jurisdiction over disputes arising out of or in connection with this Agreement."),
    ("Counterparts", "The parties may sign separate counterparts which together constitute one agreement. Each signatory confirms that they are authorised to sign for the party indicated."),
]


def _hash(text: str) -> str:
    return sha256(text.encode()).hexdigest()


def _identity(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def _fields(spec):
    a, b = spec["roles"]
    fields = {"party_a": (a + " · full legal name and identifier", "Fictional Rowan Ltd"),
              "address_a": (a + " · address for notices", "1 Sample Park, Example Town"),
              "party_b": (b + " · full legal name and identifier", "Fictional Elm Ltd"),
              "address_b": (b + " · address for notices", "2 Sample Square, Example Town"),
              "start_date": ("Start date", "2027-01-01"), "end_date": ("Last day of term", "2027-12-31"),
              "law": ("Governing law jurisdiction", "England and Wales"),
              "forum": ("Exclusive court jurisdiction", "England and Wales")}
    if fields.keys() & spec["fields"].keys():
        raise ValueError("Duplicate template field")
    return {**fields, **spec["fields"]}


def _form(key, spec):
    fields = [{"id": name, "label": label, "sample": value, "required_if": {},
               "type": "integer" if type(value) is int else "date" if name.endswith("_date") else "text"}
              for name, (label, value) in _fields(spec).items()]
    options = [{"id": name, "label": label, "choices": list(choices)} for name, (label, choices) in spec["options"].items()]
    example = dict(action="draft", form_id=key, role=spec["roles"][0], answers={f["id"]: f["sample"] for f in fields},
                   variants={o["id"]: o["choices"][0] for o in options})
    return dict(id=key, title=spec["title"], roles=list(spec["roles"]), fields=fields, options=options, example=example)


def _errors(form, spec, answers, variants):
    if not isinstance(answers, dict) or not isinstance(variants, dict):
        raise ValueError("Expected answers and variants")
    if answers.keys() - _fields(spec).keys() or variants.keys() - spec["options"].keys():
        raise ValueError("Unrecognised term or option")
    errors = []
    for field in form["fields"]:
        value = answers.get(field["id"])
        if field["type"] == "integer":
            valid = type(value) is int and 0 < value <= 10**12
        else:
            valid = (isinstance(value, str) and value.isprintable() and value.strip() == value and len(value) <= 500
                     and _identity(value) not in ("", "tbc", "tbd", "unknown", "n/a", "none", "-", "to be agreed")
                     and not re.search(r"[{}\[\]]|_{3,}", value))
            if valid and field["type"] == "date":
                try:
                    valid = date.fromisoformat(value).isoformat() == value
                except ValueError:
                    valid = False
        if not valid:
            errors.append("Check " + field["label"] + " (" + field["type"] + ")")
    for item in form["options"]:
        if variants.get(item["id"]) not in item["choices"]:
            errors.append("Choose " + item["label"])
    if not errors:
        if _identity(answers["party_a"]) == _identity(answers["party_b"]):
            errors.append("The parties must be distinct")
        if answers["start_date"] >= answers["end_date"]:
            errors.append("The last day must follow commencement")
        if not errors and spec.get("validate"):
            errors.extend(spec["validate"](answers))
    return errors


def _draft(req: dict[str, Any]) -> dict[str, Any]:
    if (not isinstance(req, dict) or set(req) != {"action", "form_id", "role", "answers", "variants"}
            or req["action"] != "draft" or not isinstance(req["form_id"], str) or req["form_id"] not in SPECS):
        raise ValueError("Choose an agreement and supply its complete questionnaire")
    key, role, a, v = req["form_id"], req["role"], req["answers"], req["variants"]
    spec = SPECS[key]
    form = _form(key, spec)
    if role not in form["roles"]:
        raise ValueError("Unrecognised role")
    errors = _errors(form, spec, a, v)
    result: dict[str, Any] = dict(status="blocked", readiness=BLOCKED, blockers=errors, form_id=key,
                                  title=spec["title"], role=role, text="", sha256=None, sections=[],
                                  version=_VERSION, legal_approval=False, execution_authorised=False, **FLAGS)
    if errors:
        return result
    first, second = spec["roles"]
    values = {**a, **{k: spec["options"][k][1][value].format_map(a) for k, value in v.items()}}
    intro = (f"This agreement (the Agreement) is between {{party_a}} of {{address_a}} (the {first}) and "
             f"{{party_b}} of {{address_b}} (the {second}). It applies from {{start_date}} until the end of "
             "{end_date} unless terminated earlier in accordance with its terms.")
    clauses = [("Parties and term", intro), *spec["clauses"], *_GENERAL]
    sections = []
    for kind, records in (("clause", clauses), ("schedule", spec["schedules"])):
        for i, (title, body) in enumerate(records, 1):
            heading = f"{i}. {title}" if kind == "clause" else f"Schedule {i} — {title}"
            sections.append(dict(id=f"{kind}-{i}", kind=kind, heading=heading, body=body.format_map(values)))
    for side, name in (("a", first), ("b", second)):
        sections.append(dict(id="signature-" + side, kind="signature", heading=f"Signed for {a['party_'+side]} ({name})",
                             body="Signature ________________________    Date ______________\nName ___________________________    Capacity ___________"))
    text = spec["title"] + "\n\n" + "\n\n".join(s["heading"] + "\n" + s["body"] for s in sections)
    notes = [dict(issue=topic, position=x if role == first else y, counterparty=y if role == first else x,
                  fallback=exchange, escalation=escalation) for topic, x, y, exchange, escalation in spec["positions"]]
    decisions = [*spec["checks"], "Check entity details, authority, execution requirements and all schedule references.",
                 "Confirm the chosen law, forum and mandatory local rules with qualified counsel."]
    if _identity(a["law"]) != _identity(a["forum"]):
        decisions.append("Law and forum differ. Confirm jurisdiction, service and enforcement separately.")
    result.update(status="draft", readiness=DRAFT, sections=sections, text=text, sha256=_hash(text),
                  request_sha256=_hash(json.dumps(req, sort_keys=True, ensure_ascii=False, allow_nan=False)),
                  negotiation=notes, decisions=decisions)
    return result


def compile_pack(payload: dict[str, Any]) -> dict[str, Any]:
    if payload == {"action": "catalogue"}:
        return {"forms": [_form(k, spec) for k, spec in SPECS.items()]}
    if payload.get("action") == "example" and set(payload) <= {"action", "form_id"}:
        key = payload.get("form_id", "PRE-01")
        if not isinstance(key, str) or key not in SPECS:
            raise ValueError("Choose a registered form")
        return _form(key, SPECS[key])["example"]
    if payload.get("action") not in ("word", "compare"):
        return _draft(payload)
    compare = payload["action"] == "compare"
    if set(payload) != ({"action", "original", "original_sha256", "draft"} if compare else {"action", "draft"}):
        raise ValueError("Use a draft and, for comparison, the original request and text hash")
    revised = _draft(payload["draft"])
    if revised["blockers"]:
        return revised
    original = None
    changes = []
    if compare:
        original = _draft(payload["original"])
        if (original["blockers"] or original["sha256"] != payload["original_sha256"]
                or original["form_id"] != revised["form_id"] or original["sha256"] == revised["sha256"]):
            raise ValueError("Use distinct drafts of the same form and verify the original digest")
        for before, after in zip(original["sections"], revised["sections"], strict=True):
            if before != after:
                changes.append(dict(id=before["id"], before=before, after=after))
    from .agreement_word import export
    return {**revised, "changes": changes, **export(revised, original)}
