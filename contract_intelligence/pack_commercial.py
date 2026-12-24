"""Original fictional commercial terms for supervised drafting. All sums in GBP."""

from datetime import date


def _window(a, key, lead, tail):
    start, milestone, end = (date.fromisoformat(a[k]) for k in ("start_date", key, "end_date"))
    if (milestone - start).days < lead or (end - milestone).days < tail:
        return [f"Allow at least {lead} calendar days before {key} and {tail} after it within the term."]
    return []


def _services(a):
    return _window(a, "delivery_date", 14, 45)


def _goods(a):
    errors = _window(a, "delivery_date", 7, 30)
    if a["quantity"] * a["unit_price"] != a["total_price"]:
        errors.append("The goods total must equal the unit price multiplied by the quantity.")
    return errors


def _outsourcing(a):
    errors = _window(a, "transition_date", 30, 90)
    if date.fromisoformat(a["transition_date"]).day != 1:
        errors.append("Use the first day of a month for the planned transfer and billing baseline.")
    if a["volume"] < a["test_batch"]:
        errors.append("The trial batch must fit within one month's included capacity.")
    return errors


_CONFIDENCE = (
    "Confidential information",
    "Each party shall protect information received in confidence or reasonably understood to be "
    "confidential, use it only for this Agreement and share it only with personnel and advisers bound "
    "to equivalent confidence who need it for that purpose. This duty excludes information independently "
    "developed, lawfully obtained without restriction or public without breach. A party compelled to "
    "disclose shall give advance notice where permitted and disclose only what is required. Each party "
    "shall report unauthorised disclosure promptly and help contain it. On completion of handover each "
    "shall return or erase the other's information except for legally required records and material "
    "needed to exercise continuing rights. These restrictions continue for five years after the term "
    "and for trade secrets while they remain secret.",
)

_DELAY = (
    "Exceptional disruption",
    "A party prevented from performing by an event outside its reasonable control shall promptly "
    "report the affected duties, evidence, duration and mitigation plan and update the other weekly. "
    "Time is extended only to the extent unavoidable despite reasonable precautions and mitigation. "
    "This does not excuse accrued payments, protection of information or agreed continuity measures. "
    "Staff shortages, increased costs and a subcontractor's failure without such an event do not qualify. "
    "After 30 consecutive days of material prevention either party may end the affected work by written "
    "notice. The handover, payment and refund rules on termination then apply.",
)

_CAP = (
    "Liability and recovery",
    "Neither party limits liability for fraud, death or personal injury caused by negligence or anything "
    "that cannot lawfully be limited. The price properly payable and repayment of unearned sums remain "
    "due in full. Subject to those exceptions, each party's total liability arising out of or in connection "
    "with this Agreement on all grounds combined, including indemnities, is limited to GBP {cap} across "
    "the entire term and surviving duties together. No separate limit arises on a new claim or extension. "
    "Each party shall take reasonable steps to reduce its loss. Amounts recovered for one loss reduce "
    "any further recovery for that same loss.",
)

_INVOICE = (
    "Invoices and disputes",
    "Prices exclude applicable VAT, payable against a valid tax invoice. The paying party shall pay "
    "undisputed sums in GBP within {payment_days} calendar days after receiving an invoice identifying "
    "this Agreement, the work or items billed, the charging calculation and supporting records. It shall "
    "explain disputed items promptly in writing. The parties shall reconcile records within ten days "
    "of that notice and refer unresolved items to their finance leads. Any balance agreed or determined "
    "is payable by the later of the original deadline and ten days after resolution. No party may stop "
    "performance solely because of a genuine disputed amount.",
)

_FIELDS = {
    "payment_days": ("Calendar days to pay a supported invoice", 30),
    "cap": ("Aggregate liability limit for each party in GBP", 250000),
}

_CHECKS = [
    "Verify signing authority, addresses, dispute forum, applicable mandatory rules and any cross-border steps.",
    "Model aggregate exposure against uninsured losses and repeated claims. Check exclusions and limits with counsel.",
    "Confirm currency, VAT treatment, bank verification controls and the practical payment cycle.",
]

