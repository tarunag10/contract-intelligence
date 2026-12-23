"""Self-contained internal review. Generated documents contain no negotiation reserves."""
from html import escape
from typing import Any


_STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#142f35;font:16px/1.55 system-ui;overflow-wrap:anywhere}
main,header>div{max-width:1090px;padding:2.2rem 5%;margin:auto}
header{background:#102f36;color:white}header small,header a{color:#ade4d7}
h1,h2{font:normal clamp(2rem,4vw,3rem)/1.15 Georgia,serif;margin:.6em 0}
h2{font-size:1.9rem;margin:1.3em 0 .6em}h3{font-size:1rem;margin:.2em 0}
nav{display:flex;gap:1.3rem;flex-wrap:wrap}small{font-size:.8rem;font-weight:bold;letter-spacing:.08em}
a,summary{color:#075d57;cursor:pointer;font-weight:650;text-underline-offset:.22em}
article,details{background:white;border:1px solid #cfdad4;padding:1.2rem;border-radius:.5rem;margin-bottom:.7rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:.9rem}
blockquote,pre{font:1.08rem/1.6 Georgia,serif;white-space:pre-wrap;margin:1em 0;overflow-wrap:anywhere}
b.large{font-size:1.7rem;display:block;font-variant-numeric:tabular-nums}
.warning{background:#fcf0e1;color:#773715;padding:1rem}.proposed{background:#dff1e8}
:focus-visible{outline:4px solid #bf6a1f;outline-offset:4px}
@media print{nav{display:none}header{background:white;color:black}}
"""


def render_services(report: dict[str, Any]) -> str:
    e = escape
    pos, inputs = report["negotiation"], report["answers"]
    case = report["scenario"]
    lines = [
        '<!doctype html><html lang="en-GB"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">""",
        f'<title>Services review · {e(pos["role"])}</title><style>{_STYLE}</style></head>',
        '<body id="top"><header><div><small>M01 &nbsp; / &nbsp; FICTIONAL MATTER &nbsp; / &nbsp; INTERNAL ONLY</small>',
        f'<h1>Services agreement · {e(pos["role"]).title()} review</h1>',
        f'<p>{e(inputs["customer"])} &nbsp; / &nbsp; {e(inputs["supplier"])}</p>',
        '<nav><a href="#cap">Liability</a><a href="#draft">Proposed edit</a>'
        '<a href="#strategy">Negotiation</a><a href="#documents">Documents</a></nav></div></header><main>',
        '<p role="status"><strong>Working draft · Human review required</strong> &nbsp; No concession authorised.</p>',
    ]
    for finding in report["findings"]:
        lines.append(f'<p class="warning" role="alert">Check {e(finding["snapshot"])} · {e(finding["code"])}</p>')
    lines.extend([
        '<h2 id="cap">What the cap covers</h2>',
        f'<p>GBP {case["claim_gbp"]:,} assumed claim · GBP {case["paid_gbp"]:,} paid · '
        f'GBP {case["prior_gbp"]:,} already used · GBP {case["floor_gbp"]:,} illustrative floor</p>',
        '<div class="grid">',
    ])
    for key, title in (("paid_only", "FEES PAID"), ("with_floor", "WITH A FLOOR")):
        pool = pos["calculations"][key]
        lines.append(f'<article><small>{title}</small><b class="large">GBP {pool["within_cap_gbp"]:,}</b>'
                     f'within remaining capacity<br>GBP {pool["above_cap_gbp"]:,} above it</article>')
    lines.extend(['</div>', f'<p>{e(pos["rationale"])}</p>'])
    for warning in pos["warnings"]:
        lines.append(f'<p class="warning">{e(warning)}</p>')
    lines.extend([
        '<details><summary>Calculation assumptions and limits</summary>',
        *(f'<p>{e(limit)}</p>' for limit in pos["limitations"]),
        '</details><h2 id="draft">Clause 8.1</h2><div class="grid">',
        f'<article><small>ORIGINAL</small><blockquote>{e(report["original"])}</blockquote></article>',
        f'<article class="proposed"><small>PROPOSAL</small><blockquote>{e(pos["wording"])}</blockquote></article></div>',
        '<h3>Connected provisions to review</h3>',
    ])
    units = {u["id"]: u for u in report["impact"]["units"]}
    for key in report["impact"]["impacted"]:
        unit = units[key]
        text = report["drafts"][unit["document_id"]][unit["start"]:unit["end"]].strip()
        lines.append(f'<article><small>{e(key)}</small><blockquote>{e(text)}</blockquote></article>')
    lines.extend(['<h2 id="strategy">Negotiation brief</h2>', f'<p>{e(pos["decision_required"])}</p>'])
    for key, title in (("preferred", "Opening position"), ("acceptable", "Acceptable alternative"),
                       ("fallback", "Fallback"), ("concession_sought", "Exchange"), ("walk_away", "Escalate")):
        lines.append(f'<article><h3>{title}</h3>{e(pos[key])}</article>')
    lines.append('<h2 id="documents">Original working drafts</h2><p>Check the governing law, local formalities,'
                 ' commercial assumptions and any missing protections independently.</p>')
    for name, text in report["drafts"].items():
        lines.append(f'<details><summary>{e(name)} · {e(text.splitlines()[0])}</summary><pre>{e(text)}</pre></details>')
    lines.append('<a href="#top">Back to overview</a></main></body></html>')
    return "".join(lines)
