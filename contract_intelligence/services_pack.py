"""Assemble the fictional M01 services exercise. No legal or execution assessment."""
from __future__ import annotations

from datetime import date
import re
from typing import Any

_FIELDS = {"customer", "supplier", "start_date", "monthly_fee_gbp", "term_months"}


def _party(value: Any) -> str:
    if (not isinstance(value, str) or not 1 <= len(value) <= 120
            or not value[0].isalnum() or value.endswith(" ")
            or not all(c.isalnum() or c in " .,'’&-" for c in value)
            or not any(c.isalpha() for c in value)):
        raise ValueError("Expected a short single-line party name")
    return value


def assemble_pack(answers: dict[str, Any]) -> dict[str, str]:
    """Return ten interdependent plain-text working drafts using fictional M01 terms."""
    if not isinstance(answers, dict) or set(answers) != _FIELDS:
        raise ValueError("Supply customer, supplier, start_date, monthly_fee_gbp and term_months only")
    customer = _party(answers["customer"])
    supplier = _party(answers["supplier"])
    if customer.casefold().split() == supplier.casefold().split():
        raise ValueError("The parties must be distinct")
    start = answers["start_date"]
    if not isinstance(start, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", start):
        raise ValueError("Use YYYY-MM-DD for start_date")
    date.fromisoformat(start)
    fee, months = answers["monthly_fee_gbp"], answers["term_months"]
    if type(fee) is not int or not 1 <= fee <= 1_000_000_000:
        raise ValueError("Specify a positive whole GBP fee up to 1,000,000,000")
    if type(months) is not int or not 1 <= months <= 120:
        raise ValueError("Specify a term of 1 to 120 whole months")
    duration = f"{months} month" if months == 1 else f"{months} months"
    return {
        "MSA": f"""Master services agreement (MSA)
1.1 "Charges" means the monthly fees specified in PRICE, excluding tax.
1.2 "Customer" means {customer}.
1.3 "Supplier" means {supplier}.
1.4 "Agreement" means this MSA and its incorporated documents, in descending order of precedence: DPA, SECURITY, NDA, MSA, CHANGE, EXIT, PRICE, SOW, SAAS and SLA.
2.1 The Agreement starts on {start} and continues for {duration} unless terminated earlier. Renewal requires written agreement.
2.2 The Supplier shall provide the hosted service under SAAS, implement the SOW and meet the targets in Schedule 1 (SLA).
3.1 The Customer shall pay the Charges under PRICE. No change to scope or price takes effect outside CHANGE.
4.1 Each party retains its existing intellectual property. The Customer retains its data and permits its use only to perform the Agreement.
5.1 Each party shall comply with NDA. The Supplier shall comply with DPA and SECURITY throughout processing.
6.1 Either party may terminate by written notice for material breach that remains uncured 30 days after receipt of a notice specifying the breach and remedy required.
6.2 On expiry or termination EXIT applies. Accrued rights, payment obligations, liability limits and continuing confidentiality obligations survive.
7.1 Notices must be delivered by hand or tracked post to the address most recently designated in writing by the recipient and take effect on evidenced receipt.
8.1 The Supplier's total aggregate liability under this Agreement shall not exceed the Charges actually paid in the twelve months preceding the event giving rise to the claim.
8.2 All claims arising from related events share the limit in clause 8.1 of MSA, measured by reference to the first such event.
8.3 Neither party limits liability to the extent that the applicable law prohibits limitation.""",
        "SLA": """Schedule 1 - Service levels
1.1 The Supplier shall maintain monthly availability of at least 99.5%, measured from production activation as accessible minutes divided by scheduled minutes, expressed as a percentage.
1.2 Scheduled minutes include all minutes of the active service except maintenance notified 72 hours in advance, up to four hours per month. The Supplier shall provide monthly measurement records.
2.1 For each missed target the Supplier shall credit 10% of that month's fee against the next invoice or refund it within 30 days if no further invoice is due.
2.2 Credits reduce damages for the same loss before applying clause 8.1 of MSA. They do not extinguish other remedies.
3.1 After two consecutive missed monthly targets the Customer may terminate by notice within 30 days after receiving the second report.""",
        "SOW": """Statement of work
1.1 The Customer shall provide a test dataset and account list within two days of commencement. The Supplier shall configure the workspace within seven days after receipt.
1.2 The Supplier shall demonstrate login, role separation and a complete export matching the test dataset. The Customer shall confirm acceptance or identify failed tests within five days.
2.1 The Supplier shall correct failed tests within five days at its expense and repeat the demonstration. Production activation requires written acceptance.
2.2 Implementation is included in the monthly fee. Supplier delay beyond the agreed configuration deadline earns a pro rata refund for the delayed days.""",
        "NDA": """Mutual confidentiality undertaking
1.1 Each recipient shall use non-public information disclosed by the other party only to perform or evaluate the Agreement and restrict access to personnel and advisers bound by equivalent confidentiality obligations.
1.2 This restriction excludes independently developed information and information lawfully public without breach. A recipient compelled to disclose shall limit disclosure and give prior notice where permitted.
2.1 On exit each recipient shall return or destroy copies, subject to EXIT and legally required retention. Confidentiality continues for three years after exit and for retained copies until destruction.""",
        "SAAS": """Hosted workspace subscription
1.1 The Supplier grants the Customer a non-exclusive right during the term to let its named personnel access the hosted workspace for internal operations.
1.2 The Customer shall disable departed users promptly and prevent shared credentials. The Supplier shall maintain access logs and address support requests through the agreed service desk.
2.1 The Supplier shall neither sell Customer data nor use it to train models. Access for export continues under EXIT.""",
        "DPA": """Data processing terms
1.1 The Supplier shall process user names, work email addresses and login records only on documented Customer instructions to administer access during the service and exit periods.
1.2 The Supplier shall obtain prior written consent for each subprocessor and processing location, impose equivalent obligations and remain responsible for subcontracted processing.
2.1 The Supplier shall assist with individual requests, security investigations and compliance audits, and follow SECURITY and EXIT for incident reporting, return and deletion.""",
        "SECURITY": """Security controls
1.1 The Supplier shall enforce least privilege, multi-factor authentication for administrators and encryption in transit and at rest. It shall review access quarterly and retain evidence for inspection.
2.1 The Supplier shall alert the Customer within 24 hours of becoming aware of a security incident affecting Customer data, describe known effects and mitigation, and update the Customer daily until contained.""",
        "PRICE": f"""Pricing terms
1.1 The monthly fee is GBP {fee:,} excluding applicable tax. The Customer shall pay monthly in advance from {start}, on the same day of each month or its last day if shorter.
1.2 The Supplier shall itemise tax and credits separately. The Customer shall promptly explain disputed items in writing and pay undisputed amounts when due.
2.1 The parties shall escalate unresolved disputes to their finance leads after ten days. The Supplier shall not suspend solely for a genuinely disputed amount.""",
        "CHANGE": """Change control
1.1 Either party may request a change in writing. The Supplier shall identify affected documents, costs, dependencies, delivery dates and security implications before implementation.
1.2 Both parties' authorised representatives must agree the amended wording, effective date and affected versions in writing. Until then each party shall perform the unchanged scope.""",
        "EXIT": """Exit management
1.1 On expiry or termination the Supplier shall provide the Customer with read-only export access for 30 days and deliver a machine-readable CSV export and field dictionary within seven days.
1.2 Standard export and access are included in the monthly fees already paid. Additional transition assistance requires an agreed change under CHANGE.
2.1 After the access period and confirmation of successful transfer, the Supplier shall erase remaining copies within 30 days and certify deletion. It shall isolate legally required copies and delete them when retention ends.""",
    }
