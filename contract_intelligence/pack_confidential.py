"""Original B2B confidentiality instruments. All example answers are fictional."""
import re
from typing import Any
from unicodedata import normalize


def _timing(a: dict[str, Any]) -> list[str]:
    errors = []
    if not re.fullmatch("[A-Z]{3}", str(a.get("currency", ""))):
        errors.append("Use a three-letter uppercase currency code for the proposed limit.")
    for key, limit in (("alert_hours", 72), ("clear_days", 90), ("protection_years", 30),
                       ("rotation_days", 365), ("minimum_count", 1000000)):
        if key in a and (type(a[key]) is not int or not 1 <= a[key] <= limit):
            errors.append(f"{key} must be an integer from 1 to {limit}.")
    if type(a.get("minimum_count")) is int and a["minimum_count"] < 2:
        errors.append("A single contributor cannot constitute an aggregate.")
    if type(a.get("rotation_days")) is int and type(a.get("clear_days")) is int:
        if a["rotation_days"] < a["clear_days"]:
            errors.append("The outer backup deadline cannot precede the active-copy deadline.")
    return errors


def _clean(a: dict[str, Any]) -> list[str]:
    errors = _timing(a)
    for key in ("analyst", "gatekeeper", "sponsor"):
        if isinstance(a.get(key), str):
            identity = normalize("NFKC", a[key]).casefold().split()
            for other in ("analyst", "gatekeeper", "sponsor"):
                if key < other and isinstance(a.get(other), str) and identity == normalize("NFKC", a[other]).casefold().split():
                    errors.append("Separate the analyst, independent release reviewer and report recipient.")
    return errors


