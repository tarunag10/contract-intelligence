"""Route local inventory text and its source coordinates through the same counsel engine."""
from bisect import bisect_right
from hashlib import sha256
from typing import Any

from .counsel import advise
from .document_studio import document


def inspect_files(payload: dict[str, Any]) -> dict[str, Any]:
    if (not isinstance(payload, dict) or set(payload) != {"files", "commercial", "as_of", "questions"}
            or not isinstance(payload["files"], list) or not 1 <= len(payload["files"]) <= 12
            or not isinstance(payload["commercial"], dict) or "documents" in payload["commercial"]):
        raise ValueError("Supply files and review instructions without prefilled documents")
    sources = {}
    docs = []
    for row in payload["files"]:
        if (not isinstance(row, dict) or set(row) != {"name", "content", "id", "version"}
                or not isinstance(row["id"], str) or row["id"] in sources):
            raise ValueError("Each file needs a unique ID and version")
        inv = document({"name": row["name"], "content": row["content"]})
        units = inv["units"]
        spans = []
        end = -1
        for unit in units:
            start = end + 1
            end = start + len(unit["text"])
            spans.append({"locator": unit["locator"], "start": start, "end": end})
        text = "\n".join(unit["text"] for unit in units)
        digest = sha256(text.encode()).hexdigest()
        sources[row["id"]] = {"version": row["version"], "name": row["name"], "file_sha256": inv["sha256"],
                              "text_sha256": digest, "spans": spans, "limitations": inv["note"], "blockers": inv["blockers"]}
        # Never offer partial text from a failed extraction as a complete instrument.
        docs.append({"id": row["id"], "version": row["version"], "text": "" if inv["blockers"] else text})
    result = advise({"action": "advise", "commercial": {**payload["commercial"], "documents": docs},
                     "questions": payload["questions"], "as_of": payload["as_of"]})
    keys = {key: [span["start"] for span in src["spans"]] for key, src in sources.items()}
    for issue in result["commercial"]["issues"]:
        for evidence in issue["evidence"]:
            key = evidence["document_id"]
            spans = sources[key]["spans"]
            left = bisect_right(keys[key], evidence["start"]) - 1
            right = bisect_right(keys[key], evidence["end"] - 1)
            evidence["locators"] = [r["locator"] for r in spans[left:right]]
            evidence["file_sha256"] = sources[key]["file_sha256"]
    result["sources"] = sources
    result["narrative"] += "\n\nExtraction limits\n" + "\n".join(
        f"{key} · {src['name']} · {src['limitations']} · {src['file_sha256']}" for key, src in sources.items())
    return result
