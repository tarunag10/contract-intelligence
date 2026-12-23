"""Reproduce OPEN.html directly from the public, synthetic catalogues."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from contract_intelligence.jurisdiction import assess
from contract_intelligence.role_library import LIBRARY
from contract_intelligence.template_compiler import FORMS, _parts, studio


def build() -> str:
    catalog = studio({"action": "catalogue"})
    data = {"forms": [dict(form, parts=_parts(FORMS[form["id"]])) for form in catalog["forms"]],
            "positions": LIBRARY, "law": assess({"action": "catalogue"})["modules"]}
    value = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    directory = ROOT / "tools" / "portable"
    return (directory / "index.html").read_text(encoding="utf-8").replace(
        "/*CODE*/", (directory / "app.js").read_text(encoding="utf-8")).replace("/*DATA*/", value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    target = ROOT / "OPEN.html"
    content = build().encode()
    if parser.parse_args().check:
        if target.read_bytes() != content:
            raise SystemExit("Rebuild OPEN.html with python tools/build_portable.py")
    else:
        target.write_bytes(content)