_MSA = dict(
    title="Master services agreement",
    roles=("Customer", "Supplier"),
    fields={
        **_FIELDS,
        "scope": ("First order services", "review of the warehouse replenishment process"),
        "output": ("First order deliverable", "an editable process map and exception register"),
        "inputs": ("Inputs supplied by the Customer", "an anonymised inventory export and current workflow diagrams"),
        "test": ("Measurable acceptance test", "each of 40 test movements traces to its source and a named control"),
        "delivery_date": ("First order submission date", "2027-04-30"),
        "fee": ("First order fixed price in GBP", 48000),
        "cover": ("Minimum professional indemnity cover in GBP", 500000),
    },
    options={
        "acceptance": ("Effect of silence after testing", {
            "express": "Only written confirmation constitutes acceptance. After the review window the "
                       "Supplier may require the project leads to repeat the test together within five "
                       "days and refer any unresolved result to the parties' directors.",
            "reminder": "If no response arrives by the deadline the Supplier may send a reminder naming "
                        "the submission and the consequence of silence. Acceptance follows five days "
                        "after receipt unless the Customer gives a reasoned rejection within that period.",
        }),
        "rights": ("Rights in bespoke output after payment", {
            "assignment": "On full payment for the relevant order the Supplier assigns to the Customer "
                          "all transferable intellectual property rights in material created specifically "
                          "for that order, excluding existing tools. It shall procure contributor assignments "
                          "and execute further documents reasonably needed to complete the transfer.",
            "licence": "The Supplier owns material created for the order. On full payment it grants the "
                       "Customer a perpetual, irrevocable, worldwide, royalty-free, non-exclusive licence "
                       "to copy, adapt and use that material internally and to authorise contractors to "
                       "do so for the Customer.",
        }),
        "cancellation": ("Cancellation of a live order without breach", {
            "costs": "The Customer may cancel an order on 20 days' written notice. It shall also reimburse "
                     "evidenced, unavoidable external commitments approved in advance for that order, less "
                     "savings. Total payments for that order shall not exceed its agreed price.",
            "firm": "Neither party may cancel an order for convenience. The parties may agree an early "
                    "release in a signed instrument settling work in progress and third-party commitments.",
        }),
    },
    clauses=[
        ("Orders and priority",
         "An order is a commitment to buy and provide specified services under this Agreement. Schedule 1 "
         "is the first order. Neither party undertakes a minimum volume beyond signed orders. Each further "
         "order must be signed by both parties, follow Schedule 2 and finish within the term. The main "
         "terms prevail over each order unless the parties sign a variation expressly naming the provision "
         "and order affected. Purchase orders and portal terms are administrative only."),
        ("Delivery and dependencies",
         "The Supplier shall perform each order with reasonable skill and care using suitably trained "
         "staff and deliver the agreed output by the stated date. The Customer shall provide the specified "
         "inputs and secure access on time. Within three days of identifying a missing dependency the "
         "Supplier shall explain its impact, alternative work and mitigation. Only demonstrated unavoidable "
         "critical delay extends delivery, without additional fees. Any extension beyond the term requires "
         "a signed variation."),
        ("Changes and project control",
         "Either project lead may request a change. Within five days the Supplier shall give a priced "
         "assessment of staffing, dates, testing, rights and risks. No change applies until both parties "
         "sign it. The Supplier shall continue unaffected work on the agreed basis. Meeting minutes, "
         "forecasts and technical directions do not change scope or price."),
        ("Testing and correction",
         "On complete submission with test evidence the Customer has ten calendar days to confirm "
         "acceptance or identify material failures against the order test in writing. {acceptance} "
         "The Supplier shall correct a valid rejection at its own expense within ten days and resubmit "
         "for the same review. After a second material failure the Customer may terminate that order "
         "by notice and obtain a refund for rejected work. Acceptance preserves claims for hidden defects."),
        ("Service warranty and performance",
         "For 60 days after acceptance the Supplier shall correct any reported departure from the order "
         "specification at its cost within ten days of notice. Schedule 2 governs response and escalation. "
         "These remedies supplement other rights. No recurring service or availability commitment arises "
         "without a signed order specifying it."),
        ("Fees and expenses",
         "The Supplier may invoice the fixed order fee on acceptance. It shall bear all ordinary expenses "
         "and may invoice exceptional expenditure at cost only against receipts and advance written "
         "Customer approval specifying a ceiling. No indexation or cross-order minimum applies."),
        _INVOICE,
        ("Personnel, records and continuity",
         "The Supplier shall obtain the Customer's prior written consent before delegating material work, "
         "bind delegates to equivalent protections and remain responsible for them. It shall maintain "
         "replacement staff and daily recoverable copies of current work. For two years after each order "
         "it shall keep test and billing records and allow the Customer to inspect relevant extracts on "
         "ten days' notice while protecting other customers' information."),
        ("Materials and licences",
         "Each party retains its existing materials and authorises the other to use them to perform the "
         "order. The Customer may test submissions pending payment. {rights} For embedded Supplier tools "
         "the Supplier grants on payment a perpetual worldwide royalty-free licence to use, copy and "
         "adapt them as part of the output, including through replacement contractors. Third-party "
         "restrictions require written Customer consent before inclusion."),
        ("Third-party claims",
         "The Supplier shall indemnify the Customer against final damages, approved settlements and "
         "reasonable defence costs on a third-party claim that authorised use of supplied output infringes "
         "intellectual property rights, except to the extent caused by Customer materials or unauthorised "
         "changes. The Customer shall promptly report the claim and assist at the Supplier's expense. "
         "The Supplier controls the defence but needs written consent for admissions or obligations "
         "affecting the Customer. It shall procure continued use or replace the affected output with an "
         "equivalent, failing which the Customer may return it for a refund and end the affected order."),
        _CONFIDENCE,
        ("Access and data",
         "The parties shall use the access controls in Schedule 2. The Customer shall remove personal "
         "data from project inputs. Neither party may introduce personal data for processing on the "
         "other's behalf until both have signed appropriate instructions, safeguards and transfer terms."),
        ("Insurance",
         "The Supplier shall maintain professional indemnity insurance of at least GBP {cover} in each "
         "policy year during performance and for two years afterwards, providing renewal evidence on "
         "request and notifying the Customer promptly of a material reduction. Cover does not increase "
         "or replace contractual liability."),
        _CAP,
        _DELAY,
        ("Default and cancellation",
         "Either party may end an affected order by notice for a material breach that cannot be remedied "
         "or remains uncured 15 days after written particulars. If the breach substantially defeats the "
         "whole relationship it may instead end this Agreement and all live orders. {cancellation}"),
        ("Close-out",
         "At expiry or termination the Supplier shall stop affected work, transfer current files and a "
         "completion log within five days and refund unearned advances within 15 days. The Customer owes "
         "accepted fees and a proportionate price for conforming unfinished work it elects to retain, "
         "assessed against the order tests. Payment for retained work activates the agreed rights in it. "
         "Accrued claims, close-out, billing, testing of submitted work, warranty, records, confidentiality, "
         "continuing rights, third-party claims, insurance, liability and dispute terms survive as needed."),
    ],
    schedules=[
        ("First order and acceptance record",
         "Order 001 begins on {start_date}. The Supplier shall undertake {scope} and submit {output} by "
         "{delivery_date} through the Customer's restricted project folder. The Customer shall provide "
         "{inputs} in that folder within five days of commencement. The acceptance test is that {test}. "
         "The Supplier shall attach a version identifier, test results and a list of exceptions. The "
         "Customer shall record the version tested, result and evidence of each failure. The fixed fee "
         "is GBP {fee}. The Customer's operations head and Supplier's delivery head are project leads."),
        ("Order controls and support",
         "Each subsequent order shall identify its number, leads, start and delivery dates, scope, inputs "
         "and owners, output format, objective tests, exceptions and fee. For recurring services it shall "
         "also state measurement periods, exclusions, credit calculation and repeated failure remedies. "
         "Leads shall review progress weekly and record blockers and target dates. The Supplier shall "
         "acknowledge a reported defect within one day, propose containment within two and escalate any "
         "missed deadline to both directors that day. Both parties shall use individual accounts, "
         "multi-factor authentication and encryption in transit and at rest, remove access on departure "
         "and alert the other within 12 hours of discovering a compromise affecting the project. "
         "Operational alerts and test results shall use the restricted project folder with direct alerts "
         "to both leads. A reminder triggering acceptance must follow the formal notices procedure."),
    ],
    checks=[*_CHECKS,
            "Run two overlapping orders through the single cap. Confirm order priority and test evidence before billing.",
            "Check contributor rights, embedded tools, assignment formalities and run-off cover.",
            "Price the cost of early cancellation and confirm who can sign changes or receive reminders."],
    positions=[
        ("Testing", "Require a signed test record to prevent inadvertent payment.",
         "Seek an end date for review so invoices cannot be delayed indefinitely.",
         "Allow silence only after a second notice with complete evidence and preserve latent claims.",
         "Refer to operations if ten days cannot accommodate integration tests."),
        ("Output rights", "Own bespoke outputs to move suppliers without rebuilding.",
         "Keep reusable tools and know-how outside the transfer.",
         "Transfer paid bespoke work and license embedded tools for maintenance by a successor.",
         "Escalate if third-party restrictions prevent modification or handover."),
        ("Order exposure", "Seek separate limits for concurrent critical orders.",
         "Keep one aggregate limit so adding an order does not multiply risk.",
         "Reprice and reset the limit by express variation as committed fees increase.",
         "Require finance approval if one incident could exhaust cover for other orders."),
    ],
    validate=_services,
)

