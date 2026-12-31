"""Bounded comparison of independently anchored timing constraints in a services pack."""
from __future__ import annotations

from collections import defaultdict
import re
from typing import Any

# The event and actor must match. Do not silently convert hours, business days or receipt to issue.
_RULES = {
    "invoice": ("Customer", "pay (?:the )?undisputed invoices?", "receipt of (?:the |an )?invoice",
                "Payment timing changes working capital and any default or suspension calculation.",
                "Seek a single period measured from receipt of a valid invoice and preserve the dispute mechanism.",
                "Seek a short, measurable due date and require payment of the undisputed balance."),
    "incident": ("Supplier", "notify the Customer", "becoming aware of (?:a |the )?security incident",
                 "A later notice may leave the customer too little time to investigate or meet a separate deadline.",
                 "Ask for prompt initial facts and phased updates without delaying any earlier mandatory duty.",
                 "Offer an initial alert followed by verified details. Align subcontractor reporting first."),
    "deletion": ("Supplier", "delete (?:all )?Customer Data", "termination",
                 "Earlier deletion can defeat migration or preservation duties. Longer storage extends security exposure.",
                 "Require a usable export before deletion and evidence of completion.",
                 "Define the export window, backup cycle and documented retention exceptions."),
    "acceptance": ("Customer", "reject (?:the )?Deliverables", "delivery",
                   "The shorter review period could expire before testing or trigger a disputed payment milestone.",
                   "Start the test window after complete delivery and provide for retesting.",
                   "Agree objective rejection criteria, a response deadline and a cure process."),
    "renewal": ("Customer", "give notice of non-renewal", "expiry",
                "The longer lead time brings the cut-off forward and could lock in a further term.",
                "Seek a reminder and a shorter lead time with a clear receipt rule.",
                "Trade a shorter commitment for a predictable resource planning date."),
}
_DUTY = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s+)?(?:The )?(Customer|Supplier) (?:shall|must) "
                   r"(.{1,70}?) (within|at least) ([1-9][0-9]{0,3}) (hours?|calendar days?|business days?) "
                   r"(after|before) (.{1,70}?)\.?$", re.I)


def compare_terms(sources: dict[str, Any], coverage: list[dict[str, Any]], role: str) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in coverage:
        if row["state"] not in ("flagged", "manual"):
            continue
        text = sources[row["document_id"]]["text"][row["start"]:row["end"]]
        match = _DUTY.fullmatch(" ".join(text.split()))
        if not match:
            continue
        actor, action, bound, number, unit, direction, event = match.groups()
        for key, (party, verb, trigger, *_) in _RULES.items():
            if (actor.lower() != party.lower() or not re.fullmatch(verb, action, re.I)
                    or not re.fullmatch(trigger, event, re.I)):
                continue
            renewal = key == "renewal"
            if (bound.lower(), direction.lower()) != (("at least", "before") if renewal else ("within", "after")):
                continue
            groups[key, unit.lower().rstrip("s")].append({
                **{name: row[name] for name in ("document_id", "version", "unit", "sha256", "start", "end")},
                "quote": text, "value": int(number)})
    conflicts = []
    for (key, basis), evidence in groups.items():
        values = {r["value"] for r in evidence}
        if len(values) < 2:
            continue
        tight = max(values) if key == "renewal" else min(values)
        actor, _, _, effect, customer, supplier = _RULES[key]
        label = basis + ("s" if tight != 1 else "")
        summary = (f"{key.capitalize()} · {actor} · {', '.join(r['unit'] for r in evidence)}. "
                   f"The stricter candidate is {tight} {label} {'before' if key == 'renewal' else 'after'} the stated event. "
                   f"The spread is {max(values)-min(values)} {basis}(s). {effect} "
                   "Confirm scope, event identity, definitions, amendments and precedence before selecting a period.")
        conflicts.append(dict(topic=key, actor=actor, basis=basis, values=sorted(values), stricter_candidate=tight,
                              evidence=evidence, message=summary, strategy=customer if role == "customer" else supplier,
                              precedence_resolved=False))
    return conflicts
