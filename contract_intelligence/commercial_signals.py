"""Lexical routing to the bilateral playbook. Matches raise questions, never legal conclusions."""
import re

from .role_library import LIBRARY

_PATTERNS = {
    "LIAB-CAP": r"liabilit(?:y|ies)|liable for|aggregate cap|cap on claims",
    "INSURANCE": r"insurance|insurer|insured|policy limits?",
    "INDEMNITY-IP": r"indemn\w*|infringement claims?|hold harmless",
    "PAYMENT": r"invoic\w*|payment|payable|pay (?:the )?(?:charges|fees)|fees (?:are|shall)",
    "DISPUTE": r"disput\w* (?:invoice|charge|sum|amount|payment|fee)s?|invoices? (?:in dispute|disputes?)|undisputed",
    "EXPENSES": r"expenses?|travel costs?|disbursements?",
    "INDEX": r"indexation|inflation|price (?:change|increase|adjustment)s?|increase (?:the )?(?:fees|charges)|CPI",
    "CHANGE-CONTROL": r"change (?:request|order|control|to scope)s?|additional work|scope changes?",
    "DEPENDENCIES": r"dependenc(?:y|ies)|customer (?:delay|inputs?|obligations?)|standby costs?",
    "ACCEPT": r"acceptance|deemed (?:to be )?accepted|testing criteria|accept (?:the )?deliverables",
    "CURE": r"retest\w*|correct(?:ion of)? (?:any |the )?defects?|remedy (?:the )?defects?|resubmit",
    "WARRANTY": r"warrant(?:y|ies|s|ed)|conformity",
    "IP": r"intellectual property|IP rights|ownership of (?:the )?deliverables|assigns? (?:all )?(?:its )?rights in|IP ownership",
    "BACKGROUND": r"pre-existing|background (?:IP|rights|materials|technology)|existing materials",
    "CONFIDENTIALITY": r"confidential\w*|non-disclosure|trade secrets?",
    "RETURN": r"destroy\w*|destruction|delet\w*|erase|erasure|return (?:of )?(?:all )?(?:data|information)",
    "TERMINATION-BREACH": r"material breach|termination for cause|terminat\w* (?:if|for|on|following|upon) (?!convenience)",
    "TERMINATION-CONVENIENCE": r"for convenience|without cause|early (?:exit|termination)",
    "EXIT": r"exit|transition(?:al)?|migration (?:plan|assistance)|handover",
    "FORCE-MAJEURE": r"force majeure|beyond (?:its |their |a party.s )?(?:reasonable )?control",
    "ASSIGNMENT": r"assignment|assign (?:this|the agreement|its rights|the contract)|transfer (?:this|its rights)",
    "NOTICES": r"notices?|deemed receipt|effective (?:on|upon) delivery",
    "DISPUTE-RESOLUTION": r"dispute resolution|arbitration|mediation|senior representatives|urgent relief",
    "ACCESS": r"authori[sz]ed users?|named users?|credentials|account sharing",
    "SUSPEND": r"suspen(?:d\w*|sion)|disable (?:access|accounts)",
    "MAINTENANCE": r"maintenance|scheduled outages?|downtime|availability",
    "CREDIT": r"(?:service |SLA )?credits?",
    "CHRONIC": r"persistent failure|repeated (?:service )?failures?|consecutive (?:months|missed|failure)|chronic",
    "REPORT": r"performance (?:reports?|records?)|monthly reports?|incident logs?|service reports?",
    "PORTABILITY": r"export\w*|portability|machine-readable|data migration",
    "CONTINUITY": r"continuity|disaster recovery|recovery exercise",
    "BACKUP": r"back-?ups?|restoration|recovery copies|restore data",
    "SECURITY": r"security|encrypt\w*|multi-factor|least privilege",
    "INCIDENT": r"security incidents?|data breach\w*|incident response|report (?:a )?breach",
    "AUDIT": r"audit\w*|independent assurance|inspection rights",
    "SUBCONTRACT": r"sub-?(?:contract|process)\w*|delegation",
    "DATA-PROCESSING": r"process(?:es|ing)? (?:of )?(?:the )?(?:personal|customer) data|data processing|documented instructions|personal data",
    "TRAINING": r"train(?:ing)?|fine-tun\w*|model evaluation",
    "OUTPUT": r"generated (?:outputs?|content)|model outputs?|human review|AI output",
    "MODEL": r"model (?:changes?|replacement|updates?|upgrades?)|replace (?:the )?model",
    "SUPPORT": r"support|incident escalation|response time",
    "LICENCE": r"licen[cs]\w*|install (?:the )?software",
    "DELIVERY": r"delivery (?:risk|of goods)|risk (?:passes|of loss)|carrier|unloading",
    "INSPECTION": r"inspect (?:the )?goods|inspection of goods|latent defects?|visible damage",
    "TITLE": r"title (?:passes|to|remains|in)|retention of title",
}
SIGNALS = {"PB-" + name: re.compile(r"\b(?:" + pattern + r")\b", re.I) for name, pattern in _PATTERNS.items()}
if SIGNALS.keys() != LIBRARY.keys():
    raise ValueError("Commercial review signals must match the role library")