_GOODS = dict(
    title="Supply of goods",
    roles=("Buyer", "Seller"),
    fields={
        **_FIELDS,
        "goods": ("Goods description", "stainless steel isolation valves, model IV40"),
        "specification": ("Technical requirements", "40 mm bore, 316 steel body and tagged serial number"),
        "quantity": ("Number of units", 500),
        "unit_price": ("Price per unit in GBP", 90),
        "total_price": ("Total contract price in GBP", 45000),
        "place": ("Unloading point", "Bay 4, Example Works, Fiction Quay"),
        "delivery_date": ("Required delivery date", "2027-05-20"),
        "quality_test": ("Batch release test", "no visible leakage during a ten-minute water test at six bar"),
        "warranty_months": ("Warranty period in months", 18),
    },
    options={
        "title_rule": ("Transfer of ownership", {
            "handover": "Ownership passes with risk. The Buyer may use or resell conforming units from "
                        "that point without waiting for the invoice to fall due.",
            "paid": "Ownership of each unit passes on payment of its full price. Until then the Buyer "
                    "shall segregate and mark it as the Seller's, insure it from handover and refrain from "
                    "sale or installation. Inspection and testing remain permitted. Payments apply first "
                    "to the serial numbers the Buyer identifies, otherwise in ascending serial order.",
        }),
        "delay_remedy": ("Consequences of unexcused late delivery", {
            "cover": "If delivery is overdue the Buyer may cancel undelivered units immediately by "
                     "notice and recover reasonable documented extra cost of equivalent replacement "
                     "units after giving credit for purchase costs saved.",
            "expedite": "The Seller has five days after the deadline to complete delivery by expedited "
                        "transport at its cost. The Buyer may then cancel any outstanding balance by "
                        "notice. That allowance does not extend the agreed date for measuring loss.",
        }),
        "inspection_rule": ("Inspection release", {
            "testing": "The Buyer shall repeat the Schedule 2 test on every unit within ten days of handover.",
            "sample": "Within ten days of handover the Buyer shall repeat the Schedule 2 test on every "
                      "tenth unit by serial number and at least one unit per batch. A failure requires "
                      "the Seller to screen that entire batch within five further days at its cost.",
        }),
    },
    clauses=[
        ("Purchase commitment",
         "The Seller shall supply and the Buyer shall purchase the goods in Schedule 1. No excess, "
         "substitution, split delivery or early shipment is permitted without the Buyer's written consent. "
         "Forecasts are for planning only. Any purchase order, acknowledgement or delivery note records "
         "administrative details only and cannot alter price, quantity or conditions."),
        ("Manufacture and release",
         "The Seller shall supply new, unused goods that match Schedule 1 and pass Schedule 2. It shall "
         "retain material and test records for the warranty period plus two years and provide copies on "
         "request. It shall obtain written Buyer consent before changing the production site, material "
         "or design or subcontracting manufacture and remains responsible for its supply chain."),
        ("Delivery",
         "The Seller shall arrange, pay for and insure carriage and unloading at the agreed point. "
         "The Buyer shall provide safe vehicle access and receiving staff for the agreed slot. The "
         "Seller shall report threatened delay promptly with a recovery plan. Demonstrated delay caused "
         "by unavailable Buyer access extends the deadline only for the unavoidable period of obstruction. "
         "{delay_remedy} The Seller shall refund sums for cancelled units within ten days of cancellation."),
        ("Risk and title",
         "Risk passes on completed unloading and signed confirmation of count at the Schedule 1 point. "
         "The Buyer shall promptly sign for quantities actually received, noting visible damage. The "
         "Seller warrants clear title free of security interests on transfer. {title_rule} On rightful "
         "rejection risk returns to the Seller and ownership revests in it on refund or replacement. "
         "The Buyer shall take reasonable care of rejected units pending collection."),
        ("Inspection and discrepancies",
         "{inspection_rule} The Buyer shall promptly report shortages, damage or failed tests with "
         "serial numbers and available evidence. A delivery signature confirms receipt only. Conforming "
         "units are accepted on written confirmation or expiry of the inspection window without objection, "
         "whichever occurs first. A batch referred for screening remains open until the screening report "
         "is supplied. Neither inspection nor acceptance releases liability for latent defects."),
        ("Warranty and remedies",
         "The Seller warrants each unit against defects in materials and workmanship for {warranty_months} "
         "months from handover. For a reported non-conformity on delivery or defect within warranty it "
         "shall collect affected units and deliver tested replacements at its cost within ten days of "
         "notice. It shall make good a shortage within the same period. If a remedy fails or is late the "
         "Buyer may cancel affected units and recover the price within ten days. A replacement carries "
         "a fresh warranty. Damage caused solely by misuse contrary to the supplied instructions is excluded."),
        ("Safety response",
         "A party learning of a possible safety defect shall alert the other immediately, isolate "
         "accessible stock and preserve test evidence. The parties shall follow Schedule 2 without "
         "delaying required reports. The Seller shall reimburse reasonable documented containment, "
         "notification and retrieval costs to the extent caused by its breach."),
        ("Price and payment trigger",
         "The Schedule 1 price includes packing, transport, unloading, testing, certificates and disposal "
         "of transit packing. The Seller may invoice once per accepted unit on acceptance, listing serial "
         "numbers and deducting credits. A replacement of an invoiced unit attracts no second charge."),
        _INVOICE,
        ("Drawings, instructions and tooling",
         "Each party retains its designs. The Seller may use Buyer drawings solely to perform this "
         "Agreement. It shall identify, safeguard and return Buyer tooling on demand. The Seller grants "
         "the Buyer and downstream users a perpetual royalty-free worldwide right to copy and translate "
         "supplied manuals for installation, safe operation, repair and resale of the goods."),
        _CONFIDENCE,
        ("Product insurance",
         "The Seller shall keep product liability cover at least equal to the aggregate contractual "
         "limit during supply and warranty, provide evidence on request and report cancellation promptly. "
         "That insurance does not limit the Seller's duties."),
        _CAP,
        _DELAY,
        ("Termination and stock reconciliation",
         "Either party may terminate by notice for material breach incapable of remedy or uncured ten "
         "days after written demand. On expiry or termination unperformed supply ends, the Buyer shall "
         "pay for conforming units retained and the Seller shall return other advances within ten days. "
         "The parties shall reconcile serial numbers, title and unpaid invoices and return tooling within "
         "five days. Inspection, title, payment, defects, safety, insurance, records, continuing rights, "
         "confidentiality, accrued claims, limits and dispute terms continue for their stated purposes."),
    ],
    schedules=[
        ("Order and delivery sheet",
         "The goods are {goods}. Required features include {specification}. The binding quantity is "
         "{quantity} units at GBP {unit_price} each, totalling GBP {total_price}. Delivery is due at "
         "{place} on {delivery_date}, between 09.00 and 15.00 local time. The Seller shall send a vehicle "
         "reference and arrival slot two days in advance and provide a packing list showing batch, "
         "quantity, serials and weights together with handling instructions and the release record."),
        ("Inspection, traceability and withdrawal",
         "Before shipment the Seller shall test each unit against this requirement — {quality_test}. "
         "It shall record the operator, equipment calibration, date, result and serial number and withhold "
         "failed units. The Buyer shall link serials to onward destinations for the warranty period. On a "
         "safety alert the Seller shall identify affected batches within 24 hours and issue daily containment "
         "updates. The Buyer shall trace destinations and support retrieval. Both shall retain samples "
         "and record remedial actions. Quarantined stock requires written safety release from both parties "
         "before reuse, subject to any applicable restrictions. Safety alerts shall be given immediately "
         "by telephone to the other party’s receiving or dispatch team and confirmed in writing that day."),
    ],
    checks=[*_CHECKS,
            "Check delivery access, transit cover, customs responsibilities and product safety duties.",
            "Check whether retention of title is effective locally and compatible with onward use before payment.",
            "Confirm lot sizes, test tolerances, replacement stock and the cost of removing installed units."],
    positions=[
        ("Title", "Take clear title at unloading for immediate installation.",
         "Reserve ownership until paid to reduce credit risk.",
         "Exchange early title for credit support or staged payments against identified batches.",
         "Escalate if production consumes goods before title passes."),
        ("Late delivery", "Keep an immediate cover right if a missed slot stops production.",
         "Seek a short recovery window to avoid expensive duplicate orders.",
         "Permit expedited cure only while buffer stock is available and agree a final cut-off.",
         "Obtain operations approval where a missed window closes the receiving site."),
        ("Inspection", "Keep batch rejection and latent defect rights.",
         "Use representative tests and identify individual defective units before rejection.",
         "Share serial records for sample testing and require full screening after one failure.",
         "Escalate any safety risk before agreeing sampling or release."),
    ],
    validate=_goods,
)

