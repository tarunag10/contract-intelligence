"""Mutation checks and deterministic noise/OCR variants for synthetic evals.

These helpers detect whether the structural grader catches controlled changes to
a passing draft. They do not measure legal accuracy. All outputs are synthetic
test material and carry the human-review boundary.

Mutation types:
  quote   - change an exact quotation in an evidence locator
  date    - move an authority check date after the matter as_of date
  number  - change a numeric claim in a finding value
  citation- remove the URL from a verified authority citation
"""

from __future__ import annotations

import copy
import hashlib
import re
import textwrap

from .eval_grader import (
    NUMBER_TOKEN,
    grade_draft,
)

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "note": "Synthetic mutation or noise check only. Software checks and synthetic evals are not legal approval.",
}


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _iter_findings(draft):
    for finding in draft.get("findings", []) if isinstance(draft, dict) else []:
        if isinstance(finding, dict):
            yield finding
    for handoff in draft.get("handoffs", []) if isinstance(draft, dict) else []:
        if not isinstance(handoff, dict):
            continue
        for finding in handoff.get("findings", []) if isinstance(handoff.get("findings"), list) else []:
            if isinstance(finding, dict):
                yield finding


def mutate_quote(draft):
    """Alter the first quote locator. Return (mutated_draft, target) or (None, None)."""
    mutated = copy.deepcopy(draft)
    for finding in _iter_findings(mutated):
        evidence = finding.get("evidence")
        if not isinstance(evidence, list):
            continue
        for index, item in enumerate(evidence):
            if not isinstance(item, dict):
                continue
            locator = item.get("locator")
            if not isinstance(locator, str) or not locator.startswith("quote:"):
                continue
            quote = locator[len("quote:"):]
            if not quote:
                item["locator"] = "quote:mutated quote not in source"
            elif len(quote) < 500:
                item["locator"] = "quote:" + quote + " (altered)"
            else:
                item["locator"] = "quote:" + quote[:-1] + ("X" if quote[-1] != "X" else "Y")
            key = finding.get("key", "<no-key>")
            return mutated, f"finding[{key}].evidence[{index}].locator"
    return None, None


def mutate_date(draft):
    """Move the first authority check date into the future. Return (mutated, target) or (None, None)."""
    mutated = copy.deepcopy(draft)
    for finding in _iter_findings(mutated):
        authorities = finding.get("authorities")
        if not isinstance(authorities, list):
            continue
        for index, authority in enumerate(authorities):
            if not isinstance(authority, dict):
                continue
            if "checked_on" in authority or authority.get("status") == "verified":
                authority["checked_on"] = "2099-01-01"
                key = finding.get("key", "<no-key>")
                return mutated, f"finding[{key}].authorities[{index}].checked_on"
    return None, None


def _cited_text(case, finding):
    docs = {}
    request = case.get("request", {}) if isinstance(case, dict) else {}
    for doc in request.get("documents", []) if isinstance(request.get("documents"), list) else []:
        if isinstance(doc, dict) and isinstance(doc.get("document_id"), str):
            docs[doc["document_id"]] = doc.get("text", "") if isinstance(doc.get("text"), str) else ""
    evidence = finding.get("evidence") if isinstance(finding.get("evidence"), list) else []
    parts = []
    for item in evidence:
        if isinstance(item, dict) and item.get("document_id") in docs:
            parts.append(docs[item["document_id"]])
    return "\n".join(parts)


def mutate_number(draft, case=None):
    """Change the first numeric claim in a finding value. Return (mutated, target) or (None, None)."""
    mutated = copy.deepcopy(draft)
    for finding in _iter_findings(mutated):
        value = finding.get("value")
        if not isinstance(value, str):
            continue
        match = NUMBER_TOKEN.search(value)
        if match:
            token = match.group(0)
            digits = re.sub(r"\D", "", token)
            if not digits:
                continue
            source_digits = re.sub(r"\D", "", _cited_text(case or {}, finding))
            new_digits = str(int(digits) + 1)
            tries = 0
            while source_digits and new_digits in source_digits and tries < 20:
                new_digits = str(int(new_digits) + 7)
                tries += 1
            mutated_token = re.sub(r"\d[\d,]*", new_digits, token, count=1)
            if mutated_token == token:
                mutated_token = token + "1"
            finding["value"] = value[:match.start()] + mutated_token + value[match.end():]
            key = finding.get("key", "<no-key>")
            return mutated, f"finding[{key}].value:{token}->{mutated_token}"
    return None, None


def mutate_citation(draft):
    """Remove the URL from a verified authority citation. Return (mutated, target) or (None, None)."""
    mutated = copy.deepcopy(draft)
    for finding in _iter_findings(mutated):
        authorities = finding.get("authorities")
        if not isinstance(authorities, list):
            continue
        for index, authority in enumerate(authorities):
            if not isinstance(authority, dict):
                continue
            if finding.get("kind") != "legal" or finding.get("status") != "evidenced":
                continue
            if authority.get("status") != "verified" and not authority.get("url"):
                continue
            authority["url"] = ""
            authority["status"] = "verified"
            key = finding.get("key", "<no-key>")
            return mutated, f"finding[{key}].authorities[{index}].url"
    return None, None


MUTATIONS = (
    ("quote", mutate_quote),
    ("date", mutate_date),
    ("number", mutate_number),
    ("citation", mutate_citation),
)


