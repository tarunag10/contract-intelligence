"""Read-only source monitoring. A hash change is a review trigger, not a rule update."""
from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .knowledge_paths import knowledge_path
from .validation import load_json_file_strict

ALLOWED_HOST_SUFFIXES = (
    "legislation.gov.uk",
    "nationalarchives.gov.uk",
    "findcaselaw.nationalarchives.gov.uk",
    "justice.gov.uk",
    "gov.uk",
    "ico.org.uk",
    "cma.gov.uk",
)

DEFAULT_TIMEOUT = 15
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_PATH = ROOT / "knowledge/authorities/rules.json"
DEFAULT_PLAYBOOK_PATH = ROOT / "knowledge/clauses/playbook.json"
RULES_REL = "knowledge/authorities/rules.json"
PLAYBOOK_REL = "knowledge/clauses/playbook.json"
SOURCE_INDEX_REL = "knowledge/authorities/source-index.json"

# Deterministic keyword links used only to point a reviewer at entries that may
# need checking. This is not a statement of legal dependency or legal effect.
PLAYBOOK_TOPIC_LINKS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("limitation", ("PB-DISPUTE-RESOLUTION",)),
    ("third-party", ("PB-ENTIRE-AGREEMENT",)),
    ("third party", ("PB-ENTIRE-AGREEMENT",)),
    ("ucta", ("PB-LIAB-CAP", "PB-LIAB-CONSEQUENTIAL")),
    ("consumer", ("PB-LIAB-CAP", "PB-LIAB-CONSEQUENTIAL")),
    ("misrepresentation", ("PB-ENTIRE-AGREEMENT",)),
    ("misrep", ("PB-ENTIRE-AGREEMENT",)),
    ("late payment", ("PB-INTEREST",)),
    ("late-payment", ("PB-INTEREST",)),
    ("company-execution", ("PB-GUARANTEE",)),
    ("company authority", ("PB-GUARANTEE",)),
    ("electronic-execution", ("PB-GUARANTEE",)),
    ("electronic signatures", ("PB-GUARANTEE",)),
    ("data", ("PB-DATA-PROCESSING",)),
    ("gdpr", ("PB-DATA-PROCESSING",)),
    ("ico", ("PB-DATA-PROCESSING",)),
    ("bribery", ("PB-SANCTIONS",)),
    ("sanctions", ("PB-SANCTIONS",)),
    ("competition", ("PB-EXCLUSIVITY", "PB-RPM")),
    ("exclusivity", ("PB-EXCLUSIVITY",)),
    ("penalty", ("PB-LIQUIDATED-DAMAGES",)),
    ("liquidated", ("PB-LIQUIDATED-DAMAGES",)),
    ("notice", ("PB-NOTICES",)),
    ("termination", ("PB-TERMINATION-BREACH", "PB-TERMINATION-CONVENIENCE")),
    ("force majeure", ("PB-FORCE-MAJEURE",)),
    ("indemn", ("PB-INDEMNITY-GENERAL", "PB-INDEMNITY-IP")),
    ("exclusion", ("PB-LIAB-CONSEQUENTIAL",)),
    ("construction", ("PB-LIAB-CONSEQUENTIAL",)),
    ("implied", ("PB-ENTIRE-AGREEMENT",)),
    ("good faith", ("PB-ENTIRE-AGREEMENT",)),
    ("insurance", ("PB-INSURANCE",)),
    ("dispute", ("PB-DISPUTE-RESOLUTION",)),
    ("cpr", ("PB-DISPUTE-RESOLUTION",)),
    ("pre-action", ("PB-DISPUTE-RESOLUTION",)),
    ("assignment", ("PB-ASSIGNMENT",)),
    ("confidential", ("PB-CONFIDENTIALITY",)),
)

REVIEW_WORKFLOW = "detect -> research -> approve -> publish"


def _host_allowed(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    for suffix in ALLOWED_HOST_SUFFIXES:
        if host == suffix or host.endswith("." + suffix):
            return True
    return False


def _fingerprint(url: str, body: bytes) -> str:
    digest = hashlib.sha256(body).hexdigest()
    return hashlib.sha256(f"{url}\n{digest}".encode("utf-8")).hexdigest()


def _default_fetcher(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "contract-intelligence-source-watch/1.0 (read-only)"})
    with urllib.request.urlopen(request, timeout=DEFAULT_TIMEOUT) as response:  # noqa: S310 - host checked before call
        return response.read(2 * 1024 * 1024)


