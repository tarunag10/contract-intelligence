"""Evidence-linked local obligation dates. No confirmation, scheduling or service."""
from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from hashlib import sha256
import re
from typing import Any

from .authority_currentness import _parse_strict_date
from .deadlines import add_days, load_calendar
from .services_workflow import FLAGS

_ID = re.compile("[A-Za-z0-9._-]{1,80}")
_REQUIRED = {"id", "title", "owner", "source", "execution_source", "trigger", "basis", "offset", "reminder_days"}
_OPTIONAL = {"trigger_source", "completion", "month_rule", "notice_days", "calendar"}


def _example() -> dict[str, Any]:
    executed = "Execution recorded for Sample Services v1 on 2028-01-03."
    renewal = "4.1 Renewal falls one month after 2028-01-31, preserving month end. Notice requires 30 calendar days."
    invoice = "5.1 Pay the invoice one business day after 2028-01-28."
    insurance = "6.1 Supply an insurance certificate ten calendar days after 2028-01-03."
    evidence = "Certificate supplied on 2028-01-10 under Sample Services v1 clause 6.1."

    def anchor(text, key="MSA"):
        return {"id": key, "version": "v1", "quote": text}

    def item(key, title, quote, trigger, basis, offset, **extra):
        return {"id": key, "title": title, "owner": "Sample operations lead", "source": anchor(quote),
                "execution_source": anchor(executed), "trigger": trigger, "basis": basis, "offset": offset,
                "reminder_days": 7, **extra}

    calendar = {"calendar_id": "Sample-2028", "verified": True, "verified_on": "2028-01-03",
                "valid_from": "2028-01-01", "valid_to": "2028-12-31",
                "weekend_days": [5, 6], "holidays": ["2028-01-31"]}
    return {"action": "review", "as_of": "2028-01-25",
            "documents": [{"id": "MSA", "version": "v1", "text": "\n".join([executed, renewal, invoice, insurance])},
                          {"id": "LOG", "version": "v1", "text": evidence}],
            "obligations": [
                item("R1", "Non-renewal notice cutoff", renewal, "2028-01-31", "months", 1,
                     month_rule="preserve_end", notice_days=30),
                item("P1", "Invoice payment", invoice, "2028-01-28", "business-days", 1, calendar=calendar),
                item("I1", "Insurance certificate", insurance, "2028-01-03", "calendar", 10,
                     completion={"date": "2028-01-10", "source": anchor(evidence, "LOG")}),
            ]}


def _identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("Expected a short identifier")
    return value


def _number(value, limit):
    if type(value) is not int or not 0 <= value <= limit:
        raise ValueError(f"Expected a whole number from 0 to {limit}")
    return value


def _label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200 or not value.isprintable():
        raise ValueError("Missing or invalid title or owner")
    return value.strip()


def _anchor(item, documents, label):
    if not isinstance(item, dict) or set(item) != {"id", "version", "quote"}:
        raise ValueError(f"Missing or invalid {label}")
    key = _identifier(item["id"])
    source = documents.get(key)
    if not source or source["version"] != item["version"]:
        raise ValueError(f"{label}: missing document or version mismatch")
    quote = item["quote"]
    if not isinstance(quote, str) or not quote.strip() or len(quote) > 500:
        raise ValueError(f"{label}: provide an exact quote up to 500 characters")
    text = source["text"]
    start = text.find(quote)
    if start < 0:
        raise ValueError(f"{label}: quote not found")
    if text.find(quote, start + 1) != -1:
        raise ValueError(f"{label}: ambiguous quotation")
    return {**item, "start": start, "end": start + len(quote), "sha256": source["sha256"]}


def _overlap(left, right):
    return (left["id"] == right["id"] and left["start"] < right["end"] and right["start"] < left["end"])


def _mentions(anchor, day):
    return re.search(r"(?<![0-9])" + day.isoformat() + r"(?![0-9])", anchor["quote"]) is not None


def _business(trigger, offset, calendar, as_of):
    required = {"calendar_id", "verified", "verified_on", "valid_from", "valid_to", "weekend_days", "holidays"}
    if not isinstance(calendar, dict) or set(calendar) != required:
        raise ValueError("Explicit business calendar, coverage and holidays required")
    _label(calendar["calendar_id"])
    start = _parse_strict_date(calendar["valid_from"], "valid_from")
    end = _parse_strict_date(calendar["valid_to"], "valid_to")
    verified = _parse_strict_date(calendar["verified_on"], "verified_on")
    if verified > as_of or not start <= trigger <= end:
        raise ValueError("Calendar observation or trigger outside supported window")
    holidays = calendar["holidays"]
    if not isinstance(holidays, list) or len(holidays) > 1000:
        raise ValueError("Expected explicit bounded holiday dates")
    for value in holidays:
        if not start <= _parse_strict_date(value, "holiday") <= end:
            raise ValueError("Holiday outside calendar window")
    parsed = load_calendar(calendar)
    if (len(parsed["weekend_days"]) >= 7 or len(parsed["weekend_days"]) != len(calendar["weekend_days"])
            or len(parsed["holidays"]) != len(holidays)):
        raise ValueError("Invalid or duplicate calendar days")
    value = add_days(trigger.isoformat(), offset, "business-days", calendar)["deadline"]
    if value > end.isoformat():
        raise ValueError("Business calendar does not cover the calculated deadline")
    return date.fromisoformat(value)


