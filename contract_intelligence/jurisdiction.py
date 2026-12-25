"""Offline issue triage. No module is authorised to issue a current-law conclusion."""
from datetime import date
from hashlib import sha256
from typing import Any

# ID, scope, question, pinpoint, source, research note, drafting consequence, source kind.
_ROWS = [
    ("england-wales", "MSA / negligence", "Does the term restrict business liability for negligence?",
     "UCTA 1977 s 2(1)–(2)", "https://www.legislation.gov.uk/ukpga/1977/50/section/2",
     "The text distinguishes death or personal injury from other loss, for which it sets a reasonableness test.",
     "Separate the personal injury carve-out from the economic loss cap. Check scope, exclusions and s 11.", "legislation"),
    ("singapore", "MSA / negligence", "Does the cap restrict negligence liability in a transaction within the Act?",
     "Unfair Contract Terms Act 1977 s 2", "https://sso.agc.gov.sg/Act/UCTA1977?WholeDoc=1",
     "Section 2 separately addresses death or personal injury and other negligence losses.",
     "Check local scope and exemptions before adapting a cap. Treat the arbitration seat separately.", "legislation"),
    ("india", "SOW / damages", "Is compensation being sought for breach of contract?",
     "Indian Contract Act 1872 s 73", "https://www.indiacode.nic.in/bitstream/123456789/2187/2/A187209.pdf#page=29",
     "The text addresses loss arising in the usual course or within the parties’ contemplation and excludes remote, indirect loss.",
     "Document dependencies and anticipated loss at signing. Check mitigation, agreed sums separately under s 74 and state stamping.", "legislation"),
    ("uae-mainland", "Dubai mainland / transition", "Is there evidence of a UAE mainland civil transaction?",
     "Federal Decree by Law 25 of 2025 arts 1–3", "https://uaelegislation.gov.ae/en/legislations/4011/download",
     "Article 3 specifies 1 June 2026 for entry into force. This does not resolve the treatment of existing obligations.",
     "Record formation, amendment and performance dates separately. Verify Arabic text and transition before updating references.", "legislation"),
    ("difc", "Dubai DIFC / formation", "Is there a documented basis to consider DIFC contract law?",
     "Contract Law 6 of 2004 art 9, historical", "https://www.difc.com/business/laws-and-regulations/legal-database/difc-laws/contract-law-difc-law-no-6-2004",
     "The historical provision addresses evidence without writing. The register marks this entry inactive.",
     "Retain signed evidence and check the replacement instrument, transaction formalities and authority.", "inactive"),
    ("european-union", "DPA / processing instructions", "Is there a controller–processor relationship within EU GDPR scope?",
     "Regulation 2016/679 art 28(3)(a)", "https://eur-lex.europa.eu/eli/reg/2016/679",
     "The text addresses documented instructions including transfers, subject to a legal compulsion exception and notice conditions.",
     "Specify instruction channels and transfer controls. Review the exception, other Article 28 requirements and national law.", "legislation"),
    ("us-federal", "Arbitration clause", "Is there a written arbitration provision involving commerce or a maritime transaction?",
     "9 USC § 2", "https://uscode.house.gov/us/usc/t9/chapter1.html",
     "The section addresses enforceability of specified agreements with saving language and a chapter 4 qualification.",
     "Check § 1 exclusions, chapter 4, applicable state defences, seat, rules and covered disputes.", "legislation"),
    ("us-new-york", "Goods / exclusive remedies", "Is the transaction within Article 2 with a limited remedy?",
     "NY UCC § 2-719(2)", "https://www.nysenate.gov/legislation/laws/UCC/2-719",
     "Failure of essential purpose can open access to remedies under the Act.",
     "Provide a fallback if repair repeatedly fails. Review consequential loss language separately.", "legislation"),
    ("us-delaware", "Corporate approvals", "Is a party a Delaware corporation subject to Title 8 chapter 1?",
     "DGCL § 141(a)", "https://delcode.delaware.gov/title8/c001/sc004/index.html",
     "The section assigns management to or under the board subject to statutory and certificate exceptions.",
     "Collect the certificate, resolutions and delegations. Do not infer signatory authority or choice of law.", "legislation"),
    ("us-california", "Employment / restraints", "Is a worker restraint connected to California?",
     "Attorney General submission discussing BPC § 16600", "https://oag.ca.gov/system/files/attachments/press-docs/California%20Attorney%20General%20Public%20Comment%20ISO%20Proposed%20Formal%20Opinion%20Interim%20No.%2019-0003.pdf#page=2",
     "Public commentary raises enforceability concerns about employee non-competes. Verify the statutory text separately.",
     "Isolate genuine confidentiality obligations. Withhold non-compete wording for local review.", "commentary"),
    ("germany", "Standard terms", "Are pre-formulated terms being used?",
     "BGB § 307(1)", "https://www.gesetze-im-internet.de/bgb/__307.html",
     "The provision addresses unreasonable disadvantage contrary to good faith.",
     "Review transparency, allocation of core risks and applicable business exceptions.", "legislation"),
    ("france", "MSA / core duties", "Could a limit deprive an essential obligation of substance?",
     "Code civil art 1170", "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000032041115",
     "Article 1170 treats such a clause as unwritten.",
     "Match the service promise to a meaningful remedy and review exclusions together.", "legislation"),
    ("australia", "Standard forms", "Is a small business or consumer offered standard terms?",
     "ACCC Contracts, unfair terms", "https://www.accc.gov.au/business/selling-products-and-services/contracts",
     "The regulator highlights unfair terms in standard forms.",
     "Review unilateral changes, renewal and exit rights against statutory thresholds and dates.", "guidance"),
    ("canada", "Ontario / electronic records", "Is the Ontario electronic commerce regime relevant?",
     "Ontario Electronic Commerce Act 2000 s 3", "https://www.ontario.ca/laws/statute/00e17",
     "The Act addresses consent to electronic form including possible inference from conduct.",
     "Record consent, document exclusions and delivery method. Other provinces require separate review.", "legislation"),
    ("adgm", "Governing law", "Is an ADGM legal connection established?",
     "ADGM guidance, introduction", "https://assets.adgm.com/download/assets/adgm-guidance-application-of-english-laws.pdf/58871c7eb0a711ef916e5ef481f270ea",
     "ADGM guidance discusses application of English law.",
     "Check local modifications and specific enactments before adapting English precedent.", "guidance"),
    ("hong-kong", "Electronic signature", "Is an electronic signature proposed for a Hong Kong transaction?",
     "Digital Policy Office, Cap 553", "https://www.digitalpolicy.gov.hk/en/our_work/digital_infrastructure/legal_framework/regulation/eto/",
     "The government identifies a separate electronic transactions regime.",
     "Check whether a government entity is involved, permitted method, consent and exclusions.", "guidance"),
    ("saudi-arabia", "Electronic execution", "Will parties transact electronically in Saudi Arabia?",
     "Electronic Transactions Law, arts 4–5", "https://laws.boe.gov.sa/Files/Download/?attId=758143f9-52ec-4a6f-92c8-adbb011cf516#page=5",
     "The English text addresses consent and electronic form with qualifications.",
     "Confirm the Arabic version, exceptions and government consent requirements.", "legislation"),
    ("netherlands", "Standard terms", "Are standard terms at issue in a Dutch transaction?",
     "ECLI:NL:RBOVE:2025:6964 on BW 6:233(a)", "https://uitspraken.rechtspraak.nl/details?id=ECLI%3ANL%3ARBOVE%3A2025%3A6964",
     "This district court considers a challenge based on unreasonably onerous terms.",
     "Record how terms were supplied, relative bargaining power and business status. Check statutory exceptions and appeals.", "judgment"),
    ("switzerland", "Liability", "Could the cap extend to gross negligence under Swiss law?",
     "BGE 102 II 256 discussing CO art 100(1)", "https://www.bger.ch/ext/eurospider/live/de/php/clir/http/index.php?highlight_docid=BGE-102-II-256",
     "The Swiss court addressed a monetary limitation in a gross negligence dispute involving carriage.",
     "Review carve-outs, responsibility for auxiliaries and special carriage rules before reusing a cap.", "judgment"),
]