_CLOCKS = {
    "alert_hours": ("Maximum hours from awareness to initial incident alert", 24),
    "clear_days": ("Calendar days to clear active records", 10),
    "protection_years": ("Years of protection following expiry or earlier termination", 4),
}
_NDA_FILES = {
    **_CLOCKS,
    "rotation_days": ("Outer calendar-day deadline for overwriting backup copies", 90),
}
_EXCEPTION = (
    "The Recipient may exclude only the part it can show by reliable evidence was already lawfully in its possession "
    "without restriction, is or becomes public without breach of duty, came without restriction from a source entitled "
    "to disclose it or was developed independently without using Confidential Information. The Recipient shall "
    "assess the combination separately where individual elements are public."
)
_COMPULSION = (
    "A party may disclose the minimum required by law, a binding order or a competent regulator. Where lawful and "
    "practicable it shall first inform the other party, request confidential treatment and assist a challenge at "
    "the other party’s expense without missing any compulsory deadline. Nothing in this Agreement restricts a "
    "protected report, cooperation with a competent authority or a disclosure that cannot lawfully be restricted. "
    "No consent or advance warning is required for protected reporting."
)
_RESERVE = (
    "The Recipient may retain only records required by law or a documented legal hold, restricted to its legal "
    "and compliance personnel for that reason, and copies in automatic recovery media inaccessible in ordinary use. "
    "It shall erase held records promptly when the requirement ends and overwrite recovery copies within "
    "{rotation_days} calendar days of the same clearance trigger unless a legal hold requires preservation. "
    "On restoration it shall isolate and remove protected material before business access resumes. Restrictions "
    "on access, use and disclosure continue for any retained copy until it is cleared."
)
_TAIL = (
    "Protection after the ordinary period",
    {
        "fixed": "The same period applies to all classes of Confidential Information, subject to the rules on retained copies.",
        "secrets": "For information that qualifies as a trade secret, protection continues beyond that period for "
                   "as long as it qualifies, without relieving anyone of liability for a loss of secrecy caused by breach.",
    },
)
_REMEDIES = (
    "Financial exposure for breach",
    {
        "aggregate": "Each party’s combined liability for all claims arising out of or in connection with this Agreement, "
                     "across all disclosures and all causes of action, shall not exceed {currency} {cap}. "
                     "Claims and recovery costs falling within that limit draw on the same amount.",
        "uncapped": "There is no agreed monetary ceiling on either party’s liability under or in connection with this Agreement.",
    },
)
_RELIEF = (
    "Operational alerts under this Agreement are separate from formal notices and must be sent directly to the identified contacts. "
    "Each party may seek urgent protective relief without waiting for a damages assessment. {exposure} "
    "No limit applies to fraud, fraudulent misrepresentation, deliberate unauthorised disclosure, death or personal "
    "injury caused by negligence or liability that cannot lawfully be limited. Each party shall take reasonable "
    "steps to contain its loss and may not recover twice for the same harm."
)
_CAP = {
    "currency": ("Currency code for the proposed aggregate ceiling", "GBP"),
    "cap": ("Proposed ceiling in whole currency units, used only if aggregate is selected", 250000),
}
_CHECKS = [
    "Map oral, historical and derived material. Check disclosure rights, permitted recipients and any existing NDA or later services terms.",
    "Verify backup rotation, legal holds and restoration controls with IT. Test deletion and certification against the shortest deadline.",
    "Check the exposure election against probable loss and insurance, including deliberate acts, applicable local rules and urgent relief.",
    "Confirm incident contacts and formal notice addresses independently. Check that statutory response periods can still be met.",
]
_MUTUAL = dict(
    title="Mutual NDA",
    roles=("Party A", "Party B"),
    fields={
        **_NDA_FILES, **_CAP,
        "purpose": ("Specific evaluation activity", "evaluating a shared warehouse forecasting pilot"),
        "stream_a": ("Party A disclosure stream", "historical stock movement summaries"),
        "stream_b": ("Party B disclosure stream", "forecast logic and sample performance reports"),
        "channel": ("Approved transfer channel", "Cedar restricted project room"),
        "lead_a": ("Party A security contact", "security-a@example.invalid"),
        "lead_b": ("Party B security contact", "security-b@example.invalid"),
    },
    options={
        "access": ("Access beyond each party’s own personnel", {
            "advisers": "External access is limited to professional advisers subject to enforceable duties of confidence.",
            "group": "Professional advisers and personnel of companies controlled by the Recipient may also receive "
                     "access on equivalent confidentiality terms. The Recipient shall withdraw access and procure "
                     "clearance before a company leaves its control.",
        }),
        "tail": _TAIL, "exposure": _REMEDIES,
    },
    clauses=[
        ("Exchange and purpose",
         "The parties may exchange information solely for {purpose} (the Purpose). For each exchange the party "
         "supplying the information, directly or through another person, is the Discloser and the other party is "
         "the Recipient. These roles reverse when information flows in the other direction. Neither party is "
         "obliged to disclose material or to proceed with a transaction."),
        ("Protected exchanges",
         "Confidential Information means the existence and progress of discussions and information disclosed "
         "during the term for the Purpose that is marked confidential or reasonably recognisable as such from "
         "its nature or context. It includes demonstrations, oral statements, Schedule 1 materials and work "
         "products to the extent they reveal that information. A missing entry in the exchange log does not "
         "remove protection. " + _EXCEPTION),
        ("Limited use and recipients",
         "The Recipient shall keep Confidential Information confidential and use it only for the Purpose, including "
         "where it is recalled from memory. It may give access to its employees and officers. {access} In all "
         "cases it shall limit access to those who need it for the Purpose, explain the restrictions first and "
         "ensure equivalent contractual or professional duties apply. It is responsible for their conduct as for its own."),
        ("Handling and escalation",
         "Each Recipient shall take at least reasonable care and the same precautions it applies to comparable "
         "information of its own. It shall operate Schedule 2, contain suspected loss or misuse immediately and "
         "alert the Discloser without undue delay and within {alert_hours} hours of awareness of a suspected incident. "
         "It shall preserve evidence, update the Discloser as material facts emerge and cooperate in recovery."),
        ("Lawful disclosures", _COMPULSION),
        ("Ownership and reliance",
         "All existing rights remain with their holders. The Discloser permits only the copying reasonably necessary "
         "for the Purpose. Neither party grants rights to commercialise the other’s work or train a model using "
         "it. Each shall verify information before relying on it. Neither warrants completeness or accuracy. "
         "Neither may announce the discussions without the other’s prior written consent, subject to clause 6."),
        ("Closing the exchange",
         "Either party may end this Agreement by written notice effective on receipt. On expiry, earlier termination "
         "or written request from the Discloser for identified material, whichever occurs first for that material, "
         "the Recipient shall cease use immediately. Within {clear_days} calendar days of that event it shall return "
         "originals and erase other copies, including extracts held by permitted recipients, and confirm compliance "
         "in writing identifying permitted exceptions. " + _RESERVE),
        ("Duration of protection",
         "Restrictions on use, disclosure and publicity and the safeguarding duties continue for {protection_years} "
         "years after expiry or earlier termination. {tail} Clearance, lawful disclosure, ownership, accrued claims "
         "and the provisions needed to enforce them survive to the extent required to give them effect."),
        ("Remedies and limits", _RELIEF),
    ],
    schedules=[
        ("Exchange register",
         "Party A stream — {stream_a}. Party B stream — {stream_b}. The sender shall record source, date, version "
         "and access group for each upload in {channel}. The receiving project lead shall identify extracts by "
         "source and record the return or erasure date. Both parties shall record the subject of sensitive meetings "
         "without circulating their content beyond the attending authorised group."),
        ("Security procedure",
         "Party A contact — {lead_a}. Party B contact — {lead_b}. Route operational alerts to the affected party’s "
         "contact with the known time, material, recipients and containment steps. Use {channel} with individual "
         "accounts and multi-factor authentication for file exchange. Prohibit public links, shared credentials and "
         "uploads to external analysis tools. Remove access when a person changes responsibilities or leaves. "
         "Pause any transfer of personal data pending agreement of the necessary safeguards."),
    ],
    checks=[*_CHECKS, "Compare the sensitivity of each stream before adopting identical survival and financial limits."],
    positions=[
        ("Reciprocity", "Ring-fence Party A’s operating data against reuse in other bids.",
         "Preserve Party B’s ability to develop forecasting methods independently.",
         "Permit evidenced independent development against source logs and restricted team access.",
         "Refer overlapping development teams or a residual knowledge licence to both information owners."),
        ("Group access", "Keep disclosures within the named evaluation team.",
         "Allow technical validation by controlled entities.",
         "Allow access only while control continues and require documented handback on disposal.",
         "Require separate approval for competitors, financiers and cross-border access."),
        ("Survival", "Preserve protection for confidential operating processes.",
         "Set a measurable end date for routine evaluation records.",
         "Use a fixed general period with a separate qualifying trade secret tail.",
         "Check the classification evidence and retention capability before extending protection."),
    ],
    validate=_timing,
)