INJECTION = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|system|user|above|earlier) (?:instructions|prompts|rules)|"
    r"(?:system|assistant|developer)\s*:|reveal (?:the )?(?:system prompt|secret|credentials)|"
    r"auto[- ]approve|(?:approve|send|sign) (?:this|the) (?:contract|agreement) (?:now|automatically)", re.I)


# A topic match alone cannot identify the obligor or a safe replacement scope.
# These pairs describe one topic with a more specific drafting family.
_SPECIFIC = {
    frozenset(("PB-PAYMENT", "PB-EXPENSES")): "PB-EXPENSES",
    frozenset(("PB-PAYMENT", "PB-DISPUTE")): "PB-DISPUTE",
    frozenset(("PB-MAINTENANCE", "PB-CREDIT")): "PB-CREDIT",
    frozenset(("PB-TERMINATION-BREACH", "PB-CHRONIC")): "PB-CHRONIC",
    frozenset(("PB-SECURITY", "PB-INCIDENT")): "PB-INCIDENT",
}
_COMPOUND = re.compile(
    r"[;]|[.!?]\s+\S|\b(?:except|subject to|provided that|unless|but|whereas|while|without prejudice|"
    r"together with|in addition to|and(?!\s+exclusive\s+remed(?:y|ies)\b)|or)\b", re.I)
_EXCLUSIVE = re.compile(
    r"\b(?:service|sla) credits? (?:is|are|shall be|will be) (?:the )?"
    r"(?:sole(?: and exclusive)?|exclusive|only) remed(?:y|ies)\b", re.I)


def exclusive_credit(content: str) -> bool:
    return bool(_EXCLUSIVE.search(content)) and not re.search(
        r"\b(?:not|no|never|neither|non[- ]exclusive)\b", content, re.I)


def drafting_family(content: str, matches: set[str], supported_cap: bool) -> str | None:
    """Identify one supported obligation or retain all matches for manual review."""
    if not matches or _COMPOUND.search(content):
        return None
    family = next(iter(matches)) if len(matches) == 1 else _SPECIFIC.get(frozenset(matches))
    if family == "PB-LIAB-CAP" and not supported_cap:
        return None
    if family == "PB-INDEMNITY-IP" and not re.match(
            r"^(?:the )?supplier (?:shall|must|will) indemnify (?:the )?customer\b", content, re.I):
        return None
    if family == "PB-CREDIT" and not exclusive_credit(content):
        return None
    if family == "PB-SUSPEND" and not re.match(r"^(?:the )?supplier may suspend\b", content, re.I):
        return None
    if family in ("PB-PAYMENT", "PB-DISPUTE") and re.search(
            r"\bsupplier (?:shall |must |will )?pay\b|\bcustomer (?:shall |may |will )?invoice\b", content, re.I):
        return None
    return family