MODULES = {r[0]: dict(zip(("id", "scope", "question", "pinpoint", "url", "note", "instruction", "kind"), r, strict=False)) for r in _ROWS}
MODULES["difc"]["historical_text"] = "https://assets.difc.com/v1/media/edge/images/dubaiintern0078-difcexperie96c5-production-3253/media/project/difcexperiences/difc/difcwebsite/documents/laws--regulations/contract_law_difc_law_no_6_of_2004_updated_2024.pdf#page=7"
FLAGS = {"current_law_verified": False, "human_approval_required": True, "external_action_authorised": False,
         "draft_only": True, "research_date": "2026-12-23", "review_status": "independent_review_pending"}


def _classify(before: str, after: str) -> dict[str, str]:
    if not all(isinstance(x, str) and len(x) <= 200000 for x in (before, after)) or not before.strip():
        raise ValueError("Expected a baseline and a bounded replacement text")
    def digest(value: str) -> str:
        return sha256(value.encode()).hexdigest()
    event = ("unavailable" if not after.strip() else "unchanged" if before == after else
             "whitespace_only" if before.split() == after.split() else "substantive_candidate")
    return {"event": event, "before": digest(before), "after": digest(after),
            "normalised_before": digest(" ".join(before.split())), "normalised_after": digest(" ".join(after.split()))}