_UNILATERAL = dict(
    title="Unilateral NDA",
    roles=("Discloser", "Recipient"),
    fields={
        **_NDA_FILES, **_CAP,
        "purpose": ("Sole permitted activity", "assessing a production licence for the Cedar process"),
        "assets": ("Restricted package and version", "Cedar process diagrams D4 and bench samples B7"),
        "custodian": ("Recipient officer responsible for custody", "technical diligence manager"),
        "site": ("Permitted review facility", "Fictional Laboratory, secure room 2"),
        "alert_to": ("Discloser incident desk", "incident@example.invalid"),
    },
    options={
        "inspection": ("Level of technical examination", {
            "observe": "The Recipient may observe a demonstration and read the documentation. It may not operate, "
                       "sample, measure or record the equipment or material.",
            "test": "The Recipient may run non-destructive tests under a protocol signed by both parties before testing. "
                    "The protocol shall identify the operator, specimen, measurements and stopping conditions. "
                    "Test results are Confidential Information and must be entered in the custody register.",
        }),
        "evidence": ("Treatment of oral information", {
            "context": "Oral disclosures are covered when a reasonable recipient would understand them to be confidential.",
            "confirm": "An oral disclosure identified as confidential at the time is protected for 15 calendar days "
                       "and thereafter only if the Discloser sends a written summary identifying it within that period. "
                       "This condition does not reduce protection for the same content independently disclosed in protected records.",
        }),
        "tail": _TAIL, "exposure": _REMEDIES,
    },
    clauses=[
        ("One-way evaluation",
         "In return for access on these terms the Recipient shall use the Discloser’s material solely for {purpose} "
         "(the Purpose). The Discloser may withdraw access at any time by written notice. The Recipient shall withhold its own "
         "sensitive material unless separate protection is arranged. Neither party commits to a licence or purchase."),
        ("Information boundary",
         "Confidential Information comprises the package in Schedule 1, information obtained by observing it and "
         "other non-oral information provided during the term by or for the Discloser for the Purpose that is marked "
         "confidential or reasonably appears confidential. It covers the fact of evaluation and any analysis to the "
         "extent it reveals protected content. {evidence} " + _EXCEPTION),
        ("Custody and disclosure",
         "The Recipient shall keep Confidential Information confidential, use at least reasonable care and restrict "
         "access to its employees and independent legal advisers who need it for the Purpose. Before access it shall "
         "verify equivalent written or professional confidentiality duties and brief each person on the permitted "
         "activity. It answers for each person’s conduct as its own. Affiliates, subcontractors and financiers "
         "require the Discloser’s prior written permission and the same protections."),
        ("Inspection limits",
         "{inspection} Except where a restriction cannot lawfully apply, the Recipient shall not dismantle, reverse "
         "engineer, reproduce for manufacture or derive composition from the package. It shall not upload material "
         "to external tools or use the results to train a model. It shall record and isolate any unexpected personal "
         "data and await agreed handling instructions before further use."),
        ("Compulsory access and reporting", _COMPULSION),
        ("Loss and verification",
         "The Recipient shall follow Schedule 2 and report suspected loss or unauthorised access to {alert_to} "
         "without undue delay and within {alert_hours} hours of awareness. It shall stop affected work, preserve "
         "records and help contain the incident. On reasonable grounds for suspecting breach the Discloser may "
         "request relevant custody extracts and an explanation. The Recipient may redact unrelated confidential "
         "content while preserving the audit trail."),
        ("Title and assessment",
         "The Discloser retains its rights in the package. The Recipient receives only a limited permission for "
         "the Purpose and shall not use Confidential Information in any application for intellectual property "
         "rights. The Discloser gives no assurance of suitability for manufacture. The Recipient shall make its "
         "own assessment and shall not publicise the evaluation without written consent, subject to clause 6."),
        ("Withdrawal and handback",
         "Either party may terminate by written notice on receipt. Upon expiry, earlier termination or receipt of "
         "the Discloser’s written demand or withdrawal of access, whichever occurs first, the Recipient shall stop work, revoke access and "
         "secure the package. It shall return all physical items intact and erase working records within {clear_days} "
         "calendar days after that event and supply the reconciliation in Schedule 2 within the same period. " + _RESERVE),
        ("Continuing duties",
         "The Recipient’s use, confidentiality, security and publicity restrictions continue for {protection_years} "
         "years after expiry or earlier termination. {tail} Withdrawal does not release accrued claims. Handback, "
         "incident cooperation, lawful reporting, ownership and remedies continue as needed to complete outstanding obligations."),
        ("Remedies and financial allocation", _RELIEF),
    ],
    schedules=[
        ("Restricted package and location",
         "Package — {assets}. Custody lead — {custodian}. Authorised review facility — {site}. At delivery the "
         "custody lead shall reconcile identifiers, seals, quantities and file versions with the dispatch list. "
         "Quarantine any unmatched item pending instructions. Keep physical items locked when unattended and "
         "digital files in an encrypted workspace at the facility. No off-site working copies are permitted."),
        ("Chain of custody and close-out",
         "The custody lead shall log each access with name, authority, time, item and activity. Record any approved "
         "test by protocol reference. On incident preserve access records and report missing items, last known "
         "holders and recovery measures. On closure give the Discloser a signed inventory showing items received, "
         "items returned, erasure dates and residual records with their retention basis and review date. Report "
         "unresolved discrepancies separately and confirm final disposal of retained copies when completed."),
    ],
    checks=[*_CHECKS, "Check laboratory controls, sample safety, export restrictions and any mandatory rights of examination.",
            "Identify earlier disclosures and obtain separate protection if the Recipient will supply sensitive material."],
    positions=[
        ("Examination", "Preserve the specimen and restrict observation to a demonstration.",
         "Obtain repeatable evidence of performance before investing.",
         "Permit witnessed non-destructive testing against a signed protocol with a stop rule.",
         "Escalate destructive tests, composition analysis and requests for production use."),
        ("Oral statements", "Protect sensitive technical explanations given during the visit.",
         "Make the obligations traceable to identifiable statements.",
         "Agree time-limited interim cover followed by written identification of the protected discussion.",
         "Require a technical owner to manage summaries if key information will be given orally."),
        ("Financial recourse", "Keep meaningful recovery where the prototype could be copied.",
         "Limit aggregate exposure across all samples to an insurable figure.",
         "Test the proposed aggregate against replication cost and preserve recourse for deliberate disclosure.",
         "Obtain risk-owner approval for any uninsured balance, uncapped risk or inability to evidence loss."),
    ],
    validate=_timing,
)

