"""A bounded, one-pass, plain-text blueprint language for private working drafts."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
import re
from typing import Any

from .readiness import BLOCKED, DRAFT
from .services_workflow import FLAGS

_ID = r"[a-z][a-z0-9_]{0,39}"
_TOKEN = re.compile(r"\{(ref:)?(" + _ID + r")\}")
_TYPES = ("text", "integer", "date", "boolean")


def example() -> dict[str, Any]:
    """Return a fresh, fictional hosting change order with an optional migration step."""
    return {
        "blueprint": {
            "id": "hosting_change",
            "title": "Hosting change order",
            "fields": [
                {"id": "supplier", "type": "text"},
                {"id": "start", "type": "date"},
                {"id": "migrate", "type": "boolean"},
                {"id": "days", "type": "integer"},
                {"id": "fee", "type": "integer"},
            ],
            "clauses": [
                {"id": "scope", "text": "{supplier} shall enable hosted reporting on {start}."},
                {"id": "transfer", "when": {"field": "migrate", "equals": True},
                 "text": "{supplier} shall transfer the test data within {days} days after activation."},
                {"id": "test", "text": "The customer shall confirm that a sample report matches the test data."},
                {"id": "price", "text": "A fee of GBP {fee} is due on confirmation under clause {ref:test}."},
            ],
        },
        "answers": {"supplier": "Sample Hosting Ltd", "start": "2027-03-01", "migrate": True, "days": 5, "fee": 800},
    }


def _shape(obj: Any, keys: str) -> None:
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError("Expected exactly these fields: " + keys)


def _identifier(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(_ID, value):
        raise ValueError("Expected a lower-case identifier up to 40 characters")
    return value


def _literal(value: Any, limit: int) -> str:
    if (not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable()
            or any(c in value for c in "{}<>[]")):
        raise ValueError("Expected a bounded single line without markup or reserved brackets")
    return value.strip()


def _value(kind: str, value: Any) -> str:
    if kind == "integer":
        if type(value) is not int or not 1 <= value <= 1_000_000_000:
            raise ValueError("Expected a whole number from 1 to 1,000,000,000")
        return str(value)
    if kind == "boolean":
        if type(value) is not bool:
            raise ValueError("Expected a JSON boolean")
        return "yes" if value else "no"
    if kind == "date":
        if not isinstance(value, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Expected an ISO date YYYY-MM-DD")
        return date.fromisoformat(value).isoformat()
    return _literal(value, 300)


def compile_custom(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate every branch, select clauses, then number and resolve literal tokens."""
    _shape(payload, "blueprint answers")
    blueprint, answers = payload["blueprint"], payload["answers"]
    _shape(blueprint, "id title fields clauses")
    key = _identifier(blueprint["id"])
    title = _literal(blueprint["title"], 120)
    fields, clauses = blueprint["fields"], blueprint["clauses"]
    if not isinstance(fields, list) or len(fields) > 64 or not isinstance(clauses, list) or not 1 <= len(clauses) <= 100:
        raise ValueError("Supply at most 64 fields and 1 to 100 clauses")
    kinds: dict[str, str] = {}
    for field in fields:
        _shape(field, "id type")
        name = _identifier(field["id"])
        if field["type"] not in _TYPES or name in kinds:
            raise ValueError("Unknown type or duplicate field")
        kinds[name] = field["type"]
    if not isinstance(answers, dict) or set(answers) - kinds.keys():
        raise ValueError("Unexpected answer fields")
    values = {name: _value(kinds[name], value) for name, value in answers.items() if value not in (None, "")}

    ids = set()
    for clause in clauses:
        if not isinstance(clause, dict):
            raise ValueError("Expected a clause object")
        _shape(clause, "id text when" if "when" in clause else "id text")
        name = _identifier(clause["id"])
        if name in ids:
            raise ValueError("Duplicate clause ID")
        ids.add(name)

    included: dict[str, str] = {}
    excluded = []
    unresolved = []
    blockers: dict[str, None] = {}
    for clause in clauses:
        name, source = clause["id"], clause["text"]
        if not isinstance(source, str) or len(source) > 2000:
            raise ValueError("Each clause has a 2,000-character limit")
        _literal(_TOKEN.sub("X", source), 2000)
        tokens = _TOKEN.findall(source)
        if len(tokens) > 24:
            raise ValueError("Too many clause tokens")
        for ref, target in tokens:
            if (ref and (target not in ids or target == name)) or (not ref and target not in kinds):
                raise ValueError("Unknown field, unknown clause or self-reference")
        if "when" in clause:
            condition = clause["when"]
            _shape(condition, "field equals")
            field_id = _identifier(condition["field"])
            if field_id not in kinds:
                raise ValueError("Unknown conditional field")
            expected = _value(kinds[field_id], condition["equals"])
            if field_id not in values:
                blockers[f"Missing condition {field_id} for {name}"] = None
                unresolved.append(name)
                continue
            if values[field_id] != expected:
                excluded.append(name)
                continue
        included[name] = source.strip()

    numbers = {name: n for n, name in enumerate(included, 1)}
    if not numbers:
        blockers["No clauses selected"] = None

    def substitute(match: re.Match[str]) -> str:
        ref, name = match.groups()
        if ref:
            if name in numbers:
                return str(numbers[name])
            blockers[f"Unavailable clause {name}"] = None
            return f"[ref:{name}]"
        if name not in values:
            blockers[f"Missing {name}"] = None
            return f"[{name}]"
        return values[name]

    lines = [title]
    total = len(title)
    for name, source in included.items():
        line = f"{numbers[name]}. " + _TOKEN.sub(substitute, source)
        total += 2 + len(line)
        if total > 100_000:
            raise ValueError("Rendered output exceeds 100,000 characters")
        lines.append(line)
    text = "\n\n".join(lines)
    canonical = json.dumps(blueprint, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {
        "form_id": key, "title": title, "text": text, "sha256": sha256(text.encode()).hexdigest(),
        "blueprint_sha256": sha256(canonical.encode()).hexdigest(),
        "clauses": [{"id": name, "number": number} for name, number in numbers.items()],
        "excluded": excluded, "unresolved": unresolved, "blockers": list(blockers),
        "complete": not blockers, "status": BLOCKED if blockers else DRAFT, **FLAGS,
    }