def watch_sources(
    source_index_path: str | Path,
    *,
    allow_network: bool = False,
    cache_dir: str | Path = ".source-watch-cache",
    fetcher: Callable[[str], bytes] | None = None,
) -> dict[str, Any]:
    """Check source fingerprints. Offline by default; never edits rules."""
    path = Path(source_index_path)
    data = load_json_file_strict(path)
    sources = data if isinstance(data, list) else data.get("sources", []) if isinstance(data, dict) else []
    if not isinstance(sources, list):
        raise ValueError("source index must be a list or contain a sources list")
    cache = Path(cache_dir)
    fetch = fetcher or _default_fetcher
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    checked = 0
    for source in sources:
        if not isinstance(source, dict):
            continue
        sid = source.get("id")
        url = source.get("url")
        if not isinstance(sid, str) or not isinstance(url, str):
            continue
        if not allow_network:
            skipped.append({"id": sid, "reason": "offline_default"})
            continue
        if not _host_allowed(url):
            skipped.append({"id": sid, "reason": "host_not_allowlisted"})
            continue
        cache_file = cache / f"{hashlib.sha256(sid.encode('utf-8')).hexdigest()}.json"
        previous = None
        if cache_file.is_file():
            try:
                previous = load_json_file_strict(cache_file).get("fingerprint")
            except (OSError, ValueError):
                previous = None
        try:
            body = fetch(url)
        except Exception as exc:  # noqa: BLE001 - network boundary
            skipped.append({"id": sid, "reason": f"fetch_error:{type(exc).__name__}"})
            continue
        checked += 1
        current = _fingerprint(url, body)
        cache.mkdir(parents=True, exist_ok=True)
        temp = cache_file.with_suffix(".tmp")
        temp.write_text(
            json.dumps({"source_id": sid, "url": url, "fingerprint": current}, indent=2) + "\n",
            encoding="utf-8",
        )
        temp.replace(cache_file)
        if previous is None:
            candidates.append({"source_id": sid, "url": url, "change": "baseline_recorded"})
        elif previous != current:
            candidates.append({"source_id": sid, "url": url, "change": "content_fingerprint_changed"})
    return {
        "mode": "network_read_only" if allow_network else "offline",
        "network_used": bool(allow_network and checked),
        "checked": checked,
        "source_count": len([s for s in sources if isinstance(s, dict)]),
        "candidates": candidates,
        "skipped": skipped,
        "rule_updates_applied": False,
        "note": "Source monitoring is read-only. A fingerprint change is a review trigger, not a legal update. Use detect -> research -> approve -> publish with a qualified reviewer.",
        "human_review_required": True,
    }


def _load_change_list(changes_or_report: Any) -> list[dict[str, Any]]:
    data = changes_or_report
    if isinstance(data, (str, Path)):
        data = load_json_file_strict(Path(data))
    if isinstance(data, dict):
        if isinstance(data.get("candidates"), list):
            raw = data["candidates"]
        elif isinstance(data.get("changes"), list):
            raw = data["changes"]
        elif "source_id" in data or "id" in data:
            raw = [data]
        else:
            raise ValueError("report must contain a candidates or changes list")
    elif isinstance(data, list):
        raw = data
    else:
        raise ValueError("changes must be a list, report object or path to one")
    result: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        source_id = item.get("source_id") or item.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            continue
        result.append(item)
    return result


def _load_rules(rules_path: str | Path | None) -> list[dict[str, Any]]:
    data = load_json_file_strict(Path(rules_path) if rules_path else knowledge_path(RULES_REL))
    rules = data if isinstance(data, list) else data.get("rules", []) if isinstance(data, dict) else []
    if not isinstance(rules, list):
        raise ValueError("rules file must be a list or contain a rules list")
    return [rule for rule in rules if isinstance(rule, dict)]


