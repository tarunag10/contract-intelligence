"""Reproduce OPEN.html directly from the public, synthetic catalogues."""
from pathlib import Path
import argparse
import json
import sys
from string import Formatter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from contract_intelligence.agreement import (
    SPECS, _DIFFERENT_LAW, _GENERAL_DECISIONS, _GENERAL_RULES, _MAX_INTEGER, _MAX_TEXT,
    _PLACEHOLDERS, _VERSION, _section_templates, compile_pack,
)
from contract_intelligence.jurisdiction import assess
from contract_intelligence.role_library import LIBRARY
from contract_intelligence.template_compiler import FORMS, _parts, studio


def agreement_catalogue():
    forms = []
    for form in compile_pack({"action": "catalogue"})["forms"]:
        spec = SPECS[form["id"]]
        sections = _section_templates(spec)
        choices = {key: values for key, (_, values) in spec["options"].items()}
        fields = {f["id"] for f in form["fields"]}
        # Fail the build rather than silently misrender a new Python formatting feature.
        def verify(template, allowed):
            for _, field, fmt, conversion in Formatter().parse(template):
                if field is not None and (field not in allowed or fmt or conversion):
                    raise ValueError(f"Unsupported portable placeholder: {field}")
            if "{{" in template or "}}" in template:
                raise ValueError("Escaped template braces require portable compiler support")

        for record in sections:
            verify(record["heading"], fields | choices.keys())
            verify(record["body"], fields | choices.keys())
        for options in choices.values():
            for template in options.values():
                verify(template, fields)
        forms.append(dict(form, sections=sections, choice_text=choices, positions=spec["positions"],
                          decisions=[*spec["checks"], *_GENERAL_DECISIONS], rules=spec["rules"]))
    return dict(forms=forms, general_rules=_GENERAL_RULES, different_law=_DIFFERENT_LAW,
                max_integer=_MAX_INTEGER, max_text=_MAX_TEXT, placeholders=_PLACEHOLDERS, version=_VERSION)


def build() -> str:
    catalog = studio({"action": "catalogue"})
    data = {"forms": [dict(form, parts=_parts(FORMS[form["id"]])) for form in catalog["forms"]],
            "positions": LIBRARY, "law": assess({"action": "catalogue"})["modules"],
            "agreements": agreement_catalogue()}
    value = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    directory = ROOT / "tools" / "portable"
    return (directory / "index.html").read_text(encoding="utf-8").replace(
        "/*CODE*/", "\n".join((directory / file).read_text(encoding="utf-8")
                             for file in ("agreement.js", "app.js"))).replace("/*DATA*/", value)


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
