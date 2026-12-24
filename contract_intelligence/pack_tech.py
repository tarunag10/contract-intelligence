"""Original fictional B2B technology agreements. Negotiating positions are private review notes."""
from datetime import date


def _window(a, minimum):
    try:
        days = (date.fromisoformat(a["end_date"]) - date.fromisoformat(a["start_date"])).days + 1
    except (ValueError, TypeError, KeyError):
        return ["Check the start and end dates."]
    return [] if days >= minimum else [f"Allow at least {minimum} calendar days for delivery and testing."]


def _hosted(a):
    issues = _window(a, 30)
    if a["credit_high"] <= a["credit_low"] or a["credit_high"] > 100:
        issues.append("Set the severe outage credit above the ordinary credit and at most 100%.")
    if a["restore_hours"] > 24:
        issues.append("The restoration commitment must fit within 24 hours.")
    return issues


def _installed(a):
    issues = _window(a, 30)
    if a["trial_days"] + 12 >= (date.fromisoformat(a["end_date"]) - date.fromisoformat(a["start_date"])).days + 1:
        issues.append("Leave time after delivery for the installation test, repair and retest.")
    return issues


def _development(a):
    issues = _window(a, 60)
    if a["prototype_day"] + 27 >= a["release_day"]:
        issues.append("Leave more than 27 days between prototype and release for review, correction, a reminder and the break window.")
    if a["release_day"] + 32 > (date.fromisoformat(a["end_date"]) - date.fromisoformat(a["start_date"])).days + 1:
        issues.append("Allow at least 32 days after scheduled release for testing, correction and handover.")
    if a["prototype_fee"] >= a["project_fee"]:
        issues.append("Leave a positive balance of the project fee for the completed release.")
    return issues


def _protections(a, b):
    return [
        ("Protection of information",
         "Each party shall use the other's non-public information only to perform this Agreement or exercise rights under it. "
         "It shall restrict disclosure to personnel and advisers who need access and owe equivalent duties, protect the information "
         "with reasonable care and answer for their misuse. This excludes information shown to be independently developed, "
         "lawfully received without restriction or public without breach. A party compelled to disclose shall limit disclosure "
         "and give prior warning where lawful. On request after expiry or termination each party shall return or erase the other's "
         "information except as needed for continuing rights, required retention or inaccessible routine backups. Protection "
         "continues for five years after expiry or termination and for trade secrets while they remain secret."),
        ("Third-party rights claims",
         f"The {b} warrants it can grant the rights promised. It shall defend third-party claims alleging that authorised use of "
         f"its supply infringes intellectual property rights and pay final awards and agreed settlements against the {a}. "
         f"The {a} shall promptly notify it, preserve evidence and give reasonable assistance at the {b}'s cost. Late notice "
         f"relieves the {b} only to the extent of actual prejudice. The {b} controls the defence but needs the {a}'s written "
         "consent to admissions or obligations binding it. Cover excludes the extent caused by unauthorised changes or materials "
         f"mandated by the {a}. The {b} shall secure continued use or provide an equivalent lawful substitute at its cost. "
         f"If neither is possible within 30 days of a restriction, the {a} may terminate by notice."),
        ("Allocation of loss",
         "Each party's total liability arising from this Agreement across all claims and causes, including the defence and "
         "payment obligations for infringement, shall not exceed GBP {cap} in aggregate. Neither party is liable for indirect "
         "or consequential loss. Reasonable direct restoration and replacement procurement costs remain recoverable within "
         "the cap. Neither restriction applies to fraud, deliberate misuse of the other's confidential information or liability "
         "which cannot lawfully be limited. Agreed fees, price credits and refunds are payable outside both restrictions. "
         "Each party shall take reasonable steps to reduce loss and may not recover twice for the same loss."),
    ]


def _invoices(payer, provider):
    return ("Invoices and disputes",
            f"The {provider} shall itemise the work or period, applicable credits and any legally due indirect tax, which is "
            f"additional to the prices stated. The {payer} shall pay undisputed amounts within 30 days of receiving a correct "
            "invoice and promptly identify any disputed entry with reasons. Finance leads shall exchange records and meet within "
            "ten days of challenge. Resolved sums are due on the later of the original due date and ten days after resolution. "
            "A genuine dispute does not excuse performance or permit suspension.")