def _load_playbook(playbook_path: str | Path | None) -> list[dict[str, Any]]:
    data = load_json_file_strict(Path(playbook_path) if playbook_path else knowledge_path(PLAYBOOK_REL))
    entries = data if isinstance(data, list) else data.get("entries", []) if isinstance(data, dict) else []
    if not isinstance(entries, list):
        raise ValueError("playbook file must be a list or contain an entries list")
    return [entry for entry in entries if isinstance(entry, dict)]


def _as_id_list(value: Any) -> list[str]:
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    if isinstance(value, list):
        return [item.strip() for item in value if isinstance(item, str) and item.strip()]
    return []


def _playbook_matches(change_source: dict[str, Any], affected_rules: list[dict[str, Any]], entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    source_id = change_source["source_id"]
    rule_ids = {str(rule.get("id")) for rule in affected_rules if rule.get("id") is not None}
    matches: dict[str, dict[str, Any]] = {}
    for entry in entries:
        clause_id = entry.get("clause_id")
        if not isinstance(clause_id, str) or not clause_id:
            continue
        explicit_sources = set(_as_id_list(entry.get("source_ids"))) | set(_as_id_list(entry.get("source_id")))
        explicit_rules = set(_as_id_list(entry.get("rule_ids"))) | set(_as_id_list(entry.get("rule_id")))
        explicit_authorities = set(_as_id_list(entry.get("authority_ids")))
        if source_id in explicit_sources or source_id in explicit_authorities or (rule_ids & explicit_rules):
            matches[clause_id] = {
                "clause_id": clause_id,
                "clause_family": entry.get("clause_family"),
                "match_reason": "explicit_source_or_rule_link",
            }
    haystack = " ".join(
        [
            source_id,
            str(change_source.get("title") or ""),
            str(change_source.get("url") or ""),
            " ".join(
                f"{rule.get('id', '')} {rule.get('reference', '')} {rule.get('proposition', '')}"
                for rule in affected_rules
            ),
        ]
    ).lower()
    for token, clause_ids in PLAYBOOK_TOPIC_LINKS:
        if token in haystack:
            for clause_id in clause_ids:
                matches.setdefault(
                    clause_id,
                    {
                        "clause_id": clause_id,
                        "clause_family": next((e.get("clause_family") for e in entries if e.get("clause_id") == clause_id), None),
                        "match_reason": f"keyword:{token}",
                    },
                )
    return [matches[key] for key in sorted(matches)]


def build_review_note(
    changes: Any,
    rules_path: str | Path | None = None,
    playbook_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build a draft reviewer note for source changes without editing knowledge.

    ``changes`` may be a source-watch report, a list of change objects or a path
    to a JSON report. Each changed source is mapped to affected rules by
    ``source_id`` and to playbook entries by explicit IDs or a conservative
    keyword link. The output is a review trigger only.
    """
    raw_changes = _load_change_list(changes)
    rules = _load_rules(rules_path)
    entries = _load_playbook(playbook_path)
    changes_out: list[dict[str, Any]] = []
    affected_rule_ids: set[str] = set()
    affected_playbook_ids: set[str] = set()
    unmapped_changes: list[str] = []
    for item in raw_changes:
        source_id = str(item.get("source_id") or item.get("id"))
        metadata = {key: value for key, value in item.items() if key != "id" and value is not None}
        affected_rules = [
            rule
            for rule in rules
            if str(rule.get("source_id") or "") == source_id
        ]
        rule_rows = [
            {
                "id": rule.get("id"),
                "reference": rule.get("reference"),
                "proposition": rule.get("proposition"),
                "source_id": rule.get("source_id"),
                "jurisdiction": rule.get("jurisdiction"),
                "verification_status": rule.get("verification_status") or rule.get("status"),
            }
            for rule in affected_rules
        ]
        affected_rule_ids.update(str(rule["id"]) for rule in rule_rows if rule.get("id"))
        playbook_matches = _playbook_matches({"source_id": source_id, **metadata}, rule_rows, entries)
        affected_playbook_ids.update(match["clause_id"] for match in playbook_matches)
        if not rule_rows and not playbook_matches:
            unmapped_changes.append(source_id)
        changes_out.append(
            {
                "source_id": source_id,
                "url": item.get("url"),
                "title": item.get("title"),
                "change": item.get("change") or item.get("reason") or item.get("status"),
                "changed_text": item.get("changed_text"),
                "previous_fingerprint": item.get("previous_fingerprint") or item.get("previous"),
                "current_fingerprint": item.get("current_fingerprint") or item.get("current") or item.get("fingerprint"),
                "metadata": metadata,
                "affected_rules": rule_rows,
                "affected_playbook_entries": playbook_matches,
                "no_mapped_dependencies": not rule_rows and not playbook_matches,
            }
        )
    return {
        "status": "draft_review_note",
        "draft_only": True,
        "human_approval_required": True,
        "human_review_required": True,
        "external_action_authorised": False,
        "rule_updates_applied": False,
        "canonical_knowledge_modified": False,
        "reviewer_workflow": REVIEW_WORKFLOW,
        "note": (
            "Source changes are review triggers, not legal updates or legal conclusions. "
            "A qualified reviewer must research the current source, approve any change and publish it separately. "
            "No canonical rule or playbook entry was changed."
        ),
        "counts": {
            "changes": len(changes_out),
            "affected_rules": len(affected_rule_ids),
            "affected_playbook_entries": len(affected_playbook_ids),
            "unmapped_changes": len(unmapped_changes),
        },
        "affected_rule_ids": sorted(affected_rule_ids),
        "affected_playbook_ids": sorted(affected_playbook_ids),
        "unmapped_changes": sorted(unmapped_changes),
        "changes": changes_out,
    }


def _render_review_note_markdown(note: dict[str, Any]) -> str:
    lines = [
        "# Draft source review note",
        "",
        f"- Status: `{note['status']}`",
        f"- Reviewer workflow: `{note['reviewer_workflow']}`",
        "- Human approval required: `true`",
        "- External action authorised: `false`",
        "- Rule updates applied: `false`",
        f"- Note: {note['note']}",
        "",
        "## Changed sources",
        "",
    ]
    for change in note["changes"]:
        lines.append(f"### {change['source_id']}")
        lines.append("")
        if change.get("change"):
            lines.append(f"- Change: `{change['change']}`")
        if change.get("url"):
            lines.append(f"- URL: {change['url']}")
        if change.get("title"):
            lines.append(f"- Title: {change['title']}")
        if change.get("changed_text"):
            lines.append(f"- Changed text: {change['changed_text']}")
        rules = change.get("affected_rules", [])
        if rules:
            lines.append("- Affected rules:")
            for rule in rules:
                lines.append(f"  - `{rule.get('id')}` ({rule.get('reference')})")
        else:
            lines.append("- Affected rules: none mapped")
        playbook = change.get("affected_playbook_entries", [])
        if playbook:
            lines.append("- Playbook entries to review:")
            for entry in playbook:
                lines.append(f"  - `{entry.get('clause_id')}` ({entry.get('clause_family')}) [{entry.get('match_reason')}]")
        else:
            lines.append("- Playbook entries to review: none mapped")
        if change.get("no_mapped_dependencies"):
            lines.append("- Flag: no mapped rule or playbook dependency; assign a reviewer manually.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_review_note(
    changes_or_path: Any,
    output_path: str | Path,
    rules_path: str | Path | None = None,
    playbook_path: str | Path | None = None,
) -> dict[str, Any]:
    """Write a draft source review note to a new file; never edit canonical knowledge."""
    output = Path(output_path)
    resolved = output.resolve()
    knowledge_root = (ROOT / "knowledge").resolve()
    if resolved == knowledge_root or knowledge_root in resolved.parents:
        raise ValueError("review note output must not be inside the canonical knowledge directory")
    if isinstance(changes_or_path, (str, Path)) and resolved == Path(changes_or_path).resolve():
        raise ValueError("output must differ from the input report")
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    note = build_review_note(changes_or_path, rules_path=rules_path, playbook_path=playbook_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    content = (
        _render_review_note_markdown(note)
        if output.suffix.lower() in (".md", ".markdown")
        else json.dumps(note, indent=2) + "\n"
    )
    with output.open("x", encoding="utf-8") as stream:
        stream.write(content)
    return note
