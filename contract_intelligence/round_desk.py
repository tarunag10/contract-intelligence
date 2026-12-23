"""Offline M01 negotiation comparison with internal findings separate from text exports."""
from html import escape
from typing import Any

from .services_desk import _STYLE


def render_rounds(report: dict[str, Any]) -> str:
    e = escape
    choices = report["decision_check"]["selections"]
    final = "v4" in report["versions"]
    label = "Draft assembled for review" if final else "Consolidation withheld"
    parts = [
        '<!doctype html><html lang="en-GB"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">""",
        f'<title>M01 · {label}</title><style>{_STYLE}</style></head><body id="top">',
        '<header><div><small>M01 &nbsp; / &nbsp; INTERNAL &nbsp; / &nbsp; FICTIONAL SERVICES NEGOTIATION</small>',
        '<h1>Supplier counterproposal</h1><nav><a href="#changes">Wording</a>'
        '<a href="#remedies">Linked terms</a><a href="#evidence">Comparisons</a></nav></div></header><main>',
        f'<h2 role="status">{label}</h2>',
        '<p>These are draft selections only. No agreement or authority to send is inferred.</p>',
    ]
    for reason in report["blockers"]:
        parts.append(f'<p role="alert" class="warning">{e(reason)}</p>')
    parts.append('<h2>What changed in the counter</h2>')
    for code, note in report["risks"].items():
        parts.append(f'<article><small>{e(code.replace("_", " ").upper())}</small><p>{e(note)}</p></article>')
    if not report["risks"]:
        parts.append('<p>No recognised issue in the two pilot checks. Read all changes independently.</p>')
    parts.append('<h2 id="changes">Wording by round</h2>')
    for change in report["diff"]["changes"]:
        key = change["unit"]
        parts.append(f'<h3>{e(key)} · {e(change["state"])}</h3><div class="grid">')
        for version, title in (("v1","Original"), ("v2","Customer"), ("v3","Supplier")):
            chosen = final and choices.get(key) == version
            mark = " · Chosen for v4" if chosen else ""
            style = "proposed" if chosen else ""
            parts.append(f'<article class="{style}"><small>{version} · {title}{mark}</small>'
                         f'<blockquote>{e(change[version])}</blockquote></article>')
        parts.append('</div>')
    parts.append('<h2 id="remedies">Linked terms in the counter</h2>')
    for doc, number in (("MSA","1.4"), ("MSA","6.1"), ("MSA","8.2"), ("SLA","3.1")):
        matches = [s for s in report["versions"]["v3"].get(doc,"").splitlines() if s.startswith(number+" ")]
        quote = matches[0] if len(matches) == 1 else "Missing or ambiguous"
        parts.append(f'<article><small>{doc}:{number}</small><blockquote>{e(quote)}</blockquote></article>')
    parts.append('<h2 id="evidence">Line comparisons</h2>')
    for key, changes in report["diff"]["comparisons"].items():
        parts.append(f'<details><summary>{e(key.replace("_to_", " → "))} · {len(changes)} differing lines</summary>')
        for row in changes:
            parts.append(f'<h3>{e(row["document"])} · line {row["line"]}</h3>'
                         f'<p><del>{e(row["before"] or "Absent")}</del></p><p><ins>{e(row["after"] or "Absent")}</ins></p>')
        parts.append('</details>')
    parts.append(f'<p>Review snapshot<br><code>{report["snapshot_sha256"]}</code></p>')
    parts.append('<p>Only this fictional layout and specific clause alternatives are checked. '
                 'Review all other legal and commercial effects separately.</p>'
                 '<a href="#top">Back to overview</a></main></body></html>')
    return "".join(parts)