_EXIT = ("Breach and continuing obligations",
         "Either party may terminate by notice for a material breach incapable of remedy or remaining uncured 20 days after "
         "receipt of a notice describing the breach and action required. Expiry or termination preserves accrued claims, "
         "payment and refund duties, confidentiality, liability limits, claims handling, dispute terms and all rights and "
         "obligations expressed or required to continue for exit or continuing use.")


SPECS = {
    "TEC-01": dict(
        title="SaaS subscription and service levels",
        roles=("Subscriber", "Provider"),
        fields={
            "platform": ("Hosted inventory product and edition", "Alder Inventory Cloud, Business edition"),
            "users": ("Included user limit", 100),
            "monthly_fee": ("Full calendar month fee in GBP", 6000),
            "region": ("Permitted hosting, backup and remote support region", "United Kingdom"),
            "restore_hours": ("Maximum hours to restore a critical interruption", 4),
            "credit_low": ("Ordinary service credit percentage", 10),
            "credit_high": ("Severe outage credit percentage", 25),
            "cap": ("Each party's single aggregate liability cap in GBP", 90000),
        },
        options={
            "metric": ("Access measurement", {
                "named": "The limit is {users} individually assigned accounts. The Subscriber may reassign an account when its holder changes duties or leaves. Disabled accounts do not count.",
                "concurrent": "Up to {users} different individuals may have live sessions simultaneously. Multiple sessions for one person count once. The Provider shall end idle sessions after 30 minutes.",
            }),
            "recurrence": ("Persistent failure remedy", {
                "rolling": "If availability falls below target twice in any three consecutive measured months, the Subscriber may terminate by notice within 30 days after receipt of the second adverse report.",
                "recovery": "After a missed month the Provider shall deliver a recovery plan within five days. If the next measured month also misses target, the Subscriber may terminate by notice within 30 days after receiving that report.",
            }),
        },
        clauses=[
            ("Hosted access", "The Provider shall host and support {platform} (the Service) under Schedule 1, Schedule 2 and Schedule 3. It grants the Subscriber access during the term for internal operations through its personnel and contractors bound by equivalent restrictions. The Subscriber shall secure credentials, promptly revoke departed users and prevent resale or shared accounts. The Provider retains rights in the Service."),
            ("Capacity", "{metric} The Provider shall show current usage and timestamped exceptions in the administration console. It may block new access above the limit without interrupting sessions within it. No charge for extra capacity arises without a signed change recording price, quantity and duration."),
            ("Activation", "The Provider shall make a test tenant available within five days after commencement. The Subscriber shall perform Schedule 1 tests within five days and confirm success or identify failed steps. The Provider shall correct failures within five days and repeat the demonstration. Production and billing start only upon written acceptance. If the repeat demonstration fails, the Subscriber may terminate immediately by notice without charge."),
            ("Subscription price", "The Provider shall invoice GBP {monthly_fee} per calendar month in arrears including setup, support, security, routine upgrades and standard exit. For a partial month multiply this price by active calendar days divided by days in the month, counting activation and final days. The subscription expires without automatic renewal."),
            _invoices("Subscriber", "Provider"),
            ("Continuity and remedies", "The Provider shall meet the availability and support commitments in Schedule 2 and issue automatic credits. Credits reduce any damages for the same loss and do not prevent other remedies. {recurrence} The Provider shall give 60 days' notice of interface changes and preserve existing functions and export compatibility throughout the term."),
            ("Data and supply chain", "The Subscriber retains its records and authorises processing only to operate, secure and return them under Schedule 3. No advertising, model training or independent reuse is permitted. The Provider shall obtain prior written consent for subcontractors with record access, impose equivalent safeguards and remain responsible for performance. Before uploading personal data the parties shall agree written processing terms addressing roles, instructions, transfers and deletion."),
            ("Protective suspension", "The Provider may temporarily restrict affected accounts only to prevent an imminent security incident. It shall give reasons in advance where safe, otherwise immediately afterwards, update the Subscriber every four hours, maintain safe export access and restore service promptly when the risk ends. Suspended minutes count under Schedule 2 unless expressly excluded there."),
            *_protections("Subscriber", "Provider"),
            _EXIT,
            ("Exit", "On expiry or termination ordinary access ends. The Provider shall perform Schedule 3 without an extra fee, refund unused prepaid fees within 15 days and discharge outstanding credits. The Subscriber remains responsible for undisputed accrued charges."),
        ],
        schedules=[
            ("Service specification and tests", "The Service includes a production tenant, isolated test tenant, administrator and read-only roles, inventory import, search and bulk export. The Subscriber shall supply a ten-row fictional inventory file with unique identifiers and two test accounts. The Provider shall demonstrate that import preserves all ten identifiers and quantities, a duplicate identifier is rejected with a reason, a read-only user cannot edit, and exported values reconcile to the source. Both parties shall retain the test log."),
            ("Availability, support and credits", "Each active calendar month is measured in UTC minutes. Exclude only actual maintenance notified seven days ahead up to 120 minutes per month and interruptions proved solely caused by the Subscriber. Divide accessible minutes by remaining minutes and multiply by 100 without rounding. A minute is unavailable if a production login, search or export fails due to the Service, evidenced by minute probes or verified user logs. Count overlapping failures once. If no minutes remain, treat the month as available. Below 99.9% credit {credit_low}% of that month's charge before tax, replaced by {credit_high}% below 99%. Within five days of month end the Provider shall disclose outage logs and calculations, credit the next invoice or pay within 30 days if none remains. The Provider shall monitor a support portal and emergency telephone line continuously, acknowledge production outages within 30 minutes and restore operation within {restore_hours} hours from detection or report, whichever occurs first."),
            ("Safeguards, recovery and export", "Keep records, replicas and support access in {region}. The Provider shall encrypt storage and transit, require multifactor administration, log privileged actions, back up hourly and test restoration quarterly. It shall notify the Subscriber within 12 hours of discovering suspected compromise, contain it and report daily until resolved. For 30 days after exit provide read-only download of UTF-8 CSV records, attachments in original formats and a field map. Within five days after that window erase active copies and certify deletion. Isolate backup copies until overwritten within 60 days after exit. Segregate any copies retained by mandatory law until lawful deletion."),
        ],
        checks=[
            "Replay a 30-day active month with no exclusions and 60 unavailable minutes. Confirm the ordinary credit applies and a second miss triggers the selected test.",
            "Check support access from other countries, processor terms, recovery evidence and permission for all subcontractors before loading customer data.",
            "Compare loss in the first month with the fixed cap, service credits and the cost of switching tenants.",
        ],
        positions=[
            ("Capacity", "Seek concurrent access for shift teams.", "Seek named accounts for predictable capacity.", "Offer named accounts with free reassignment and a usage dashboard in return for a firm baseline.", "Escalate automatic retrospective billing or a block on existing users."),
            ("Repeated outages", "Require an exit after two misses in three months.", "Seek consecutive misses with a recovery plan.", "Accept consecutive misses if severe outages earn a larger cash credit and migration support is included.", "Escalate exclusive credits where an outage stops trading."),
            ("Exit data", "Request a tested export before activation and a full billing cycle for retrieval.", "Limit included work to a standard export.", "Accept standard formats after a successful reconciliation test, with bespoke conversion priced separately.", "Escalate deletion before verified retrieval or restrictions on moving suppliers."),
        ],
        validate=_hosted,
    ),
    "TEC-02": dict(
        title="On-premise software licence and maintenance",
        roles=("Licensee", "Licensor"),
        fields={
            "software": ("Ledger product, version and licensed modules", "Alder Ledger 4.2, core and reconciliation modules"),
            "environment": ("Supported operating system and database", "Ubuntu Server 24.04 LTS with PostgreSQL 16"),
            "territory": ("Permitted installation and recovery territory", "United Kingdom"),
            "instances": ("Production capacity units", 2),
            "trial_days": ("Installation test window in days", 10),
            "licence_fee": ("Fixed licence fee in GBP", 48000),
            "support_fee": ("Total maintenance price for the term in GBP", 9000),
            "cap": ("Each party's single aggregate liability cap in GBP", 120000),
        },
        options={
            "capacity": ("Production capacity unit", {
                "virtual": "Each running virtual machine or bare-metal operating system hosting a production copy counts as one unit. Ignore the underlying hosts of virtual machines. Moving a running machine without duplication does not consume another unit.",
                "physical": "Each physical host running any production copy counts as one unit regardless of the number of virtual machines on it. The Licensee shall restrict scheduling to identified hosts and preserve host assignment logs.",
            }),
            "duration": ("Licence duration", {
                "permanent": "The paid licence continues indefinitely after ordinary expiry of the term or termination of maintenance. The Licensor shall supply a non-expiring offline key upon payment. Use restrictions and verification rights continue while the licence subsists.",
                "fixed": "The licence runs only to the end of the term unless terminated earlier. The Licensor shall give 45 days' warning before scheduled key expiry or, for a shorter remaining period, warn on delivery. Renewal requires a signed extension and replacement key.",
            }),
            "assurance": ("Compliance evidence", {
                "certificate": "Once in each twelve-month period the Licensor may request a signed inventory certified by the Licensee's systems manager within 20 days. Independent verification requires documented evidence of a material discrepancy.",
                "review": "Once in each twelve-month period the Licensor may request independent verification on 20 days' notice. The Licensee shall first supply an anonymised inventory and may satisfy the request by reconciling it with the Licensor.",
            }),
        },
        clauses=[
            ("Grant and reservation", "The Licensor grants a non-exclusive licence to install and run the object code and supplied updates of {software} (the Software) in {territory}, subject to Schedule 1. The Licensee may allow its staff and bound contractors to operate it solely for its internal business. It remains responsible for their acts. The Licensor retains its intellectual property. The Licensee shall not distribute, offer hosted services or reverse engineer the Software except as expressly permitted or protected by mandatory law."),
            ("Capacity and duration", "The production allowance is {instances} units. {capacity} {duration} The Licensee shall inventory deployments and designate a licence administrator. The Licensor may not remotely disable a live installation, collect usage telemetry or require a recurring internet connection."),
            ("Provisioning and acceptance", "Within two days of commencement the Licensor shall deliver the Schedule 2 materials and a key sufficient for testing and use through the payment deadline. The Licensor shall supply replacement keys at no cost before expiry throughout authorised use, including any good-faith fee dispute. The Licensee shall test within {trial_days} days of complete delivery and confirm acceptance or report failed steps with evidence. The Licensor shall correct reported failures without charge within five days. The Licensee shall retest within five days. A repeated failure permits immediate termination by notice and recovery of all prepaid sums. Silence is not acceptance."),
            ("Price and support", "On acceptance the Licensor may invoice GBP {licence_fee} for the licence and GBP {support_fee} for maintenance through the end of the term. These prices include Schedule 3 updates, remote assistance and replacement keys. No new version or renewal price binds the Licensee without signed agreement."),
            _invoices("Licensee", "Licensor"),
            ("Compliance review", "{assurance} Any independent review shall use a mutually appointed confidential professional, during working hours, limited to licence records without access to business data or production systems. Only the count, basis and discrepancies shall be reported. The Licensor pays review costs. The Licensee shall correct confirmed excess within ten days or agree additional capacity and price in writing. No automatic list-price charge arises."),
            ("Operational responsibility", "The Licensee manages its infrastructure, backups, access controls and deployment of fixes. The Licensor warrants conformity with Schedule 2 throughout maintenance and shall remedy defects under Schedule 3. Changes to supported platforms require signed agreement. The Licensor shall provide a component register and applicable third-party notices before installation and identify any additional obligations before each update."),
            ("Secure assistance", "The Licensee shall provide redacted diagnostics. Remote access requires separate permission for each supervised session with named personnel, multifactor login and access logging. No production data may be copied. The Licensor shall revoke access at session end and notify the Licensee within 12 hours of suspected compromise. Processing personal data for the Licensee requires prior written processing terms."),
            *_protections("Licensee", "Licensor"),
            _EXIT,
            ("Licence cessation", "Termination by the Licensor for the Licensee's material breach ends the grant. Otherwise a paid permanent grant survives except to the extent use is prohibited by a rights claim. A fixed grant ends on termination. On loss of use due to an unresolved infringement restriction the Licensor shall refund the affected licence price. Within 15 days after early termination it shall refund maintenance prepaid for unused days pro rata. Refunds shall not duplicate sums already returned."),
            ("Removal and portability", "At the end of licensed use the Licensee shall stop execution, delete live and test copies within 15 days and certify completion. It may retain inaccessible backups only until ordinary overwrite within 90 days. The Licensor shall supply an independent read-only export utility and permit its use for 30 days after cessation to recover records in CSV format, or perform equivalent lawful conversion at its expense if use is restricted."),
        ],
        schedules=[
            ("Deployment exceptions and records", "The allowance excludes one isolated non-production installation for testing, one inactive recovery image and encrypted archival backups. A recovery image may operate instead of a failed production installation and for two documented 24-hour drills each year. During a migration the source and replacement together count once for up to ten consecutive days if only one processes live transactions. The Licensee shall record identifiers, hosts, activation times, replacements and decommissioning dates and retain logs for twelve months."),
            ("Delivery and installation tests", "The Licensor shall provide a signed installer, independently communicated checksum, offline activation key, administrator manual, rollback instructions and test dataset for {environment}. Verify the signature and checksum before installation. On a clean supported system import two ledger entries of GBP 40 and GBP 60, reconcile a GBP 100 receipt, export both entries with distinct identifiers, restore from backup and repeat the export. Pass requires identical values after restoration and no external activation traffic. The parties shall record build, configuration and results."),
            ("Maintenance and security fixes", "The Licensor shall accept tickets continuously via its support portal. For production stoppage or suspected corruption acknowledge within one hour, provide a safe workaround within eight hours and issue a permanent fix within ten days. For other defects acknowledge within two days and deliver a repair within 30 days. For a critical vulnerability disclose mitigations within 24 hours of discovery and supply a tested patch within seven days. Deliver signed packages with release notes, backup steps and rollback checks. Corrective obligations on timely tickets continue after the support term."),
        ],
        checks=[
            "Trace a virtual machine across two hosts during migration and a recovery drill. Check that scheduling records support the chosen metric.",
            "Confirm offline key delivery, third-party licences, export utility functionality and continuing rights if maintenance ends.",
            "Check acceptance timing against deployment dependencies and local rules on permitted software use before imposing restrictions.",
        ],
        positions=[
            ("Virtualisation", "Count running instances only, excluding idle hosts.", "Seek predictable host limits and records.", "Accept named hosts with unlimited guests if migration overlaps and disaster recovery are excluded.", "Escalate fleet-wide counting or compulsory remote telemetry."),
            ("Continuity", "Require continuing use without support renewal.", "Limit the supported version and charge separately for upgrades.", "Trade a paid permanent key for a defined support end date and separately priced major releases.", "Escalate a kill switch or loss of access to historic records."),
            ("Verification", "Offer signed counts with redacted logs.", "Seek independent testing for credible discrepancies.", "Allow a confidential records-only inspection after an unresolved discrepancy.", "Escalate intrusive system access or retroactive charges at an undisclosed price."),
        ],
        validate=_installed,
    ),
    "TEC-03": dict(
        title="Custom software development and handover",
        roles=("Client", "Developer"),
        fields={
            "product": ("Invoice reconciliation project and bespoke output", "Birch invoice reconciliation module and import adapter"),
            "platform": ("Target build and test environment", "Python 3.12 with SQLite 3.45 on Linux x86-64"),
            "inputs": ("Client materials and dependencies", "invoice schema, fictional transaction files and sandbox credentials"),
            "background": ("Developer materials reserved from transfer", "Birch parsing toolkit version 2"),
            "prototype_day": ("Prototype delivery day from commencement, first day is 1", 20),
            "release_day": ("Release delivery day from commencement", 70),
            "project_fee": ("Fixed total project price in GBP", 96000),
            "prototype_fee": ("Included prototype instalment in GBP", 24000),
            "cap": ("Each party's single aggregate liability cap in GBP", 150000),
        },
        options={
            "acceptance": ("Acceptance evidence", {
                "express": "Acceptance requires written confirmation. If the Client misses its review deadline, project leads shall meet within two days to complete the tests. Silence does not transfer acceptance risk.",
                "recorded": "If the Client gives no response within the review period, the Developer may serve a reminder enclosing reproducible evidence of every passed test. Acceptance occurs five days after receipt unless the Client identifies a failed test in that period. Missing materials or failed mandatory security checks prevent deemed acceptance.",
            }),
            "rights": ("Rights in new work", {
                "transfer": "The Developer hereby assigns to the Client all present and future intellectual property rights in each milestone's bespoke work worldwide for their full duration, effective on payment for that milestone. It shall procure matching contributor assignments and execute further documents needed to perfect title.",
                "retain": "The Developer retains the bespoke rights and upon payment for each milestone grants the Client a perpetual worldwide royalty-free non-exclusive licence to copy, run, modify and maintain that work for its business, including through replacement suppliers under confidentiality duties. The Developer may reuse generic elements without Client information or identifying features.",
            }),
            "withdrawal": ("Client cancellation", {
                "milestone": "The Client may discontinue by written notice within five days after prototype acceptance. The prototype instalment remains payable. The Developer shall not start chargeable release work until that period ends. Delays attributable to the Developer do not extend the release deadline.",
                "progress": "The Client may discontinue before final acceptance by ten days' notice and shall pay accepted milestones plus documented work in progress at cost, excluding profit on undelivered work and capped at the remaining project price. The Developer shall stop avoidable expenditure on receipt.",
            }),
        },
        clauses=[
            ("Commission", "The Developer shall design, implement, test and deliver {product} (the Module) with reasonable professional skill and care against Schedule 1, Schedule 2 and Schedule 3. The first day of the term is day 1. The Developer shall manage its staff and obtain prior written approval for subcontracting development. It remains responsible for subcontracted work."),
            ("Dependencies", "The Client shall provide {inputs} by day 5 and nominate a product lead. The Developer shall report missing inputs within two days of identifying an impact, identify the affected tasks and mitigate delay. Only unavoidable critical delay caused by missing inputs extends a milestone day for day. The parties shall record revised dates. No extension beyond the term or extra fee applies without a signed change."),
            ("Governance and scope", "Each party shall name a project lead at commencement. The leads shall review progress, cost, test evidence, dependencies and open defects weekly. A change request must specify revised functions, tests, timing, price, rights and security impact. Pending signed approval the original scope continues. Correcting non-conforming work is included in the price."),
            ("Submission and tests", "For each milestone the Developer shall supply the Schedule 1 package and test evidence. The Client shall run the applicable Schedule 2 tests within seven days of complete delivery and accept or specify failures with reproducible details. {acceptance} Pilot access and testing alone do not constitute acceptance."),
            ("Correction and delay", "The Developer shall correct material failures within five days of rejection at its cost and submit again for a five-day retest. If a mandatory test fails again or delivery is more than 15 days late after permitted relief, the Client may terminate immediately by notice. Minor defects that do not defeat any mandatory test shall be logged and corrected within ten days without delaying acceptance."),
            ("Fixed fee", "The total price is GBP {project_fee}, including tools, approved components and handover. The Developer may invoice GBP {prototype_fee} on prototype acceptance and the balance on release acceptance following delivery of all Schedule 3 materials. Expenses require a signed change. Rework to pass agreed tests cannot increase the price."),
            _invoices("Client", "Developer"),
            ("Bespoke work", "Bespoke work includes new source code, schemas, tests and documentation created specifically for the Module, excluding reserved and approved third-party materials. {rights} Pending payment the Client may build and test each submission. Paid rights survive expiry and termination."),
            ("Reserved technology", "Each party retains its pre-existing materials. The Client licenses its inputs solely for performance. The Developer reserves {background}. For embedded Developer materials it grants, on payment for the relevant work, a perpetual worldwide royalty-free licence to use, copy, adapt and maintain them with that work through personnel and replacement suppliers. Third-party components require prior written approval of their licences, recurring cost and source disclosure conditions."),
            ("Secure development", "The Developer shall use segregated repositories, named multifactor access and independent code review. Use only fictional test data and keep credentials out of source code. No live deployment or processing of personal data is authorised. The Developer shall report suspected compromise within 12 hours of discovery, contain the incident and deliver a written correction plan within two days."),
            ("Defect warranty", "For 90 days after release acceptance the Developer shall correct non-conformity with Schedule 2 at no charge, including latent defects. It shall provide a safe workaround within 24 hours for blocked processing or corrupted results and a permanent repair within ten days of report. These duties survive the term and continue for timely reports until remedied. Hosting and operational uptime are outside scope."),
            *_protections("Client", "Developer"),
            _EXIT,
            ("Discontinuance and handover", "{withdrawal} On expiry or termination the Developer shall deliver accepted work and paid work in progress under Schedule 3 within five days. Rights in paid work in progress follow the bespoke work provision as a separate milestone. The Developer shall return unearned advances within 15 days, revoke access and confirm deletion of Client inputs except as needed for continuing obligations."),
        ],
        schedules=[
            ("Milestones and deliverables", "By day {prototype_day} deliver a tagged prototype with a working invoice importer, validation report, source, test fixtures and setup instructions for {platform}. By day {release_day} deliver the completed reconciliation workflow, duplicate prevention, exception queue, transaction export, migration and rollback scripts, operator guide and the handover package. Include a signed inventory of files and build identifiers with each submission."),
            ("Mandatory acceptance tests", "For the prototype, build from source in a clean target environment, import ten distinct valid invoices and one invalid entry, and verify ten stored records plus a rejection identifying the invalid row. For release repeat the prototype tests, rerun the input without duplicate postings, match a GBP 100 receipt to GBP 40 and GBP 60 invoices, route a GBP 1 discrepancy to the exception queue, export reconciled totals and restore the initial state from backup. Reject hard-coded secrets and unresolved critical vulnerabilities permitting unauthorised access. Retain scripts, expected results and actual logs for each build."),
            ("Repository and transition", "Give the Client read access to a dedicated project repository from day 5. For release or early handover supply the relevant tagged source and history, locked dependencies, reusable build scripts, component versions and licences, configuration schema, test logs and recovery instructions. Deliver keys separately over an authenticated channel and rotate temporary credentials. The Developer shall demonstrate a clean rebuild without its private infrastructure and provide two remote training sessions of two hours each within ten days of release acceptance."),
        ],
        checks=[
            "Rebuild on the actual target platform using only approved components and check contributor assignments, restrictive licences and rights to maintenance tools.",
            "Test the prototype review period, cancellation window and potential rework against the release date and available budget.",
            "Map all production hosting, monitoring and personal data obligations to separate written terms before live use.",
        ],
        positions=[
            ("Acceptance", "Require witnessed builds and written approval.", "Seek a response deadline so invoicing cannot stall.", "Offer deemed acceptance only after complete test evidence, a reminder and an opportunity to identify defects.", "Escalate acceptance by silence where code cannot be reproduced or security tests fail."),
            ("Ownership", "Seek ownership of bespoke code and replacement supplier rights.", "Reserve reusable libraries and know-how.", "Pay by milestone for bespoke title while licensing identified dependencies with modification rights.", "Escalate undisclosed licence costs, absent contributor releases or build tools locked to the Developer."),
            ("Early exit", "Keep usable paid source and avoid unearned fees.", "Recover documented committed engineering cost.", "Allow a milestone break before release work starts or pay evidenced progress against delivery of the repository.", "Escalate lost-profit cancellation fees or inability to use a paid prototype independently."),
        ],
        validate=_development,
    ),
}
