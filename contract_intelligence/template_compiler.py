"""Offline, declarative drafting from a closed registry of fictional examples."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
import re
from typing import Any

from .readiness import BLOCKED, DRAFT
from .role_library import LIBRARY, role_options
from .services_workflow import FLAGS
from .studio_forms import FIELDS, FORMS, Form

_TOKEN = re.compile(r"\{([a-z_]+)\}")
_VARIANTS = ("customer", "supplier", "balanced")
_HEADER = "This agreement takes effect on {start} between {customer} (Customer) and {supplier} (Supplier)."
_PARENT = "This instrument forms part of {parent}. Except as expressly changed, the parent agreement continues to apply."
_LAW = "The governing law is {law}. The parties submit to the exclusive jurisdiction of {forum}."


def _parts(form: Form) -> tuple[str, ...]:
    if form.schedule:
        return (_HEADER, _PARENT, *form.provisions)
    return (_HEADER, *form.provisions, _LAW)


def _describe(key: str) -> dict[str, Any]:
    form = FORMS[key]
    names = list(dict.fromkeys(_TOKEN.findall(" ".join(_parts(form)))))
    fields = []
    for name in names:
        kind, label, example, limit = FIELDS[name]
        fields.append({"key": name, "label": label, "type": kind, "example": example, "required": True, "limit": limit})
    return {"id": key, "title": form.title, "fields": fields, "review": form.checks,
            "clauses": ["PB-" + code for code in form.optional.split()],
            "example": {field["key"]: field["example"] for field in fields}}


def _value(name: str, value: Any) -> str:
    kind, label, _, limit = FIELDS[name]
    if kind == "integer":
        if type(value) is not int or not 1 <= value <= limit:
            raise ValueError(f"{label} requires an integer from 1 to {limit}")
        if name == "uptime":
            return f"{value // 100}.{value % 100:02d}"
        return f"{value:,}"
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError(f"{label} requires a single line up to {limit} characters")
    if kind == "date":
        if not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError(f"{label} requires YYYY-MM-DD")
        return date.fromisoformat(value).isoformat()
    if any(char in value for char in "{}<>[]") or not any(char.isalnum() for char in value):
        raise ValueError(f"Unexpected markup or placeholder in {label}")
    return value.strip()


def _render(key: str, answers: Any, variants: Any) -> dict[str, Any]:
    if not isinstance(key, str) or key not in FORMS:
        raise ValueError("Unknown form")
    spec = _describe(key)
    if not isinstance(answers, dict) or set(answers) - set(spec["example"]):
        raise ValueError("Unexpected answers for this form")
    if not isinstance(variants, dict) or set(variants) - set(spec["clauses"]) or any(
        value not in _VARIANTS for value in variants.values()
    ):
        raise ValueError("Choose a listed form clause and variant")
    blockers = []
    values = {}
    for name in spec["example"]:
        if name not in answers or answers[name] is None or answers[name] == "":
            blockers.append("Missing " + name)
            values[name] = f"[{name}]"
        else:
            values[name] = _value(name, answers[name])
    if values["customer"].casefold().split() == values["supplier"].casefold().split():
        blockers.append("Customer and Supplier must be distinct")
    for name in ("delivery", "end"):
        if name in values and not values[name].startswith("[") and not values["start"].startswith("[") and values[name] < values["start"]:
            blockers.append(name + " precedes start")
    lines = [_TOKEN.sub(lambda m: values[m.group(1)], source) for source in _parts(FORMS[key])]
    choices = []
    for family in spec["clauses"]:
        variant = variants.get(family, "balanced")
        item = LIBRARY[family]
        lines.append(item[variant])
        choices.append({"id": family, "number": len(lines), "variant": variant, "title": item["title"]})
    text = spec["title"] + "\n\n" + "\n\n".join(f"{number}. {line}" for number, line in enumerate(lines, 1))
    return {"form_id": key, "title": spec["title"], "text": text, "sha256": sha256(text.encode()).hexdigest(),
            "clauses": choices, "blockers": blockers, "complete": not blockers, "status": BLOCKED if blockers else DRAFT,
            "review": spec["review"], **FLAGS}


def studio(payload: dict[str, Any]) -> dict[str, Any]:
    """Reject unknown keys and prevent caller-supplied templates, paths or executable expressions."""
    if not isinstance(payload, dict):
        raise ValueError("Expected a studio request")
    action = payload.get("action")
    if action == "catalogue" and set(payload) == {"action"}:
        families = [{"id": key, "title": row["title"], "roles": ["customer", "supplier"]} for key, row in LIBRARY.items()]
        return {"forms": [_describe(key) for key in FORMS], "families": families, **FLAGS}
    if action == "options" and set(payload) == {"action", "clause_id", "role"}:
        return role_options(payload["clause_id"], payload["role"])
    fields = {"action", "form_id", "answers"}
    if action == "render" and set(payload) in (fields, fields | {"variants"}):
        return _render(payload["form_id"], payload["answers"], payload.get("variants", {}))
    raise ValueError("Expected a catalogue, render or options request with its exact fields")
