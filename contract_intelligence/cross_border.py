"""Deterministic cross-border routing aid for England and Wales matters.

This module flags text and metadata that need specialist review. It does not
decide governing law, jurisdiction, enforcement or legal effect.
"""
from __future__ import annotations

import re
from typing import Any, Iterator

ENGLAND_WALES_JURISDICTIONS = {
    "england and wales",
    "england & wales",
    "england",
    "wales",
    "english law",
    "english",
}

CATEGORIES = (
    "foreign_governing_law",
    "foreign_forum",
    "foreign_party_address",
    "non_gbp_currency",
    "foreign_matter_jurisdiction",
)

# Governing law: capture the place after "laws of" when it is capitalised. The
# separate lower-case pattern catches common foreign names written in lower case.
LAW_OF_PLACE_PATTERNS = (
    re.compile(
        r"\b(?:governed by|subject to|construed under|under)\s+(?:the\s+)?(?:laws?|law)\s+of\s+(?:the\s+)?"
        r"([A-Z][A-Za-z.'’\-]*(?:\s+(?:of\s+)?[A-Z][A-Za-z.'’\-]*){0,4})"
    ),
    re.compile(
        r"\b(?:the\s+)?(?:laws?|law)\s+of\s+(?:the\s+)?"
        r"([A-Z][A-Za-z.'’\-]*(?:\s+(?:of\s+)?[A-Z][A-Za-z.'’\-]*){0,4})"
    ),
)
FOREIGN_LAW_LOWER_RE = re.compile(
    r"\b(?:governed by|subject to|under)?\s*(?:the\s+)?(?:laws?|law)\s+of\s+(?:the\s+)?"
    r"(new york|california|delaware|singapore|ruritania|germany|france|india|china|japan|"
    r"australia|canada|ireland|scotland|northern ireland|united states|usa|uae|hong kong|"
    r"switzerland|netherlands|spain|italy|ontario|quebec|dubai|cayman islands)\b",
    re.I,
)
FOREIGN_ADJECTIVE_LAW_RE = re.compile(
    r"\b(German|French|Spanish|Italian|Dutch|Belgian|Irish|Scottish|Indian|Chinese|Japanese|"
    r"Singaporean|Australian|Canadian|American|New York|California|Delaware|Swiss|UAE)\s+law\b",
    re.I,
)
ALLOWED_LAW_PLACES = {"england", "wales", "england and wales", "england & wales", "english"}

COURT_OF_RE = re.compile(
    r"\bcourts?\s+of\s+(?:the\s+)?"
    r"([A-Z][A-Za-z.'’\-]*(?:\s+(?:of\s+)?[A-Z][A-Za-z.'’\-]*){0,4})"
)
COURT_LOWER_RE = re.compile(
    r"\bcourts?\s+of\s+(?:the\s+)?"
    r"(new york|california|delaware|singapore|ruritania|germany|france|india|china|japan|"
    r"australia|canada|ireland|scotland|northern ireland|united states|usa|uae|hong kong|"
    r"switzerland|netherlands|spain|italy|ontario|quebec|dubai|cayman islands)\b",
    re.I,
)
SEAT_RE = re.compile(
    r"\bseat\s+of\s+(?:the\s+)?arbitration\s+(?:shall\s+be|is|will\s+be|shall\s+be\s+in)?\s*(?:in\s+)?"
    r"([A-Za-z][A-Za-z.'’\-]*(?:\s+[A-Za-z][A-Za-z.'’\-]*){0,3})",
    re.I,
)
ARBITRATION_IN_RE = re.compile(
    r"\barbitration\s+(?:shall\s+be\s+)?(?:seated|held|conducted|takes?\s+place)\s+in\s+"
    r"([A-Za-z][A-Za-z.'’\-]*(?:\s+[A-Za-z][A-Za-z.'’\-]*){0,3})",
    re.I,
)
ALLOWED_FORUM_PLACES = {"england", "wales", "england and wales", "england & wales", "english", "london", "united kingdom", "uk"}

