"""Local, draft-only M01 operations. Actor labels do not authenticate reviewers."""
from typing import Any

from .round_decisions import _active_decisions
from .services_rounds import EXCLUSIVE, review_rounds
from .services_workflow import assemble_review
from .workspace_store import ConflictError


def demo() -> dict[str, Any]:
    """Build the fictional M01 pack without depending on a checkout or sample files."""
    answers = {"customer": "Northstar Sample Customer", "supplier": "Lantern Sample Supplier",
               "start_date": "2027-01-01", "monthly_fee_gbp": 10000, "term_months": 12}
    scenario = {"role": "customer", "paid_gbp": 10000, "floor_gbp": 60000, "claim_gbp": 80000, "prior_gbp": 0}
    supplier = assemble_review({"answers": answers, "scenario": dict(scenario, role="supplier")})
    counter = dict(supplier["drafts"], MSA=supplier["proposal"])
    counter["SLA"] = "\n".join(EXCLUSIVE if line.startswith("2.2 ") else line for line in counter["SLA"].splitlines())
    return {"title": "M01 services negotiation", "actor": "Sample reviewer",
            "request": {"answers": answers, "scenario": scenario}, "counter": counter}


def _label(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or not value.isprintable():
        raise ValueError("Expected a short printable label")
    return value.strip()


def _check(payload, keys):
    if not isinstance(payload, dict) or set(payload) != keys:
        raise ValueError("Expected only " + ", ".join(sorted(keys)))
    return _label(payload["actor"], 128)


def _current(store, matter_id, revision):
    if type(revision) is not int or revision < 1:
        raise ValueError("Expected a positive integer revision")
    current = store.get(matter_id)
    if current["revision"] != revision:
        raise ConflictError("Matter changed. Reload before editing.")
    return current["data"]


def _data(request, counter, history):
    # Retain withdrawn units in storage, but only current units participate in the gate.
    _active_decisions(["MSA:8.1", "SLA:2.2"], history)
    report = review_rounds(request, counter, [])
    units = {change["unit"] for change in report["diff"]["changes"]}
    scoped = [event for event in history if event["unit"] in units]
    if scoped:
        report = review_rounds(request, counter, scoped)
    return {"request": request, "counter": counter, "history": history, "report": report}


def create(store, payload):
    actor = _check(payload, {"title", "actor", "request", "counter"})
    title = _label(payload["title"], 160)
    return store.create(title, _data(payload["request"], payload["counter"], []), actor)


def _event(history, unit, snapshot, actor, action, version, reason):
    previous = next((row["id"] for row in reversed(history) if row["unit"] == unit), None)
    return {"id": f"D{len(history) + 1}", "unit": unit, "snapshot_sha256": snapshot,
            "reviewer": actor, "action": action, "version": version, "reason": reason,
            "supersedes": previous}


def decide(store, matter_id, payload):
    actor = _check(payload, {"actor", "revision", "snapshot_sha256", "unit", "action", "version", "reason"})
    current = _current(store, matter_id, payload["revision"])
    report = current["report"]
    snapshot = report["snapshot_sha256"]
    if payload["snapshot_sha256"] != snapshot:
        raise ConflictError("Snapshot changed. Reload before recording a choice.")
    unit = payload["unit"]
    if unit not in [item["unit"] for item in report["diff"]["changes"]]:
        raise ValueError("Select a changed unit")
    row = _event(current["history"], unit, snapshot, actor, payload["action"], payload["version"], payload["reason"])
    history = [*current["history"], row]
    data = _data(current["request"], current["counter"], history)
    if data["report"]["snapshot_sha256"] != snapshot:
        raise ConflictError("The review engine produced a different snapshot. Rebuild the review.")
    return store.append(matter_id, payload["revision"], data, actor)


def revise(store, matter_id, payload):
    actor = _check(payload, {"actor", "revision", "counter"})
    current = _current(store, matter_id, payload["revision"])
    history = list(current["history"])
    data = _data(current["request"], payload["counter"], history)
    snapshot = data["report"]["snapshot_sha256"]
    if snapshot == current["report"]["snapshot_sha256"]:
        raise ValueError("Counterproposal is unchanged")
    # A return to old bytes must not resurrect selections made before an intervening revision.
    active = _active_decisions(["MSA:8.1", "SLA:2.2"], history)
    for unit, last in active.items():
        if last["snapshot_sha256"] == snapshot and last["action"] == "select_draft":
            history.append(_event(history, unit, snapshot, "System", "needs_more_facts", None,
                                  "An earlier counterproposal was restored. Review the draft choice again."))
    if len(history) != len(current["history"]):
        data = _data(current["request"], payload["counter"], history)
    return store.append(matter_id, payload["revision"], data, actor)