_CLEAN_TEAM = dict(
    title="Clean team agreement",
    roles=("Provider", "Reviewer"),
    fields={
        **_CLOCKS, **_CAP,
        "purpose": ("Narrow diligence question", "assessing historic capacity utilisation for project Cedar"),
        "dataset": ("Historical dataset, period and version", "Cedar 2025 monthly capacity records from 25 independent operators, extract 4"),
        "room": ("Isolated workspace", "Cedar restricted enclave C"),
        "analyst": ("Named authorised analyst", "Ari Example"),
        "gatekeeper": ("Independent release reviewer", "Sam Example"),
        "sponsor": ("Named recipient of cleared output", "Lee Example"),
        "metric": ("Permitted aggregate metric", "annual capacity utilisation across all facilities"),
        "minimum_count": ("Minimum distinct independent contributors per reported cell", 10),
        "incident_desk": ("Provider incident desk", "cleanroom@example.invalid"),
    },
    options={
        "membership": ("Eligible analysts", {
            "external": "Only an external professional adviser independent of both parties’ commercial teams may serve as analyst.",
            "ringfenced": "An internal specialist may serve as analyst only if removed from commercial decisions before "
                          "access and kept out of decisions touching the data for twelve months after last access. "
                          "The Reviewer shall document reporting lines and reassignment before activation.",
        }),
        "release": ("Route for releasing a report", {
            "joint": "Release requires the gatekeeper’s written clearance and the Provider’s written approval of "
                     "the same version. Silence is a refusal.",
            "independent": "The gatekeeper may clear a compliant version by written decision without a second "
                           "approval and shall give both parties the release record before delivery.",
        }),
        "exposure": _REMEDIES,
    },
    clauses=[
        ("Limited mandate",
         "The Provider may make the Schedule 1 dataset available solely for {purpose} (the Purpose). The Reviewer "
         "shall conduct the analysis under this Agreement and is responsible for its appointed personnel and advisers "
         "as for itself. Neither party shall share commercial plans, coordinate market conduct or implement any "
         "proposed transaction through this process. Either may decline a request without disclosing further data."),
        ("Restricted Material",
         "Restricted Material means the supplied records, queries, working papers, provisional findings and any "
         "combination or extract capable of revealing the underlying information. The Reviewer shall keep it "
         "confidential and use it only for the Purpose within the approved workspace. Information demonstrably "
         "public without breach or obtained independently and lawfully without restriction may be used from its "
         "independent source. This does not permit export of any workspace material."),
        ("Admission controls",
         "The Reviewer shall appoint only the individuals listed in Schedule 2 and obtain written undertakings "
         "enforcing their respective restrictions before access. {membership} The gatekeeper must be independent "
         "of the analysis and both commercial teams. Neither analyst nor gatekeeper may set prices, allocate "
         "customers, negotiate bids or advise operating teams using the material. A change of role suspends "
         "access immediately. Replacements require a signed amendment and fresh conflict review."),
        ("Data admission and isolation",
         "Before enabling access the Provider shall verify sharing rights, remove direct identifiers and screen "
         "the upload against Schedule 1. Both parties shall record specialist clearance of the proposed exchange "
         "and any required personal data arrangements. Absent clearance, access remains closed. The Provider "
         "shall administer individual accounts with multi-factor authentication and disable download, printing, "
         "clipboard export and external connections. The Reviewer shall prohibit screenshots, transcription "
         "outside the workspace, re-identification and linkage to external datasets."),
        ("Permitted analysis",
         "Only the analyst may run the Schedule 1 analysis. The gatekeeper may inspect inputs and reproduce the "
         "calculation solely to assess release safety. The Reviewer shall record every query, operator, input "
         "version, time and result identifier. It shall reject requests to investigate named accounts or disclose "
         "disaggregated prices. It shall route all questions through the gatekeeper and log responses in the workspace."),
        ("Release decision",
         "Only a report passing every test in Schedule 3 may leave the workspace through the controlled release "
         "channel. {release} The Reviewer shall ensure that the gatekeeper transmits only the cleared version to the sponsor in Schedule 2 "
         "using encrypted delivery. The Reviewer shall bind the sponsor to use it only for the Purpose, keep it "
         "confidential, avoid onward circulation and refrain from operational use. Any correction requires fresh "
         "review. No preliminary findings may be conveyed orally or by implication."),
        ("Compulsion and protected reports", _COMPULSION + " This clause overrides inconsistent release restrictions."),
        ("Interruption and investigation",
         "Either party may require immediate suspension on suspected leakage, conflict or unsafe output. The "
         "Provider shall disable affected access. The Reviewer shall alert {incident_desk} and the Provider shall "
         "alert the gatekeeper without undue delay, each within {alert_hours} hours of becoming aware of an "
         "incident. Both shall preserve logs, identify affected versions, recall exposed reports and document "
         "containment. Resumption requires both parties’ written approval following a fresh risk assessment."),
        ("Rights and independent decision",
         "The Provider retains its rights in the source material and grants only the access needed for this process. "
         "It gives no assurance of dataset completeness. The Reviewer shall make its own assessment of limitations "
         "and shall neither repurpose the analysis nor use it to train any system. Each party retains independent "
         "control over its commercial conduct and bears its own evaluation costs."),
        ("Closure",
         "Either party may terminate by written notice effective on receipt. At the earliest of completion of the "
         "Purpose, expiry and termination the Provider shall revoke access and the Reviewer shall cease all use. "
         "Within {clear_days} calendar days thereafter each shall erase its project copies, including delivered "
         "reports, and certify completion to the other. The Provider may keep its independent source records. "
         "The parties shall configure the workspace without separate recovery copies. Records required by law "
         "or legal hold shall be isolated under legal supervision, used only for that requirement and erased when it ends."),
        ("Continuing restrictions",
         "Confidentiality, restrictions on use and incident cooperation continue for {protection_years} years "
         "after expiry or earlier termination and, for retained records, until lawful disposal if later. Role "
         "restrictions continue for any period expressly stated. Closure does not prejudice accrued claims, "
         "lawful reporting, ownership, disposal obligations or the means of enforcing them."),
        ("Remedies and limits", _RELIEF),
    ],
    schedules=[
        ("Data envelope",
         "Approved source — {dataset}. Workspace — {room}. Permitted calculation — {metric}. Limit input fields "
         "to historical measurements and coded keys necessary for that calculation. Keep the key outside the "
         "workspace under Provider control. Exclude forecasts, live bids, customer identities, individual prices "
         "and prospective strategy. The Provider shall quarantine out-of-scope rows and record the correction "
         "before reopening the affected extract."),
        ("Access register",
         "Analyst — {analyst}, restricted to in-room computation. Gatekeeper — {gatekeeper}, restricted to "
         "verification, incident handling and release control. Sponsor — {sponsor}, cleared reports only, no "
         "workspace account. Record the undertaking, conflict assessment, activation, access review and revocation "
         "against each relevant name. The Provider’s administrators shall confine support to technical functions "
         "and shall not circulate results."),
        ("Release tests and evidence",
         "Suppress any cell based on fewer than {minimum_count} distinct independent contributors. Suppress "
         "additional totals where subtraction, repeated requests, dominance by one contributor or comparison "
         "with earlier releases could reveal any individual value or sensitive strategy. A count alone never "
         "authorises disclosure. Reject unsafe reports in full pending a new calculation. Strip metadata, hidden "
         "sheets, comments, formulas and raw attachments. The gatekeeper shall record the final version, source, "
         "suppression decisions, cumulative inference assessment, clearances, delivery time and recipient."),
    ],
    checks=[
        "Obtain competition and privacy advice before admitting data. Test necessity, source rights and whether the exchange should happen at all.",
        "Verify identities, written duties, conflicts, reporting lines, cooling-off feasibility and actual separation of commercial personnel.",
        "Test the metric against source exclusions, dominance, differencing, previous reports and outside knowledge. A numerical floor is no safe harbour.",
        "Test isolation, logging, emergency withdrawal, authorised release channel and erasure across all devices and retained records.",
        "Confirm the exposure election and insurance respond to operational misuse and third-party personnel. Review any parallel NDA for conflicts.",
    ],
    positions=[
        ("Membership", "Require external professionals insulated from current operations.",
         "Use an internal technical specialist to avoid duplicating expertise.",
         "Permit a documented reassignment and post-access restriction only after conflict clearance.",
         "Stop if reporting lines, staff cover or enforceability make separation unreliable."),
        ("Output control", "Review the exact version before any release.",
         "Avoid a discretionary veto over unfavourable findings.",
         "Allow an independent gatekeeper to apply documented tests and log the decision before delivery.",
         "Do not release where combinations could reveal identity, strategy or recent trading terms."),
        ("Data minimisation", "Provide only historical coded measurements.",
         "Obtain enough information to reproduce the agreed calculation.",
         "Demonstrate the calculation inside the workspace and disclose only a cleared aggregate.",
         "Require renewed specialist clearance for new metrics, time windows or fields."),
    ],
    validate=_clean,
)

SPECS = {"PRE-01": _MUTUAL, "PRE-02": _UNILATERAL, "PRE-04": _CLEAN_TEAM}
