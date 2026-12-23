"""Five original, short-form transaction exercises for supervised drafting."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any

from .readiness import BLOCKED, DRAFT
from .services_workflow import FLAGS

# Field labels and examples. Names have no default in a drafting request.
_COMMON = {
    "start": ("Effective date", "2027-01-01"),
    "end": ("Final date", "2027-12-31"),
    "law": ("Governing law", "England and Wales"),
    "forum": ("Exclusive court forum", "the courts of England and Wales"),
}
_FORMS: dict[str, tuple[Any, ...]] = {
    "COR-01": ("Share purchase", ("buyer", "seller"), {
        "company": ("Target company", "Synthetic Orchard Ltd"),
        "shares": ("Shares and class", "500 ordinary shares numbered 1 to 500"),
        "price": ("Total price in whole GBP", 300000),
        "consent": ("Required completion consent", "board consent to register the transfer"),
        "cap": ("General warranty cap in whole GBP", 50000),
    }, {"payment": ("Payment structure", ("cash", "retention")), "title": ("Title claim exposure", ("price", "general"))},
        ["Verify the register, class rights, transfer restrictions and third-party approvals.",
         "Obtain negotiated business warranties, disclosure material, tax allocation and claim procedure.",
         "Confirm transfer documentation, stamp requirements and completion deliverables."]),
    "COR-03": ("Shareholders agreement", ("majority", "minority"), {
        "company": ("Company", "Synthetic Orchard Ltd"),
        "majority_pct": ("Majority voting percentage", 70),
        "debt_limit": ("Borrowing threshold in whole GBP", 75000),
        "period": ("Transfer response period in days", 20),
    }, {"control": ("Borrowing approval", ("joint", "majority")), "sale": ("Sale protection", ("tag", "first_offer"))},
        ["Reconcile capitalisation and voting rights with the constitution.",
         "Check company accession, duties, permitted transfers and enforceability of reserved matters.",
         "Agree any valuation process, funding priority and exit mechanics after deadlock."]),
    "FIN-01": ("Term loan", ("lender", "borrower"), {
        "principal": ("Principal in whole GBP", 150000),
        "rate_bps": ("Simple annual interest in basis points", 525),
        "purpose": ("Permitted use", "acquisition of sample testing equipment"),
        "cure_days": ("Payment cure period in days", 10),
    }, {"prepayment": ("Early repayment", ("free", "consent")), "default": ("Acceleration", ("notice", "automatic"))},
        ["Confirm regulatory perimeter, borrower capacity, security and funding conditions.",
         "Check tax deductions, default interest, priority and non-business-day treatment.",
         "Verify bank details independently. No money movement is authorised."]),
    "FIN-06": ("Limited payment guarantee", ("creditor", "guarantor"), {
        "debtor": ("Principal debtor", "Synthetic Orchard Ltd"),
        "facility": ("Facility and version", "Sample term facility dated 1 January 2027 version 1"),
        "cap": ("Lifetime maximum in whole GBP", 100000),
        "payment_days": ("Days after conforming demand", 14),
    }, {"demand": ("Demand evidence", ("default", "enforcement")), "release": ("Release trigger", ("repayment", "expiry"))},
        ["Confirm corporate benefit, capacity, approvals, independent advice and execution formalities.",
         "Reconcile the facility version, secured obligations, maximum exposure and expiry.",
         "Consider variations, insolvency recoveries, reinstatement and contribution rights separately."]),
    "JVT-02": ("Contractual joint venture", ("partner_a", "partner_b"), {
        "project": ("Joint project", "operation of the sample research pilot"),
        "work_a": ("Partner A contribution", "the laboratory and calibrated equipment"),
        "work_b": ("Partner B contribution", "the trained technical team"),
        "budget": ("Approved budget in whole GBP", 70000),
        "share_a": ("Partner A percentage of net receipts", 55),
    }, {"overrun": ("Over-budget commitments", ("joint", "initiator")), "rights": ("Project output", ("creator", "joint"))},
        ["Check tax, competition, partnership exposure and any sector requirements.",
         "Identify background materials and third-party consents. Agree treatment of jointly created work.",
         "Confirm customer contracting arrangements, audit rights and winding-up responsibilities."]),
}

_CONDITIONAL = {
    "retained": ("Amount retained in whole GBP", 30000),
    "release_date": ("Retention release date", "2028-03-01"),
}


def _role_name(key):
    return key.replace("_", " ").title()


def _fields(key):
    title, roles, specific, options, _ = _FORMS[key]
    fields = {r: (_role_name(r), "Sample " + _role_name(r) + " Ltd") for r in roles}
    fields.update(_COMMON)
    fields.update(specific)
    if key == "COR-01":
        fields.update(_CONDITIONAL)
    date_labels = {"COR-01": "Completion date", "FIN-01": "Maturity date", "FIN-06": "Last demand date"}
    fields["end"] = (date_labels.get(key, "Last day of term"), fields["end"][1])
    return fields


def _type(name, value):
    if isinstance(value, int):
        return "integer"
    return "date" if name in {"start", "end", "release_date"} else "text"


def _catalogue(key):
    title, roles, _, options, _ = _FORMS[key]
    fields = _fields(key)
    variants = {k: values[0] for k, (_, values) in options.items()}
    answers = {k: v for k, (_, v) in fields.items() if k not in _CONDITIONAL}
    return {"id": key, "title": title, "roles": list(roles),
            "example": {"action": "draft", "form_id": key, "role": roles[0], "answers": answers, "variants": variants},
            "fields": [{"id": name, "label": label, "type": _type(name, value),
                        "required_if": {"payment": "retention"} if name in _CONDITIONAL else {},
                        "sample": value} for name, (label, value) in fields.items()],
            "options": [{"id": name, "label": label, "choices": list(values)} for name, (label, values) in options.items()]}


def _validate(key, answers, variants):
    _, roles, _, options, _ = _FORMS[key]
    fields = _fields(key)
    errors = []
    if not isinstance(answers, dict) or not isinstance(variants, dict) or answers.keys() - fields.keys() or variants.keys() - options.keys():
        raise ValueError("Use the registered fields and options for this instrument")
    for name, (_, values) in options.items():
        if variants.get(name) not in values:
            errors.append(f"Select {name} from the available options")
    for name, (label, example) in fields.items():
        value = answers.get(name)
        if name in _CONDITIONAL and variants.get("payment") != "retention":
            if name in answers:
                errors.append(f"Remove {name} or select retention")
            continue
        kind = _type(name, example)
        if kind == "integer":
            lo, hi = {"majority_pct": (51, 99), "share_a": (1, 99), "rate_bps": (0, 10000),
                      "period": (1, 365), "cure_days": (1, 365), "payment_days": (1, 365)}.get(name, (1, 10**12))
            if type(value) is not int or not lo <= value <= hi:
                errors.append(f"{label} must be a whole number between {lo} and {hi}")
        elif kind == "date":
            try:
                if date.fromisoformat(value).isoformat() != value:
                    raise ValueError()
            except (ValueError, TypeError):
                errors.append(f"Supply {label} in YYYY-MM-DD format")
        elif (not isinstance(value, str) or not re.fullmatch(r"[\w][\w .,'’&()/-]{0,179}", value)
              or not any(c.isalpha() for c in value) or value != value.strip()):
            errors.append(f"Supply a short single-line value for {label}")
    if errors:
        return errors
    parties = [answers[r].casefold().split() for r in (*roles, "company", "debtor") if r in answers]
    if len(set(map(tuple, parties))) != len(parties):
        errors.append("Identify distinct parties and any target or debtor")
    if answers["start"] >= answers["end"]:
        errors.append("The final date must follow the effective date")
    if key == "COR-01":
        if answers["cap"] > answers["price"]:
            errors.append("General warranty cap exceeds the price. Review separately.")
        if variants.get("payment") == "retention":
            if answers["retained"] >= answers["price"] or answers["release_date"] <= answers["end"]:
                errors.append("Retain less than the price and release after completion")
    return errors


def _provisions(key, a, v):
    end = a["end"]
    if key == "COR-01":
        price, cap = a["price"], a["cap"]
        payment = f"The Buyer shall pay the Seller GBP {price:,} at completion."
        if v["payment"] == "retention":
            payment = (f"The Buyer shall pay GBP {price - a['retained']:,} at completion and retain GBP {a['retained']:,} "
                       f"until {a['release_date']}. On that date it shall release the balance to the Seller, withholding only "
                       "a reasonable estimate of claims already notified with particulars. Following resolution the Buyer shall "
                       "deduct amounts finally determined or agreed and release any surplus promptly.")
        title = (f"Title claims are outside that limit but together with other warranty claims may not exceed GBP {price:,}."
                 if v["title"] == "price" else "Title claims consume the same aggregate and have no separate limit.")
        return [
            ("Sale", f"The Seller shall sell and the Buyer shall acquire {a['shares']} in {a['company']} for GBP {price:,}."),
            ("Condition", f"Completion on {end} is conditional on delivery of evidence of {a['consent']}. "
             "If the condition is outstanding on that date, either party may end this agreement by written notice without affecting accrued rights."),
            ("Exchange", "At completion the Seller shall tender the executed transfer and share certificates against the completion payment. "
             "Neither party must release its side of the exchange until both are ready."),
            ("Consideration", payment),
            ("Warranties", "The Seller warrants at completion that it owns the shares free of third-party rights, can transfer them "
             "and has delivered a current and accurate copy of the company's register of members."),
            ("Claims", f"The Buyer shall notify any claim with reasonable particulars. Aggregate liability for warranty claims "
             f"is limited to GBP {cap:,}. {title} No loss may be recovered twice."),
        ]
    if key == "COR-03":
        return [
            ("Ownership", f"The parties shall exercise their respective voting rights in {a['company']} under this agreement "
             f"through {end}. Their initial voting percentages are Majority {a['majority_pct']}% and Minority {100-a['majority_pct']}%."),
            ("Reserved matters", "Neither shareholder shall support a change to share rights, a new issue or a sale of substantially all assets "
             "without both shareholders' prior written consent."),
            ("Debt", f"Before supporting borrowing that would take outstanding principal above GBP {a['debt_limit']:,}, the parties shall obtain "
             + ("both shareholders' written consent." if v["control"] == "joint" else "the Majority's written consent and inform the Minority of the terms.")),
            ("Transfer", f"The Majority shall give the Minority written particulars of any proposed sale and allow {a['period']} days "
             + ("for the Minority to require the buyer to acquire the same proportion of its holding on equivalent terms. "
                "The Majority shall not complete unless that purchase also completes." if v["sale"] == "tag" else
                "for the Minority to accept an offer to buy the proposed shares on those terms. A more favourable offer to a third party requires a fresh notice.")),
            ("Information and deadlock", "Each shareholder shall use its voting rights to procure quarterly management accounts for both. "
             "If consent is withheld the shareholders shall meet and record alternatives. The disputed action remains suspended until consent is obtained."),
        ]
    if key == "FIN-01":
        return [
            ("Advance", f"The Lender shall advance GBP {a['principal']:,} in one payment on {a['start']} against evidence of borrowing authority. "
             f"The Borrower shall use it only for {a['purpose']}."),
            ("Interest", f"Simple interest accrues at {a['rate_bps']/100:.2f}% per annum on outstanding principal from and including advance "
             "until but excluding repayment, using actual days divided by 365. Interest does not compound."),
            ("Repayment", f"The Borrower shall pay accrued interest on each repayment and repay all outstanding principal and interest on {end}."),
            ("Prepayment", "The Borrower may prepay all or part of the loan without premium on written notice."
             if v["prepayment"] == "free" else "Prepayment requires the Lender's prior written consent and cannot be redrawn."),
            ("Default", f"If a payment remains overdue {a['cure_days']} days after receipt of a written demand identifying the default, "
             + ("the Lender may by further notice declare all outstanding sums immediately due." if v["default"] == "notice" else
                "all outstanding sums become immediately due without a further demand.")),
        ]
    if key == "FIN-06":
        return [
            ("Guaranteed debt", f"The Guarantor guarantees payment of principal falling due from {a['debtor']} under {a['facility']} "
             "during the guarantee period. No increase or extension binds the Guarantor without its written agreement."),
            ("Demand", "The Creditor shall deliver a written demand specifying the due date, default and outstanding principal "
             + ("with evidence that the debtor has failed to pay after demand." if v["demand"] == "default" else
                "with evidence of an unsatisfied final judgment against the debtor for that principal.")),
            ("Payment and cap", f"The Guarantor shall pay the evidenced shortfall within {a['payment_days']} days after receipt of a conforming demand. "
             f"Aggregate payments under this guarantee shall never exceed GBP {a['cap']:,}. Payments permanently reduce available capacity."),
            ("Duration", f"The guarantee period runs from {a['start']} through {end}. A demand must be received within that period. "
             + ("Full and final repayment of the facility releases the Guarantor immediately." if v["release"] == "repayment" else
                "Liability ends at expiry except for conforming demands already received and still outstanding.")),
            ("Recoveries", "The Creditor shall credit every recovery against the same principal and promptly return any excess to the Guarantor. "
             "No additional right of indemnity is created."),
        ]
    return [
        ("Project", f"The parties shall collaborate on {a['project']} through {end}. Neither party may bind the other without written authority."),
        ("Contributions", f"Partner A shall provide {a['work_a']}. Partner B shall provide {a['work_b']}. Each bears its own contribution costs."),
        ("Budget", f"The parties shall approve commitments jointly within a project budget of GBP {a['budget']:,}. "
         + ("No excess commitment may be made until both parties sign a revised budget." if v["overrun"] == "joint" else
            "A party choosing to incur additional expenditure bears that excess alone and may not charge it to the project.")),
        ("Receipts", "Each party shall report project receipts and evidenced agreed project expenses monthly. "
         f"After deducting those expenses once, net receipts shall be shared {a['share_a']}% to Partner A and {100-a['share_a']}% to Partner B. "
         "A party holding more than its share shall transfer the difference promptly after reconciliation."),
        ("Output", "Each party retains its existing material. "
         + ("The creator owns new work and permits the other party to use it for the project." if v["rights"] == "creator" else
            "Each party shall transfer the rights necessary for equal joint ownership of project output. External licensing requires both parties' written consent.")),
        ("Exit", "At expiry both parties shall stop new commitments, complete a final reconciliation and return confidential material. "
         "Accrued payment rights and ownership provisions survive."),
    ]


# One contextual exchange per election. The first two positions track the declared role order.
_EXCHANGES = {
    "payment": ("Keep a fund for evidenced claims.", "Receive all cash against transfer.",
                "Retain only a defined amount until a fixed release date.", "Escalate indefinite withholding or unilateral valuation."),
    "title": ("Protect the full price against defective title.", "Seek one aggregate exposure.",
              "Separate title claims within an overall price ceiling.", "Escalate any possibility of stacking recoveries."),
    "control": ("Preserve operational borrowing flexibility.", "Prevent leverage without minority consent.",
                "Require joint approval only above the borrowing threshold.", "Escalate if related loans could evade aggregation."),
    "sale": ("Avoid conditions that frustrate a third-party sale.", "Obtain equivalent exit economics.",
             "Limit participation to the proportion actually sold.", "Escalate non-cash consideration and unequal side arrangements."),
    "prepayment": ("Protect funding commitments.", "Permit refinancing without premium.",
                   "Offer advance notice in exchange for free repayment.", "Escalate uncapped break costs or redraw rights."),
    "default": ("Require an effective acceleration route.", "Allow correction after clear notice.",
                "Use a defined cure period before a separate acceleration notice.", "Escalate technical defaults with immediate acceleration."),
    "demand": ("Require evidence of non-payment without litigation.", "Require prior recourse against the debtor.",
               "Offer a documented debtor demand and evidence of the shortfall.", "Escalate any independent first-demand obligation."),
    "release": ("Preserve timely claims through resolution.", "Obtain release when the facility is discharged.",
                "Preserve only unpaid demands validly made before expiry.", "Escalate automatic reinstatement or an open-ended term."),
    "overrun": ("Avoid funding Partner B's unilateral commitments.", "Retain flexibility for additional delivery costs.",
                "Allow separately funded excess costs without reimbursement.", "Escalate shared liabilities above budget."),
    "rights": ("Retain independently created work.", "Keep access to jointly developed results.",
               "Separate background rights from a documented project-use licence.", "Escalate external licensing without a consent process."),
}


def draft(payload: dict[str, Any]) -> dict[str, Any]:
    """Compile explicit inputs only. The role changes advice, never the selected operative terms."""
    if payload == {"action": "catalogue"}:
        return {"forms": [_catalogue(key) for key in _FORMS]}
    if payload == {"action": "example"}:
        return _catalogue("COR-01")["example"]
    if (not isinstance(payload, dict) or set(payload) != {"action", "form_id", "answers", "role", "variants"}
            or payload["action"] != "draft" or not isinstance(payload["form_id"], str) or payload["form_id"] not in _FORMS):
        raise ValueError("Supply a registered transaction, role, answers and variants")
    key, role, answers, choices = (payload[k] for k in ("form_id", "role", "answers", "variants"))
    title, roles, _, options, decisions = _FORMS[key]
    if role not in roles:
        raise ValueError("Select a role for this transaction")
    side = roles.index(role)
    blockers = _validate(key, answers, choices)
    negotiation = []
    for option, (issue, _) in options.items():
        terms = _EXCHANGES[option]
        negotiation.append({"issue": issue, "position": terms[side], "counterparty": terms[1-side],
                            "fallback": terms[2], "escalation": terms[3]})
    clauses = []
    text = ""
    if not blockers:
        introduction = f"This agreement takes effect on {answers['start']} between " + " and ".join(
            f"{answers[r]} (the {_role_name(r)})" for r in roles) + "."
        clauses_data = [("Parties", introduction), *_provisions(key, answers, choices),
                        ("Notices", "Notices must be in writing and take effect on evidenced receipt by the intended party."),
                        ("Governing law and forum", f"The law of {answers['law']} governs this agreement. "
                         f"The parties submit disputes to the exclusive jurisdiction of {answers['forum']}.")]
        clauses = [{"number": i, "title": label, "text": content} for i, (label, content) in enumerate(clauses_data, 1)]
        text = title + "\n\n" + "\n\n".join(f"{r['number']}. {r['title']}\n{r['text']}" for r in clauses)
    return {"status": "blocked" if blockers else "draft", "readiness": BLOCKED if blockers else DRAFT,
            "form_id": key, "role": role, "counterparty": roles[1-side], "title": title,
            "text": text, "sha256": hashlib.sha256(text.encode()).hexdigest() if text else None,
            "clauses": clauses, "negotiation": negotiation, "blockers": blockers,
            "decisions": [*decisions, "Check legal identity, capacity, notices, local law, forum and signature formalities separately."],
            "mandate_confirmed": False, **FLAGS}
