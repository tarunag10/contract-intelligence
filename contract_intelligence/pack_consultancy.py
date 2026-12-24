"""Original fixed-price engagement for a corporate consultancy."""


def _validate(a):
    errors = []
    if not a["start_date"] < a["delivery_date"] < a["end_date"]:
        errors.append("Set delivery within the engagement after commencement.")
    if a["cover"] < a["cap"]:
        errors.append("Reconcile the proposed cap with lower professional indemnity cover before proceeding.")
    if a["deposit"] >= a["fee"]:
        errors.append("The initial instalment must leave a balance payable on acceptance.")
    return errors


SPECS = {
    "CON-02": dict(
        title="Corporate consultancy agreement", roles=("Client", "Consultancy"),
        fields={
            "scope": ("Services", "assess the warehouse picking process and recommend improvements"),
            "deliverable": ("Deliverable", "a process map and costed implementation report"),
            "acceptance": ("Objective acceptance tests", "The report reconciles volumes to the supplied logs and models three demand scenarios."),
            "inputs": ("Client dependencies", "anonymised order logs and read-only access to the test warehouse"),
            "lead": ("Lead consultant", "Alex Example"),
            "delivery_date": ("Delivery deadline", "2027-09-01"),
            "fee": ("Total fee in GBP excluding VAT", 40000),
            "deposit": ("Initial instalment in GBP", 8000),
            "cap": ("Aggregate liability limit in GBP", 80000),
            "cover": ("Professional indemnity cover in GBP", 1000000),
        },
        options={
            "ownership": ("Project IP", {
                "assignment": "The Consultancy hereby assigns to the Client, with effect on payment of the full fee, all existing and future intellectual property rights in the Deliverable created specifically for this engagement. It shall obtain matching written assignments from contributors and execute further documents reasonably required to perfect title.",
                "licence": "The Consultancy retains the rights in the Deliverable and grants the Client on full payment a perpetual, worldwide, non-exclusive, royalty-free licence to use, copy and adapt it for its operations and through service providers bound to confidentiality."}),
            "exit": ("Early exit", {
                "client_notice": "The Client may terminate on 20 calendar days’ written notice. It shall pay for work properly completed up to termination and unavoidable third-party commitments approved in advance, subject to the total fee ceiling.",
                "mutual_notice": "Either party may terminate on 30 calendar days’ written notice. The Client shall pay for work properly performed to termination, up to the total fee. The Consultancy shall provide reasonable handover assistance during notice at no extra cost."})
        },
        clauses=[
            ("Services and standard", "The Consultancy shall {scope} with the skill and care reasonably expected of an experienced specialist. It shall supply the Deliverable described in Schedule 1 and notify the Client promptly of any material assumptions, errors or conflicts of interest."),
            ("Personnel", "The Consultancy controls how it performs the work, supplies its own equipment and remains responsible for all personnel, their remuneration and supervision. It may appoint an equally qualified substitute at its expense after demonstrating competence and security clearance. The Client may object only on reasonable documented grounds."),
            ("Independent engagement", "Neither party may bind the other. The Consultancy may serve other clients subject to its confidentiality and conflict obligations. Each party shall meet its own tax and reporting duties. Where withholding is required the paying party shall provide a record of the deduction."),
            ("Cooperation and change", "The Client shall supply the inputs in Schedule 1 within five calendar days of commencement. The Consultancy shall mitigate any delay and identify the affected tasks in writing. Any revised scope, fee or milestone requires a signed change identifying the additional work, dependencies, price and delivery impact."),
            ("Delivery and review", "The Client shall test the Deliverable against Schedule 1 within ten calendar days of receipt and either confirm acceptance or specify each material failure with supporting details. Silence does not constitute acceptance. The Consultancy shall correct failures at its cost within ten calendar days and resubmit for the same review. A second material failure entitles the Client to terminate and recover sums paid for the rejected work."),
            ("Charges", "The Client shall pay the amounts in Schedule 2. The Consultancy may invoice only after the relevant milestone. It shall show any properly chargeable VAT separately and bear expenses unless the Client has agreed a signed change."),
            ("Rights in work", "{ownership} Before full payment the Client may use the Deliverable solely for review. Each party retains its pre-existing materials. On full payment the Consultancy grants the Client a perpetual worldwide royalty-free right to use and adapt embedded Consultancy materials as necessary to exploit the Deliverable. Third-party restrictions require the Client’s prior written consent."),
            ("Confidentiality", "Each party shall protect the other’s non-public information with reasonable care, use it only for this engagement or the permitted use of the Deliverable and disclose it only to personnel and advisers under equivalent duties who need it. Exceptions apply to independently developed, lawfully obtained or public information and legally required disclosure, with prior warning where lawful. These duties last five years after expiry or termination and continue for trade secrets while they remain secret."),
            ("Security and data", "The Consultancy shall use named accounts and multi-factor authentication and notify the Client without undue delay of suspected unauthorised access. Neither party shall supply personal data for processing on the other’s behalf until the parties agree written processing and security terms. Ordinary business contact details may be used to administer this engagement."),
            ("Risk and insurance", "Each party’s total liability arising from this Agreement, whether in contract, tort or otherwise, is limited to GBP {cap}. This does not limit payment of fees properly due, repayment of unearned advances, fraud, fraudulent misrepresentation, death or personal injury caused by negligence or liability that cannot lawfully be limited. The Consultancy shall maintain professional indemnity cover of at least GBP {cover} per claim during the term and for three years thereafter and provide evidence on request."),
            ("Termination", "{exit} Either party may terminate by written notice for a material breach incapable of remedy or remaining unremedied 14 calendar days after written particulars and a demand to remedy."),
            ("Handover", "On expiry or termination the Consultancy shall deliver completed work, return access credentials and provide a statement crediting all instalments. Any overpayment shall be refunded within 14 calendar days. The Client may use paid work in progress internally under a perpetual non-exclusive licence. Each party shall return or securely delete confidential material except for legally required records and permitted retained work. Accrued rights, payment, confidentiality, intellectual property, insurance, liability and dispute provisions survive."),
        ],
        schedules=[
            ("Scope and acceptance", "Lead consultant — {lead}. The Deliverable is {deliverable}. The Consultancy shall supply it in editable form by {delivery_date}. The Client shall provide {inputs}. Acceptance criteria — {acceptance}"),
            ("Fee and invoicing", "The fixed fee is GBP {fee}. The first instalment of GBP {deposit} is invoiceable on commencement. The remaining balance is invoiceable on written acceptance. The Client shall pay undisputed amounts within 30 calendar days after receipt of a valid invoice, identify disputed items promptly and refer unresolved issues to the parties’ finance leads after ten calendar days."),
        ],
        checks=["Confirm working practices, tax status and substitution in fact.", "Check contributor rights and third-party licences.", "Confirm that acceptance and remediation fit before expiry and verify insurance exclusions."],
        positions=[
            ("Control of work", "Require continuity and security clearance.", "Preserve a genuine right to provide a substitute.", "Allow substitution with documented competence and a funded handover.", "Escalate any expectation of personal service or day-to-day line management."),
            ("Reuse", "Obtain ownership of commissioned results.", "Retain methods and reusable materials.", "Take a broad operational licence in exchange for a lower fixed fee.", "Resolve embedded code rights before delivery."),
            ("Payment", "Tie the balance to objective completion.", "Avoid indefinite sign-off delays.", "Add a timed independent review of contested failures.", "Escalate subjective rejection rights or non-refundable advances."),
        ], validate=_validate)
}