def _deadline(item, trigger, as_of):
    basis = item["basis"]
    count = _number(item["offset"], 1200 if basis == "months" else 3660)
    if "calendar" in item and basis != "business-days":
        raise ValueError("Calendar only supported for business days")
    if "month_rule" in item and basis != "months":
        raise ValueError("Month rule only supported for months")
    if basis == "calendar":
        return trigger + timedelta(days=count)
    if basis == "business-days":
        return _business(trigger, count, item.get("calendar"), as_of)
    if basis != "months" or item.get("month_rule") not in ("clip", "preserve_end"):
        raise ValueError("Choose calendar, business-days or months with clip or preserve_end")
    year, month = divmod(trigger.year * 12 + trigger.month - 1 + count, 12)
    last = monthrange(year, month + 1)[1]
    preserve = item["month_rule"] == "preserve_end" and trigger.day == monthrange(trigger.year, trigger.month)[1]
    return date(year, month + 1, last if preserve else min(last, trigger.day))


def _row(item, documents, as_of):
    row = dict(id=item["id"], title=item["id"], owner=None, source=None, renewal_date=None, due_date=None,
               reminder_date=None, state="blocked", blockers=[], completion=None)
    try:
        if set(item) - _REQUIRED - _OPTIONAL:
            raise ValueError("Unknown obligation fields")
        row["title"] = _label(item.get("title"))
        row["owner"] = _label(item.get("owner"))
        missing = _REQUIRED - set(item)
        if missing:
            raise ValueError("Missing " + ", ".join(sorted(missing)))
        source = _anchor(item["source"], documents, "source")
        row["source"] = source
        execution = _anchor(item["execution_source"], documents, "execution_source")
        if _overlap(execution, source):
            raise ValueError("Distinct execution evidence is required")
        row["execution_source"] = execution
        trigger = _parse_strict_date(item["trigger"], "trigger")
        evidence = _anchor(item.get("trigger_source", item["source"]), documents, "trigger_source")
        if not _mentions(evidence, trigger):
            raise ValueError("Trigger date missing from evidence")
        row["trigger_source"] = evidence
        target = _deadline(item, trigger, as_of)
        notice = _number(item.get("notice_days", 0), 3660)
        due = target - timedelta(days=notice)
        reminder = due - timedelta(days=_number(item["reminder_days"], 3660))
        state = ("overdue" if as_of > due else "due_today" if as_of == due else
                 "reminder_due" if as_of >= reminder else "upcoming")
        if "completion" in item:
            provided = item["completion"]
            if not isinstance(provided, dict) or set(provided) != {"date", "source"}:
                raise ValueError("Completion date and separate evidence required")
            recorded = _parse_strict_date(provided["date"], "completion")
            proof = _anchor(provided["source"], documents, "completion")
            if (recorded > as_of or not _mentions(proof, recorded)
                    or ("notice_days" not in item and recorded < trigger)
                    or any(_overlap(proof, other) for other in (source, evidence, execution))):
                raise ValueError("Completion evidence unavailable, reused or future-dated")
            state = "completion_recorded"
            row["completion"] = {"date": recorded.isoformat(), "source": proof, "after_due": recorded > due}
        if "calendar" in item:
            row["calendar_id"] = item["calendar"]["calendar_id"]
        if "month_rule" in item:
            row["month_rule"] = item["month_rule"]
        row.update(state=state, due_date=due.isoformat(), reminder_date=reminder.isoformat(),
                   renewal_date=target.isoformat() if "notice_days" in item else None,
                   basis=item["basis"], offset=item["offset"], trigger=item["trigger"],
                   notice_days=notice, reminder_days=item["reminder_days"])
    except (ValueError, OverflowError) as exc:
        row["blockers"] = [str(exc)]
    return row


def calculate(payload: dict[str, Any]) -> dict[str, Any]:
    if payload == {"action": "example"}:
        return _example()
    if (not isinstance(payload, dict) or set(payload) != {"action", "as_of", "documents", "obligations"}
            or payload["action"] != "review"):
        raise ValueError("Supply action review, as_of, documents and obligations")
    as_of = _parse_strict_date(payload["as_of"], "as_of")
    inputs = payload["documents"]
    records = payload["obligations"]
    if not isinstance(inputs, list) or len(inputs) > 100 or not isinstance(records, list) or not 1 <= len(records) <= 500:
        raise ValueError("Expected at most 100 documents and 1–500 obligations")
    docs = {}
    total = 0
    for doc in inputs:
        if not isinstance(doc, dict) or set(doc) != {"id", "version", "text"} or not isinstance(doc["text"], str):
            raise ValueError("Expected document id, version and text")
        name = _identifier(doc["id"])
        _identifier(doc["version"])
        total += len(doc["text"])
        if name in docs or total > 2_000_000:
            raise ValueError("Duplicate document ID or excessive source size")
        docs[name] = dict(doc, sha256=sha256(doc["text"].encode()).hexdigest())
    ids = set()
    rows = []
    for item in records:
        if not isinstance(item, dict) or _identifier(item.get("id")) in ids:
            raise ValueError("Expected a unique obligation ID")
        ids.add(item["id"])
        rows.append(_row(item, docs, as_of))
    blockers = [f"{row['id']}: {reason}" for row in rows for reason in row["blockers"]]
    return {"status": "blocked" if blockers else "draft", "rows": rows, "blockers": blockers,
            "as_of": as_of.isoformat(), "manual_only": True, **FLAGS,
            "limitation": "Supplied facts and date rules only. Execution, completion, calendar, deadlines and service "
                          "are unverified. No reminders scheduled and no external action taken."}