_OUTSOURCING = dict(
    title="Outsourcing",
    roles=("Customer", "Provider"),
    fields={
        **_FIELDS,
        "function": ("Outsourced function", "matching supplier invoice lines to purchase orders"),
        "unit": ("One processing unit", "one invoice line with a unique reference"),
        "result": ("Required output per unit", "a match record or a discrepancy code with source references"),
        "location": ("Permitted operating site", "Fictional Operations Centre, Example Quay"),
        "transition_date": ("Planned transfer on the first day of a month", "2027-04-01"),
        "test_batch": ("Number of units in each trial", 100),
        "volume": ("Included units per month", 15000),
        "base_fee": ("Monthly service fee in GBP", 18500),
        "extra_fee": ("Additional authorised unit in GBP", 2),
        "exit_rate": ("Additional transition support per hour in GBP", 90),
    },
    options={
        "capacity": ("Treatment of excess volume", {
            "reserve": "The Provider shall reserve additional monthly capacity equal to ten per cent "
                       "of the included volume, rounded up. The Customer may call on that capacity by "
                       "written instruction at the additional unit rate. Further work requires a signed change.",
            "approval": "Before exceeding included capacity the Provider shall quote the extra volume "
                        "at the additional unit rate and confirm achievable dates. Only a signed change "
                        "authorises excess work and commits additional capacity.",
        }),
        "intervention": ("Control during serious operational failure", {
            "step_in": "If a critical interruption continues beyond eight hours the Customer may by "
                       "written direction take temporary control of the affected queue itself or through "
                       "a confidential replacement operator. The Provider shall give safe segregated "
                       "access, records and assistance. Control returns after a successful recovery test "
                       "witnessed by both parties. No base fee accrues for full days of complete takeover.",
            "recovery": "If a critical interruption continues beyond eight hours the Provider shall place "
                        "a senior recovery lead under direct reporting to the Customer, provide a live "
                        "queue copy every two hours and fund parallel processing at the approved site. "
                        "The Customer may reroute new work pending a successful joint recovery test.",
        }),
        "early_exit": ("Planned early exit", {
            "notice": "The Customer may end the service without cause on 90 days' written notice. "
                      "It shall reimburse unavoidable, evidenced third-party cancellation charges previously "
                      "approved by it, net of savings and capped at one monthly base fee.",
            "committed": "The Customer commits to the fixed term subject to the express termination "
                         "rights in this Agreement. A reduction in demand does not itself reduce the base fee.",
        }),
    },
    clauses=[
        ("Delegated activity and retained decisions",
         "The Provider shall operate the function described in Schedule 1 with reasonable skill and "
         "care from successful transfer until the end of the service. The Customer retains its policies, "
         "financial decisions, complaints decisions and dealings with third parties. The Provider shall "
         "not commit funds, change source records, bind the Customer or resolve policy exceptions. It "
         "shall refer exceptions to the Customer with the underlying evidence."),
        ("Mobilisation and transfer",
         "The Provider shall complete the trials in Schedule 2 at its expense. The Customer shall provide "
         "representative records, a decision table and expected results within ten days after commencement. "
         "Until both leads sign the readiness record the Customer remains responsible for live work. "
         "The Provider shall repeat a failed trial within seven days at its cost. If transfer has not "
         "occurred within 21 days after the planned date either party, unless responsible for the delay, "
         "may terminate by notice. No service fee accrues before transfer."),
        ("Customer inputs and queue integrity",
         "The Customer shall submit complete units through the agreed secure queue and answer queries "
         "within one day. The Provider shall log receipt, identify incomplete records within four hours "
         "and preserve original timestamps. Delay relief applies only for the documented period a missing "
         "input necessarily prevents processing. Both parties shall reconcile opening, received, completed "
         "and outstanding units daily. An unexplained difference requires immediate investigation."),
        ("Demand and change",
         "The Customer shall supply a rolling three-month forecast each month. Forecasts do not commit "
         "volume. {capacity} The Provider shall alert the Customer at 80 per cent utilisation and return "
         "unaccepted excess units securely that day. A change of workflow, site, systems or fees requires "
         "a signed assessment of resources, continuity, security, testing and implementation dates."),
        ("People and assets",
         "Each party shall manage and pay its staff. Before transfer and again before exit the parties "
         "shall assess affected roles, consult specialist advisers and agree any required personnel "
         "arrangements before moving work. They shall exchange only necessary information securely. "
         "The Provider shall train a deputy for each critical role, record asset custody and restrict "
         "Customer equipment to this service. Neither party may represent that a staff transfer is assured."),
        ("Subcontracting and location",
         "The Provider shall work only at {location}. No subcontractor or alternative site may be used "
         "without written Customer consent and agreed access, assurance and exit rights. The Provider "
         "shall impose equivalent duties on each approved delegate and remains responsible for its acts "
         "and omissions. It shall maintain a current register of delegates and dependencies."),
        ("Fees and volumes",
         "The Provider shall invoice monthly in arrears for GBP {base_fee} including {volume} units per "
         "calendar month plus GBP {extra_fee} for each authorised excess unit completed. It shall prorate "
         "the base fee for partial months by active calendar days divided by days in the month. The full "
         "volume allowance remains available for each partial month. Corrections, retries, duplicates "
         "and rejected inputs are never billable units. Invoices shall include the queue reconciliation, "
         "approved excess instructions and Schedule 3 credits."),
        _INVOICE,
        ("Performance and remedies",
         "The Provider shall meet Schedule 3 and apply credits automatically against the next invoice "
         "or refund them within 15 days if no invoice remains. Credits reduce price and do not bar "
         "other remedies, subject to no double recovery. After any miss the Provider shall submit a "
         "root cause report and corrective plan within five days. A miss in any three months in a "
         "rolling six-month period permits the Customer to terminate by notice."),
        ("Continuity and intervention",
         "A critical interruption occurs when the live queue cannot receive or process units. The "
         "Provider shall alert the Customer within one hour of onset, invoke Schedule 4 and report hourly "
         "until restoration. {intervention} Neither route changes control of the Customer's retained "
         "decisions. The Customer may terminate on notice if the interruption persists for 48 hours."),
        ("Data and security",
         "The Customer controls its records and grants access solely to operate the service. No production "
         "processing may start until the parties document data classes, permitted use, retention, locations "
         "and access. Where personal data is involved they shall first sign processing and transfer "
         "terms covering instructions, assistance, incidents, audit and deletion. The Provider shall "
         "apply Schedule 4 and shall not reuse records for profiling or training."),
        _CONFIDENCE,
        ("Intellectual property and portability",
         "Each party retains its pre-existing tools. The Provider grants the Customer a perpetual, "
         "worldwide, royalty-free licence to copy, adapt and use outputs, service procedures, mappings "
         "and instructions for its business, including through replacement providers. It shall secure "
         "equivalent permissions for embedded materials and disclose any separate system licences "
         "required before transfer. No right to operate shared Provider infrastructure passes on exit."),
        ("Governance and assurance",
         "Operational leads shall meet weekly to reconcile exceptions. Directors shall review monthly "
         "trends, risks and changes. The Provider shall keep billing, performance and control records "
         "for three years after exit and permit the Customer and its confidential auditors to inspect "
         "them on five days' notice or promptly following a serious incident. It shall support required "
         "supervisory access and remedy substantiated control failures at its cost."),
        ("Insurance",
         "The Provider shall maintain professional and cyber cover each of at least GBP {cap} during "
         "the term and handover, evidence renewal annually and report any material reduction promptly. "
         "The limits of insurance do not determine liability."),
        _CAP,
        _DELAY,
        ("Ending the service",
         "Either party may terminate for a material breach incapable of cure or continuing 15 days "
         "after written demand to remedy it. {early_exit} On expiry or termination the Customer shall pay "
         "earned fees and the Provider shall refund unused advances within ten days and complete Schedule "
         "4. Accrued rights, settlement, records, confidentiality, safeguards, continuing licences, "
         "handover, liability and dispute terms survive to give them effect."),
    ],
    schedules=[
        ("Operating boundary",
         "The outsourced activity is {function}. A unit means {unit}. The Provider shall return {result} "
         "for each complete unit, together with its receipt and completion times in UTC. It shall check "
         "each unit against the current signed decision table. A missing rule requires a recorded "
         "exception. The Customer alone may issue a revised table after a joint test and signed change. "
         "Processing runs every calendar day. The Customer's operations director and the Provider's "
         "service director are the operational leads. Operational alerts and emergency directions shall "
         "go directly to the leads by telephone and be logged in the secure queue or, if unavailable, "
         "confirmed by encrypted email. Termination still requires formal notice."),
        ("Readiness and rollback",
         "Planned transfer is {transition_date}. At least seven days beforehand the leads shall run "
         "two parallel trials of {test_batch} synthetic units each, including duplicates and exceptions. "
         "Every result must match the expected result, queue totals must reconcile and the recovery "
         "test must meet Schedule 4. The leads shall sign and date the test record once these conditions "
         "and the people, access and data requirements are met. Transfer occurs on the later of the "
         "planned date and signature by both leads. On failure the Customer keeps its existing route "
         "and the Provider restores the test environment and documents corrective action."),
        ("Measures and credits",
         "For each UTC calendar month count accepted units whose 24-hour processing deadline falls in "
         "that month after any evidenced input delay. The Provider shall complete at least 98 per cent "
         "on time and return correct first results for at least 99 per cent of that same population. "
         "Missing results count as failures on both measures. An empty population earns no credit. "
         "Use exact ratios without rounding and the signed decision table at receipt. Each missed "
         "measure earns five per cent of that month's base fee after proration, together capped at ten "
         "per cent. The Provider shall supply unit-level results and exclusions within five days of "
         "month end and correct errors on the next statement."),
        ("Resilience, protection and exit",
         "The Provider shall require individual accounts, multi-factor authentication, encryption in "
         "transit and at rest and quarterly access reviews. It shall isolate security incidents, preserve "
         "logs and notify the Customer within four hours of discovery, updating daily. It shall replicate "
         "queues every 15 minutes and test restoration quarterly with a four-hour recovery target and "
         "maximum 15 minutes of data loss. At exit it shall deliver an encrypted CSV export, field map, "
         "open work register, procedures and asset list within two days, reconcile totals with the "
         "successor and return equipment within five days. It shall provide 20 included handover hours "
         "over the following 30 days and further hours only on written request at GBP {exit_rate} each. "
         "After verified transfer it shall revoke access, erase residual copies within 30 days and "
         "certify completion, except protected audit or legally required records."),
    ],
    checks=[*_CHECKS,
            "Confirm workforce transfer, consultation, data processing, supervisory access and offshore restrictions before mobilisation.",
            "Run backlog, failed trial and sustained outage simulations. Price dual operation and verify fallback access.",
            "Check credit interactions with step-in, aggregate recovery, handover resources and successor licences."],
    positions=[
        ("Transfer", "Keep the incumbent until two error-free trials and tested recovery.",
         "Require dated inputs and a long-stop to avoid indefinite unpaid mobilisation.",
         "Share expected results early and agree a retest window with a delay exit for a party that did not cause the delay.",
         "Escalate if an incumbent commitment expires before rollback is possible."),
        ("Demand", "Reserve surge capacity at an agreed rate without a minimum excess commitment.",
         "Require a forecast and prior approval before funding extra shifts.",
         "Cap reserved capacity and sign a revised timetable above it.",
         "Seek finance approval if seasonal peaks exceed the agreed band."),
        ("Intervention", "Take control quickly to preserve critical operations.",
         "Protect shared systems and customer segregation during recovery.",
         "Limit intervention to the affected queue and return control after a witnessed recovery test.",
         "Escalate where a third party would need privileged access or restricted records."),
        ("Exit", "Secure reusable instructions and a reconciled export before access ends.",
         "Limit unpaid migration time and protect shared platform rights.",
         "Include a fixed handover allowance and quote extra hours against a signed scope.",
         "Refer any inability to migrate open cases to the continuity lead."),
    ],
    validate=_outsourcing,
)

SPECS = {"COM-01": _MSA, "COM-02": _GOODS, "COM-13": _OUTSOURCING}
