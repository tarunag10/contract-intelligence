"""Read-only, standalone NDA workspace. No server, scripts or external resources."""
from html import escape
from typing import Any


def _e(value: Any) -> str:
    return escape(str(value if value is not None else "—"))


_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f4f4ef;color:#162e39;font:16px/1.55 system-ui;overflow-wrap:anywhere}
main,header>div{max-width:1060px;margin:auto;padding:2rem 5%}
header{background:#102e37;color:white}
header small{color:#9bdfce;letter-spacing:.14em;font-weight:700}
h1,h2{font:normal clamp(2rem,5vw,3.2rem)/1.12 Georgia,serif;margin:.7rem 0}
h2{font-size:2rem;margin-top:2rem}
h3{line-height:1.3;margin:.4rem 0 1rem}
a,summary{color:#075f59;font-weight:650;text-underline-offset:.25rem;cursor:pointer}
header a{color:#a5e6d5}nav{display:flex;flex-wrap:wrap;gap:.6rem 1.6rem}
.stats,.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr));gap:1rem}
.stats b{display:block;font-size:1.7rem;font-variant-numeric:tabular-nums}
article,.stats div,details{border:1px solid #ced9d5;background:white;border-radius:.55rem;padding:1.15rem;margin-bottom:1rem}
article:target,section:target{outline:3px solid #207d75}
:focus-visible{outline:4px solid #c16c19;outline-offset:4px}
blockquote,pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:1rem 0;font:1.05rem/1.6 Georgia,serif}
blockquote{padding-left:1rem;border-left:3px solid #458e80}
.pair div,.warning{padding:1rem;background:#fbede4;color:#6e3213}
.pair div+div{background:#e2f4ed;color:#094c43}
small{font-weight:650}ins,del{display:block;margin-top:.6rem}
@media print{header{background:white;color:black}nav{display:none}}
"""


def render_desk(record: dict[str, Any], documents: dict[str, dict[str, Any]]) -> str:
    """Render computed outcomes and supplied material from the same in-memory run."""
    counts = record["counts"]
    anchors = {key: f"src-{i}" for i, key in enumerate(documents)}
    parts = [
        '<!doctype html><html lang="en-GB"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">""",
        f'<title>NDA review · {_e(record["matter_id"])}</title><style>{_STYLE}</style></head>',
        '<body id="top"><header><div><small>CONTRACT INTELLIGENCE &nbsp; / &nbsp; PRIVATE DRAFT</small>',
        '<h1>Non-disclosure agreement</h1>',
        f'<p>{_e(record["matter_id"])} · {_e(record["jurisdiction"])} · {_e(record["as_of"])}</p>',
        '<nav><a href="#issues">Issues &amp; edits</a><a href="#actions">Open decisions</a>'
        '<a href="#sources">Source texts</a></nav></div></header><main>',
        f'<p role="status"><b>{_e(record["status"])}</b> · Human review required</p>',
        '<div class="stats">',
    ]
    for label, key, total in (
        ("Documents available", "available_documents", "documents"),
        ("Quotes matched", "quote_matched", "quote_total"),
        ("Edits verified", "verified_draft_edits", "draft_edits"),
        ("Open decisions", "unresolved_decisions", None),
    ):
        number = str(counts[key]) + (f" / {counts[total]}" if total else "")
        parts.append(f"<div><b>{_e(number)}</b>{label}</div>")
    parts.append("</div>")
    for blocker in record["blockers"]:
        parts.append(f'<p role="alert" class="warning"><b>Blocked · {_e(blocker["code"])}</b><br>{_e(blocker["message"])}</p>')
    parts.append('<section id="issues"><h2>Issues &amp; edits</h2>'
                 '<p>Supplied analysis and proposals. Text checks do not establish legal correctness or approval.</p>')
    for issue in record["issues"]:
        doc_id = issue["document_id"]
        parts.extend([
            f'<article><small>{_e(issue["risk_levels"][0])} · {_e(issue["id"])} · {_e(issue["status"])}</small>',
            f'<h3>{_e(issue["summary"])}</h3><p>{_e(issue["rationale"])}</p>',
            f'<a href="#{anchors[doc_id]}">{_e(doc_id)} · {_e(issue["locator"])}</a>'
            f' · Quote check <b>{_e(issue["computed_quote_check"]["status"])}</b>',
            f'<blockquote>{_e(issue["quote"])}</blockquote>',
        ])
        for edit in record["draft_edits"]:
            if edit["issue_id"] != issue["id"]:
                continue
            parts.append(f'<p><b>{_e(edit["id"])} · {_e(edit["status"])}</b></p>'
                         f'<div class="pair"><div>Original<del>{_e(edit["original"])}</del></div>'
                         f'<div>Proposed<ins>{_e(edit["proposed"])}</ins></div></div>')
        parts.append("</article>")
    parts.append('</section><section id="actions"><h2>Open decisions</h2>')
    for item in record["unresolved_decisions"]:
        if not item["unresolved"]:
            continue
        parts.append(f'<details><summary>{_e(item["issue_id"])} · {_e(item["owner"])} · {_e(item.get("position", item["status"]))}</summary>')
        for key in ("summary", "note", "proposed_wording", "rationale"):
            if item.get(key):
                parts.append(f'<p><b>{key.replace("_", " ").capitalize()}</b> — {_e(item[key])}</p>')
        parts.append("</details>")
    parts.append('</section><section id="sources"><h2>Source texts</h2><p>Extracted text · authenticity unverified</p>')
    for doc_id, doc in documents.items():
        parts.append(f'<article id="{anchors[doc_id]}" tabindex="-1"><small>{_e(doc_id)} · {_e(doc["version"])} · {_e(doc["state"])}</small>'
                     f'<h3>{_e(doc["title"])}</h3><pre>{_e(doc["text"] or "Text unavailable")}</pre>'
                     '<a href="#issues">Back to issues</a></article>')
    parts.append('</section><a href="#top">Back to overview</a></main></body></html>')
    return "".join(parts)