FOREIGN_COUNTRIES = (
    "united states", "usa", "u.s.a", "u.s.", "canada", "australia", "singapore", "germany", "france",
    "india", "china", "japan", "hong kong", "united arab emirates", "uae", "saudi arabia", "switzerland",
    "netherlands", "belgium", "spain", "italy", "ireland", "south africa", "new zealand", "brazil", "mexico",
    "cayman islands", "british virgin islands", "luxembourg", "sweden", "norway", "denmark", "finland",
    "poland", "portugal", "austria", "greece", "turkey", "israel", "south korea", "malaysia", "indonesia",
    "thailand", "vietnam", "philippines", "pakistan", "bangladesh", "nigeria", "kenya", "egypt", "argentina",
    "chile", "colombia", "peru", "ruritania",
)
FOREIGN_US_STATES = (
    "new york", "california", "texas", "delaware", "florida", "illinois", "massachusetts", "washington",
    "new jersey", "pennsylvania", "georgia", "virginia", "ohio", "michigan", "arizona", "colorado",
    "nevada", "oregon", "maryland",
)
FOREIGN_COUNTRY_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(name) for name in sorted(FOREIGN_COUNTRIES, key=len, reverse=True)) + r")\b",
    re.I,
)
US_STATE_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(name) for name in FOREIGN_US_STATES) + r")\b",
    re.I,
)
US_ZIP_RE = re.compile(r",\s*[A-Z]{2}\s+\d{5}(?:-\d{4})?\b")
UK_POSTCODE_RE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.I)
UK_ADDRESS_HINT_RE = re.compile(r"\b(?:united kingdom|uk|england|wales|scotland|northern ireland|london|manchester|birmingham|leeds|bristol|glasgow|edinburgh)\b", re.I)
ADDRESS_LABEL_RE = re.compile(
    r"(?im)^\s*(?:address|registered office|principal place of business|notices?\s+address)\s*[:\-]\s*(.+)$"
)

CURRENCY_CODE_RE = re.compile(r"(?<![A-Za-z])(?:USD|EUR|SGD|AUD|CAD|JPY|CHF|AED|HKD|NZD|INR|CNY|RMB|ZAR|SEK|NOK|DKK)(?![A-Za-z])")
CURRENCY_SYMBOL_RE = re.compile(r"(?:US\$|A\$|C\$|S\$|HK\$|NZ\$|[€$¥₹₩₽])")
CURRENCY_WORD_RE = re.compile(
    r"\b(?:US dollars?|U\.S\. dollars?|euros?|Singapore dollars?|Australian dollars?|Canadian dollars?|"
    r"Hong Kong dollars?|Japanese yen|Swiss francs?|UAE dirhams?|Indian rupees?)\b",
    re.I,
)


def _normalise(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().lower().replace("&", "and").split())


def _clean_place(raw: str) -> str:
    text = raw.strip().strip(".,;:()[]")
    # Keep the first place when a phrase continues with a conjunction or comma.
    first = re.split(r"\s+(?:and|or)\s+|[,;]", text, maxsplit=1)[0]
    return " ".join(first.split()).strip().lower()


def _quote(text: str, start: int, end: int, radius: int = 60) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    return " ".join(text[left:right].split())[:500]


def _iter_text_units(payload: dict[str, Any]) -> Iterator[tuple[str, str, str]]:
    documents = payload.get("documents")
    if documents is not None and not isinstance(documents, list):
        raise ValueError("documents must be a list")
    for index, doc in enumerate(documents or []):
        if isinstance(doc, str):
            yield f"D{index + 1}", "document", doc
            continue
        if not isinstance(doc, dict):
            continue
        doc_id = str(doc.get("document_id") or doc.get("id") or f"D{index + 1}")
        pages = doc.get("pages")
        if isinstance(pages, list):
            for page_index, page in enumerate(pages):
                if isinstance(page, dict):
                    page_no = page.get("page") or page.get("page_number") or page_index + 1
                    if page.get("unreadable") is True:
                        continue
                    text = page.get("text")
                else:
                    page_no = page_index + 1
                    text = page
                if isinstance(text, str) and text:
                    yield doc_id, f"page:{page_no}", text
        else:
            text = doc.get("text")
            if isinstance(text, str) and text:
                yield doc_id, "document", text
    if isinstance(payload.get("text"), str) and payload["text"]:
        yield str(payload.get("document_id") or "matter-text"), "document", payload["text"]