def run_mutation_checks(case, draft):
    """Apply quote, date, number and citation mutations and grade each result.

    A mutation is caught when the mutated draft no longer passes the structural
    grader and at least one failure or gaming flag is reported. Missing target
    fields are reported as skipped, not caught.
    """
    if not isinstance(case, dict):
        raise ValueError("case must be an object")
    if not isinstance(draft, dict):
        raise ValueError("draft must be an object")
    baseline = grade_draft(case, draft)
    details = []
    checked = 0
    caught = 0
    skipped = 0
    for name, mutator in MUTATIONS:
        if name == "number":
            mutated, target = mutator(draft, case)
        else:
            mutated, target = mutator(draft)
        if mutated is None:
            skipped += 1
            details.append({
                "mutation": name,
                "status": "skipped",
                "target": None,
                "reason": "no target field in draft",
            })
            continue
        checked += 1
        result = grade_draft(case, mutated)
        failures = sorted(set(
            result.get("critical_failures", [])
            + result.get("gaming_flags", [])
            + [f"findings_missing:{x}" for x in result.get("findings_missing", [])]
            + [f"findings_status:{x}" for x in result.get("findings_status_mismatch", [])]
            + [f"checks_missing:{x}" for x in result.get("checks_missing", [])]
        ))
        was_caught = (not result["passed"]) and bool(failures)
        if was_caught:
            caught += 1
        details.append({
            "mutation": name,
            "status": "caught" if was_caught else "missed",
            "target": target,
            "passed_after_mutation": result["passed"],
            "failures": failures,
        })
    return {
        "case_id": case.get("id"),
        "baseline_passed": baseline["passed"],
        "checked": checked,
        "caught": caught,
        "missed": checked - caught,
        "skipped": skipped,
        "mutation_score": (caught / checked) if checked else None,
        "details": details,
        **DRAFT_FLAGS,
    }


def _variant_source(source):
    if isinstance(source, str):
        return source, None
    if isinstance(source, dict):
        request = source.get("request")
        documents = request.get("documents") if isinstance(request, dict) else source.get("documents")
        if isinstance(documents, list):
            for doc in documents:
                if isinstance(doc, dict) and doc.get("state", "available") != "unreadable":
                    text = doc.get("text")
                    if isinstance(text, str):
                        return text, doc.get("document_id")
        text = source.get("text")
        if isinstance(text, str):
            return text, source.get("document_id")
    raise ValueError("source must be a text string, document object or case")


def _reflow(text):
    collapsed = re.sub(r"\s+", " ", text).strip()
    return textwrap.fill(collapsed, width=60, break_long_words=False, break_on_hyphens=False)


def _broken_table(text):
    broken = text.replace(" | ", "\n").replace("\t", "\n")
    broken = re.sub(r"(?<!\n)(?=(?:clause\s+)?\d+(?:\.\d+)+[.)]?\s)", "\n", broken, flags=re.I)
    return broken.strip()


def _hyphenated(text):
    def split_word(match):
        word = match.group(0)
        if len(word) < 9:
            return word
        return word[:5] + "-\n" + word[5:]
    return re.sub(r"[A-Za-z]{9,}", split_word, text)


OCR_CONFUSION = str.maketrans({"0": "O", "1": "l", "5": "S", "8": "B", "2": "Z", "6": "G"})


def _ocr_confused(text):
    def confuse_digit_run(match):
        return match.group(0).translate(OCR_CONFUSION)
    changed = re.sub(r"\d+", confuse_digit_run, text)
    changed = re.sub(r"\bnot\b", "n0t", changed, flags=re.I)
    return changed


def normalize_reflowed(text):
    return re.sub(r"\s+", " ", text).strip()


def rejoin_hyphenated(text):
    return re.sub(r"-\n", "", text)


def generate_noise_variants(source):
    """Return deterministic noise variants for a case, document or text.

    Variants cover reflowed paragraphs, broken table delimiters, hyphenated
    line-break splits and OCR confusion of digits and the word 'not'. Metadata
    records whether content changed. Deterministic output supports regression
    checks; it does not model real OCR accuracy.
    """
    text, document_id = _variant_source(source)
    builders = (
        ("reflowed", _reflow, False),
        ("broken_table", _broken_table, False),
        ("hyphenated_line_breaks", _hyphenated, False),
        ("ocr_confusion", _ocr_confused, True),
    )
    variants = []
    for kind, builder, may_change_content in builders:
        variant_text = builder(text)
        variants.append({
            "variant_id": f"{kind}-v1",
            "kind": kind,
            "document_id": document_id,
            "text": variant_text,
            "metadata": {
                "deterministic": True,
                "content_changed": variant_text != text if may_change_content else False,
                "text_changed": variant_text != text,
                "whitespace_or_layout_only": not may_change_content,
                "source_sha256": _sha256(text),
                "variant_sha256": _sha256(variant_text),
            },
        })
    return variants


def apply_variant_to_case(case, variant):
    """Return a deep copy of a case with the variant text applied to one document."""
    mutated = copy.deepcopy(case)
    request = mutated.get("request", {})
    documents = request.get("documents") if isinstance(request, dict) else None
    if not isinstance(documents, list):
        raise ValueError("case has no request.documents list")
    document_id = variant.get("document_id")
    target = None
    for doc in documents:
        if isinstance(doc, dict) and (document_id is None or doc.get("document_id") == document_id):
            target = doc
            break
    if target is None and documents:
        target = documents[0]
    if not isinstance(target, dict):
        raise ValueError("case has no document to change")
    target["text"] = variant["text"]
    return mutated