# Review links only. The clause catalogue never selects law or rewrites a draft.
_LINKS = {
    "england-wales": "LIAB-CAP", "singapore": "LIAB-CAP", "india": "CURE CREDIT",
    "uae-mainland": "CHANGE-CONTROL NOTICES", "difc": "CHANGE-CONTROL",
    "european-union": "DATA-PROCESSING SUBCONTRACT", "us-federal": "DISPUTE-RESOLUTION",
    "us-new-york": "CURE WARRANTY", "us-delaware": "ASSIGNMENT CHANGE-CONTROL",
    "us-california": "", "germany": "INDEX SUSPEND", "france": "CREDIT LIAB-CAP",
    "australia": "INDEX TERMINATION-CONVENIENCE", "canada": "NOTICES", "adgm": "DISPUTE-RESOLUTION",
    "hong-kong": "CHANGE-CONTROL", "saudi-arabia": "CHANGE-CONTROL",
    "netherlands": "TERMINATION-CONVENIENCE", "switzerland": "LIAB-CAP",
}


def _impact(key: str) -> dict[str, Any]:
    from .studio_forms import FORMS
    codes = _LINKS[key].split()
    return {"candidate_clauses": ["PB-" + code for code in codes],
            "candidate_forms": sorted(k for k, form in FORMS.items() if set(codes).intersection(form.optional.split())),
            "review_only": True, "automatic_updates": False}


def assess(payload: dict[str, Any]) -> dict[str, Any]:
    """A negative answer excludes only this narrow research topic on supplied facts."""
    if payload == {"action": "catalogue"}:
        return {**FLAGS, "modules": [dict(m) for m in MODULES.values()]}
    if (not isinstance(payload, dict) or not {"id", "answer"} <= payload.keys()
            or set(payload) - {"id", "answer", "date", "evidence", "before", "after", "transaction"}
            or not isinstance(payload["id"], str) or payload["id"] not in MODULES
            or payload["answer"] not in ("yes", "no", "unknown", "contested")):
        raise ValueError("Invalid jurisdiction request")
    module = MODULES[payload["id"]]
    evidence = payload.get("evidence", "")
    when = payload.get("date", "")
    transaction = payload.get("transaction", "unknown")
    if (not isinstance(evidence, str) or len(evidence) > 500 or not isinstance(when, str)
            or transaction not in ("new", "existing", "amendment", "unknown")):
        raise ValueError("Invalid date, transaction or evidence")
    if when and date.fromisoformat(when).isoformat() != when:
        raise ValueError("Use YYYY-MM-DD")
    reasons = ["Independent legal review and point-of-use authority checks required"]
    outcome = "research_required"
    if not evidence.strip() or payload["answer"] in ("unknown", "contested"):
        outcome = "facts_unresolved"
        reasons.append("Document the applicability facts and resolve disagreements")
    elif payload["answer"] == "no":
        outcome = "outside_topic_on_supplied_facts"
    if module["kind"] != "legislation":
        reasons.append("Obtain operative primary text and verify status")
    transition = "no_boundary_modelled"
    if not when:
        reasons.append("Supply the relevant event date")
    if module["id"] == "uae-mainland":
        transition = "unknown" if not when else "before" if when < "2026-06-01" else "on_or_after"
        if transaction != "new":
            reasons.append("Check continuing obligations and transitional treatment")
    change = None
    if "before" in payload or "after" in payload:
        if not {"before", "after"} <= payload.keys():
            raise ValueError("Supply both source snapshots")
        change = _classify(payload["before"], payload["after"])
        if change["event"] != "unchanged":
            reasons.append("Recheck the source, version and affected drafting before reuse")
    return {**FLAGS, "module": dict(module), "impact": _impact(module["id"]), "decision": outcome, "date": when, "transaction": transaction,
            "answer": payload["answer"], "evidence": evidence, "transition": transition, "source_change": change,
            "blockers": reasons, "source_id": "src-ucta-s2" if module["id"] == "england-wales" else "research-" + module["id"]}