class _Collector:
    def __init__(self) -> None:
        self.flags: list[dict[str, Any]] = []
        self._keys: set[tuple[Any, ...]] = set()

    def add(
        self,
        category: str,
        reason: str,
        *,
        document_id: str | None,
        locator: str,
        quote: str | None,
        matched: str | None = None,
        anchor: int = 0,
    ) -> None:
        key = (category, document_id, locator.split(":", 1)[0], anchor // 40)
        if key in self._keys:
            return
        self._keys.add(key)
        flag: dict[str, Any] = {
            "category": category,
            "reason": reason,
            "document_id": document_id,
            "locator": locator,
            "quote": quote,
        }
        if matched is not None:
            flag["matched"] = matched
        self.flags.append(flag)


def _scan_text(unit: tuple[str, str, str], collector: _Collector) -> None:
    doc_id, prefix, text = unit

    def add_from_match(category: str, match: re.Match[str], reason: str) -> None:
        start, end = match.span()
        quote = _quote(text, start, end)
        collector.add(
            category,
            reason,
            document_id=doc_id,
            locator=f"{prefix}:quote:{quote}",
            quote=quote,
            matched=match.group(0).strip(),
            anchor=start,
        )

    for pattern in LAW_OF_PLACE_PATTERNS:
        for match in pattern.finditer(text):
            place = _clean_place(match.group(1))
            if place in ALLOWED_LAW_PLACES:
                continue
            if not place or place in {"the", "this", "any", "agreement", "contract"}:
                continue
            add_from_match(
                "foreign_governing_law",
                match,
                f"Governing law appears to refer to {match.group(1).strip()}, which is outside England and Wales; route to specialist review.",
            )
    for match in FOREIGN_LAW_LOWER_RE.finditer(text):
        add_from_match(
            "foreign_governing_law",
            match,
            f"Governing law reference mentions {match.group(1)}, which is outside England and Wales; route to specialist review.",
        )
    for match in FOREIGN_ADJECTIVE_LAW_RE.finditer(text):
        add_from_match(
            "foreign_governing_law",
            match,
            f"Governing law reference mentions {match.group(0)}, which is outside England and Wales; route to specialist review.",
        )

    for match in COURT_OF_RE.finditer(text):
        place = _clean_place(match.group(1))
        if place in ALLOWED_FORUM_PLACES or place.startswith("england") or place.startswith("wales"):
            continue
        if not place:
            continue
        add_from_match(
            "foreign_forum",
            match,
            f"Court or forum reference appears to point to {match.group(1).strip()}, outside England and Wales; route to specialist review.",
        )
    for match in COURT_LOWER_RE.finditer(text):
        place = _clean_place(match.group(1))
        if place in ALLOWED_FORUM_PLACES:
            continue
        add_from_match(
            "foreign_forum",
            match,
            f"Court or forum reference mentions {match.group(1)}, outside England and Wales; route to specialist review.",
        )
    for pattern in (SEAT_RE, ARBITRATION_IN_RE):
        for match in pattern.finditer(text):
            raw_place = re.split(r"\s+(?:and|or)\s+|[,;.]", match.group(1), maxsplit=1)[0]
            place = " ".join(raw_place.split()).strip().lower()
            if place in ALLOWED_FORUM_PLACES or place.startswith("england") or place.startswith("wales"):
                continue
            if not place:
                continue
            add_from_match(
                "foreign_forum",
                match,
                f"Arbitration seat or venue appears to be {raw_place.strip()}, outside England and Wales; route to specialist review.",
            )

    for match in ADDRESS_LABEL_RE.finditer(text):
        address = match.group(1).strip()
        foreign, reason = _address_status(address)
        if foreign:
            start, end = match.span(1)
            quote = _quote(text, start, end)
            collector.add(
                "foreign_party_address",
                reason,
                document_id=doc_id,
                locator=f"{prefix}:quote:{quote}",
                quote=quote,
                matched=address[:200],
                anchor=start,
            )

    for pattern, reason in (
        (CURRENCY_CODE_RE, "Currency code appears to be non-GBP; confirm currency, payment and enforcement implications."),
        (CURRENCY_SYMBOL_RE, "Currency symbol appears to be non-GBP; confirm currency, payment and enforcement implications."),
        (CURRENCY_WORD_RE, "Currency wording appears to be non-GBP; confirm currency, payment and enforcement implications."),
    ):
        for match in pattern.finditer(text):
            add_from_match("non_gbp_currency", match, reason)


def _address_status(address: str, country: str | None = None) -> tuple[bool, str]:
    if country and isinstance(country, str) and country.strip():
        normal_country = _normalise(country)
        if normal_country not in {
            "united kingdom", "uk", "england", "wales", "england and wales", "great britain",
            "scotland", "northern ireland",
        }:
            return True, f"Party country is {country.strip()!r}, outside the United Kingdom; route to specialist review."
    if not isinstance(address, str) or not address.strip():
        return False, ""
    text = address.strip()
    # An explicit foreign country or US state/zip wins even if a UK hint exists.
    country_match = FOREIGN_COUNTRY_RE.search(text)
    state_match = US_STATE_RE.search(text)
    zip_match = US_ZIP_RE.search(text)
    if country_match or state_match or zip_match:
        detail = (country_match.group(0) if country_match else state_match.group(0) if state_match else "US ZIP code")
        return True, f"Party address appears to be outside the United Kingdom ({detail}); route to specialist review."
    if UK_POSTCODE_RE.search(text) or UK_ADDRESS_HINT_RE.search(text):
        return False, ""
    return False, ""


def route_cross_border(payload: dict[str, Any]) -> dict[str, Any]:
    """Flag cross-border indicators in a matter payload for specialist review."""
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    units = list(_iter_text_units(payload))
    collector = _Collector()

    jurisdiction = payload.get("jurisdiction")
    if isinstance(jurisdiction, str) and jurisdiction.strip():
        if _normalise(jurisdiction) not in ENGLAND_WALES_JURISDICTIONS:
            collector.add(
                "foreign_matter_jurisdiction",
                f"Matter jurisdiction is {jurisdiction.strip()!r}, not England and Wales; route to specialist review.",
                document_id="matter",
                locator="matter:jurisdiction",
                quote=jurisdiction.strip()[:500],
                matched=jurisdiction.strip(),
            )

    for unit in units:
        _scan_text(unit, collector)

    parties = payload.get("parties")
    if parties is not None and not isinstance(parties, (list, dict)):
        raise ValueError("parties must be a list or object")
    party_items: list[Any]
    if isinstance(parties, dict):
        party_items = [parties]
    elif isinstance(parties, list):
        party_items = parties
    else:
        party_items = []
    for index, party in enumerate(party_items):
        if isinstance(party, str):
            foreign, reason = _address_status(party)
            if foreign:
                collector.add(
                    "foreign_party_address",
                    reason,
                    document_id=f"party-{index + 1}",
                    locator=f"party:{index + 1}:address",
                    quote=party[:500],
                    matched=party[:200],
                )
            continue
        if not isinstance(party, dict):
            continue
        party_id = str(party.get("id") or party.get("name") or f"party-{index + 1}")
        country = party.get("country") if isinstance(party.get("country"), str) else None
        address_fields = (
            "address", "registered_office", "principal_place_of_business", "notice_address", "business_address",
        )
        for field in address_fields:
            value = party.get(field)
            if isinstance(value, str) and value.strip():
                foreign, reason = _address_status(value, country)
                if foreign:
                    collector.add(
                        "foreign_party_address",
                        reason,
                        document_id=f"party:{party_id}",
                        locator=f"party:{party_id}:{field}",
                        quote=value.strip()[:500],
                        matched=value.strip()[:200],
                    )
                country = None  # report a party country flag at most once
        if country and isinstance(country, str) and country.strip():
            foreign, reason = _address_status("", country)
            if foreign:
                collector.add(
                    "foreign_party_address",
                    reason,
                    document_id=f"party:{party_id}",
                    locator=f"party:{party_id}:country",
                    quote=country.strip()[:500],
                    matched=country.strip(),
                )

    by_category = {category: 0 for category in CATEGORIES}
    for flag in collector.flags:
        by_category[flag["category"]] = by_category.get(flag["category"], 0) + 1
    status = "specialist_review_required" if collector.flags else "no_cross_border_flag"
    return {
        "status": status,
        "has_foreign_flag": bool(collector.flags),
        "flags": collector.flags,
        "counts": {
            "total_flags": len(collector.flags),
            "by_category": by_category,
            "documents_reviewed": len({doc_id for doc_id, _, _ in units}),
            "text_units_reviewed": len(units),
            "parties_reviewed": len(party_items),
        },
        "draft_only": True,
        "human_approval_required": True,
        "human_review_required": True,
        "external_action_authorised": False,
        "note": "Cross-border routing aid only. Flags require specialist review. This is not legal advice or a conflict-of-laws decision.",
    }
