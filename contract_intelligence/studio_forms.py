"""Synthetic short-form specifications. Only trusted module text is interpolated."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Form:
    title: str
    provisions: tuple[str, ...]
    optional: str
    checks: str
    schedule: bool = False


# Type, question, fictional example, maximum length/value. No example is a default.
FIELDS: dict[str, tuple[str, str, str | int, int]] = {
    "customer": ("text", "Customer legal name", "Northstar Sample Customer", 120),
    "supplier": ("text", "Supplier legal name", "Lantern Sample Supplier", 120),
    "start": ("date", "Effective date", "2027-01-01", 10),
    "end": ("date", "Last day of term", "2027-12-31", 10),
    "parent": ("text", "Parent agreement and version", "Sample services agreement v1 dated 1 January 2027", 160),
    "law": ("text", "Governing law", "England and Wales", 100),
    "forum": ("text", "Exclusive court forum", "the courts of England and Wales", 100),
    "purpose": ("text", "Permitted purpose", "evaluation of the sample hosting proposal", 300),
    "years": ("integer", "Protection period after expiry in years", 3, 100),
    "scope": ("text", "Agreed work or service", "operation of the sample reporting portal", 300),
    "price": ("integer", "Total fee in whole GBP excluding tax", 120000, 1000000000),
    "goods": ("text", "Goods specification", "sample steel brackets to drawing A4", 300),
    "quantity": ("integer", "Number of units", 50, 100000000),
    "place": ("text", "Delivery location", "Sample Warehouse B", 180),
    "delivery": ("date", "Delivery deadline", "2027-02-28", 10),
    "output": ("text", "Deliverable", "validated monthly export in UTF-8 CSV", 300),
    "test": ("text", "Acceptance criteria", "all sample totals match the signed test file", 300),
    "software": ("text", "Product and version", "Fictional Ledger 2", 150),
    "users": ("integer", "Maximum named users", 100, 1000000),
    "hours": ("text", "Support hours and time zone", "Monday to Friday 09:00 to 17:00 UTC", 150),
    "response": ("integer", "Critical response in support minutes", 45, 1440),
    "uptime": ("integer", "Monthly availability in basis points", 9950, 10000),
    "credit": ("integer", "Credit percentage of monthly service fee", 10, 100),
    "notice": ("integer", "Incident reporting deadline in hours", 8, 168),
    "data": ("text", "Data categories", "sample event identifiers and timestamps", 300),
    "region": ("text", "Permitted processing locations", "London and Manchester", 200),
    "subscribers": ("text", "Individuals concerned", "authorised portal users", 200),
    "format": ("text", "Transfer format and schema", "UTF-8 CSV under sample schema 3", 200),
    "target": ("text", "Destination", "Customer-controlled sample storage location", 200),
    "handover": ("integer", "Transition period in days", 30, 365),
    "request": ("text", "Change description", "add a monthly reconciliation report", 300),
    "effect": ("text", "Effect on charges and milestones", "fees remain unchanged and delivery moves to 1 June 2027", 300),
}

_TERM = "The term ends on {end} unless terminated earlier under this agreement."
_FEE = "The total fee is GBP {price} excluding applicable tax."
_SERVICE = "The Supplier shall provide the following service to the Customer: {scope}."
_ACCEPT = "The agreed acceptance criteria are as follows: {test}."

FORMS = {
    "COM-01": Form("Master services agreement", (
        _TERM, _SERVICE, _FEE,
        "Each additional order requires a written scope, price and timetable agreed by both parties. "
        "An order overrides this agreement only for a clause expressly identified in that order.",
        "The Supplier shall maintain a register of commitments and review delivery with the Customer monthly.",
        "Termination does not extinguish accrued rights, payment obligations or continuing duties of confidentiality.",
    ), "PAYMENT DISPUTE EXPENSES INDEX DEPENDENCIES CHANGE-CONTROL IP BACKGROUND INDEMNITY-IP INSURANCE CONFIDENTIALITY SUBCONTRACT LIAB-CAP FORCE-MAJEURE TERMINATION-BREACH TERMINATION-CONVENIENCE EXIT ASSIGNMENT NOTICES DISPUTE-RESOLUTION",
    "Check order precedence, liability exceptions, fees outside the term, tax, indemnities and transition charges."),
    "COM-02": Form("Supply of goods", (
        "The Supplier shall supply {quantity} units of the following goods: {goods}.",
        "Delivery shall be made to {place} by {delivery} with a packing list identifying each consignment.",
        _FEE, "The Supplier shall replace goods failing the specification and arrange collection at its expense.",
    ), "DELIVERY TITLE INSPECTION PAYMENT DISPUTE WARRANTY INSURANCE FORCE-MAJEURE TERMINATION-BREACH NOTICES",
    "Check transport, insurance, tax, inspection deadlines, title and the effect of local sale terms."),
    "COM-20": Form("Statement of work", (
        _SERVICE, "The Supplier shall deliver {output} by {delivery}.", _ACCEPT, _FEE,
        "The Customer shall supply representative test material before the first acceptance test.",
    ), "DEPENDENCIES ACCEPT CURE CHANGE-CONTROL EXPENSES IP BACKGROUND",
    "Align deliverable rights, testing, acceptance, change approvals and invoices with the master terms.", True),
    "TEC-01": Form("Hosted software subscription", (
        _TERM, "The Supplier shall host {software} for up to {users} named users of the Customer.", _FEE,
        "The Supplier shall provide support during {hours}. The Customer retains its rights in uploaded data.",
        "The Supplier shall keep Customer data available for export before closing the account.",
    ), "ACCESS PAYMENT DISPUTE SUSPEND SECURITY INCIDENT BACKUP CONTINUITY SUBCONTRACT PORTABILITY RETURN LIAB-CAP TERMINATION-BREACH EXIT",
    "Complete service levels, data terms, restoration targets, exceptions and exit sequencing."),
    "TEC-02": Form("On-premise software licence", (
        _TERM, "The Supplier grants the Customer a non-exclusive licence to use {software} for up to {users} named users during the term.",
        _FEE, "On expiry the Customer shall stop using the software and remove installed copies unless a renewal has been agreed.",
    ), "LICENCE PAYMENT DISPUTE INDEMNITY-IP LIAB-CAP TERMINATION-BREACH",
    "Confirm licence metrics, third-party code, territory, maintenance rights and exceptions."),
    "TEC-07": Form("Software support schedule", (
        "This schedule covers {software} during {hours}.",
        "A critical incident prevents production use without a reasonable workaround. The Supplier shall respond within {response} minutes counted during support hours after receiving the incident report.",
        "The response shall identify the owner, current findings and the next update time.",
    ), "SUPPORT REPORT CHANGE-CONTROL", "Agree incident channels, exclusions and resolution milestones separately from response.", True),
    "TEC-08": Form("Service level schedule", (
        _SERVICE, "Monthly availability shall be at least {uptime}%. Divide available minutes by total minutes in the calendar month after removing agreed exclusions from both counts. Measure in UTC.",
        "A month below target earns a credit of {credit}% of the monthly fee for the affected service. No credit is payable twice for the same shortfall.",
    ), "MAINTENANCE REPORT CREDIT CHRONIC", "Check the monthly fee basis, partial months, zero denominator, remedies and termination.", True),
    "TEC-14": Form("Proof of concept", (
        _TERM, "The Supplier shall make {software} available solely for {purpose} in a separate test environment.",
        "The Customer shall use synthetic data only. Neither party commits to a production purchase.", _ACCEPT,
        "At the end of the trial the parties shall document the results and close access.",
    ), "CONFIDENTIALITY SECURITY RETURN", "Check evaluation rights, cost allocation, ownership of feedback and test data.", True),
    "TEC-15": Form("Data migration schedule", (
        "The Supplier shall transfer {data} in {format} to {target} by {delivery}.",
        "The Supplier shall compare source and destination counts, record exceptions and retain a rollback copy until reconciliation.",
        _ACCEPT, "The Supplier shall delete the rollback copy after written acceptance unless the Customer instructs otherwise.",
    ), "DEPENDENCIES SECURITY INCIDENT ACCEPT CURE", "Verify lawful access, transfer authority, rollback period and secure erasure.", True),
    "DAT-01": Form("Processing instructions addendum", (
        _TERM, "The Supplier shall process {data} about {subscribers} solely for {purpose} in {region}.",
        "The Supplier shall ensure confidentiality of authorised personnel, forward individual requests promptly and assist with assessments and enquiries.",
        "At the Customer's choice the Supplier shall return or erase the data at the end of processing, subject to identified retention requirements.",
    ), "DATA-PROCESSING SECURITY INCIDENT SUBCONTRACT AUDIT",
    "Issue-spotting draft only. Verify actual roles, compulsory terms, transfers, subprocessors and local law before reliance.", True),
    "DAT-07": Form("AI procurement addendum", (
        "The Supplier shall provide {software} solely for {purpose}. Permitted inputs are limited to {data}.",
        "The parties shall document testing on representative inputs, known failure modes and the escalation route for materially incorrect output.",
        "The Customer may stop use immediately if testing identifies material harm and shall notify the Supplier of the reason.",
    ), "TRAINING OUTPUT MODEL SECURITY INCIDENT AUDIT", "Verify use classification, rights in inputs and outputs, oversight, personal data and sector rules.", True),
    "DAT-10": Form("Information security schedule", (
        "The Supplier shall protect {data} in {region}. Access requires individual accounts and multi-factor authentication.",
        "The Supplier shall notify the Customer within {notice} hours of becoming aware of a compromise affecting those records and provide a written incident chronology.",
        "The Supplier shall remove access on departure of authorised personnel and keep a record of access changes.",
    ), "SECURITY BACKUP CONTINUITY AUDIT SUBCONTRACT", "Check scope, statutory reporting windows, incident triggers and recovery objectives.", True),
    "LIF-12": Form("Exit management schedule", (
        "For {handover} days following termination the Supplier shall maintain export access and transfer {data} in {format} to {target}.",
        "Both parties shall reconcile record counts before the Supplier removes production access and records outstanding exceptions.",
        "The Supplier shall identify unresolved dependencies and arrange handover to the replacement provider selected by the Customer.",
    ), "SECURITY RETURN", "Resolve export and deletion sequencing before expiry, plus additional fees and continuity.", True),
    "LIF-01": Form("Variation agreement", (
        "The parties agree the following change with effect from {start}: {request}.",
        "The effect on the existing price and timetable is as follows: {effect}.",
        "All other terms remain unchanged. This variation prevails only to the extent necessary to implement the express change.",
    ), "", "Verify the precise provisions replaced, formalities, authority and consents.", True),
}

for _code, _mutual in (("PRE-01", True), ("PRE-02", False)):
    FORMS[_code] = Form("Mutual confidentiality agreement" if _mutual else "Unilateral confidentiality agreement", (
        _TERM,
        ("Each party is a discloser when supplying information and a recipient when receiving it."
         if _mutual else "The Customer is the discloser and the Supplier is the recipient."),
        "Confidential information means non-public information disclosed for {purpose} during the term that is marked confidential or reasonably understood to be confidential.",
        "The recipient shall use confidential information only for that purpose, secure it against unauthorised disclosure and disclose it only to personnel or advisers who need it and owe equivalent obligations.",
        "These duties exclude information the recipient demonstrates was already lawfully known, independently developed, received lawfully without restriction or public without breach.",
        "The recipient may make a required disclosure limited to what is compulsory and shall give advance notice where permitted.",
        "On request the recipient shall return or delete confidential information except compulsory records, which remain protected. The confidentiality duties continue for {years} years after expiry.",
    ), "NOTICES DISPUTE-RESOLUTION", "Check permitted recipients, compelled disclosure, archive retention and any need for longer trade secret protection.")
