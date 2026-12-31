"""Read legacy handovers conservatively. Readiness never authorises an action."""
from typing import Any

DRAFT = "DRAFT_FOR_SOLICITOR_REVIEW"
BLOCKED = "BLOCKED_OR_PROVISIONAL"
LEGACY = "DRAFT_FOR_PROFESSIONAL_REVIEW"


def review_status(payload: dict[str, Any]) -> str:
    """Require agreement across supplied status fields and blocker evidence."""
    summary = payload.get("summary", {})
    if not isinstance(summary, dict):
        return BLOCKED
    found = False
    for section in (payload, summary):
        if "status" in section:
            if section["status"] not in (DRAFT, LEGACY):
                return BLOCKED
            found = True
        blockers = section.get("blockers", [])
        if not isinstance(blockers, list) or blockers:
            return BLOCKED
        for key in ("computed_blockers", "computed_blocker_count"):
            count = section.get(key, 0)
            if type(count) is not int or count != 0:
                return BLOCKED
    return DRAFT if found else BLOCKED
