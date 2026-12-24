"""Build a reproducible offline Python application for the synthetic M01 exercise."""
from pathlib import Path
import argparse
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    "agreement", "agreement_word", "pack_commercial", "pack_consultancy", "pack_tech", "pack_confidential",
    "precedents", "precedent_terms", "clause_bank", "term_logic", "panel",
    "execution_intake", "source_monitor",
    "lifecycle", "lifecycle_page", "obligations", "closing", "executed", "deadlines",
    "commercial_review", "commercial_signals", "counsel", "review_files", "exposure", "counsel_eval",
    "counsel_blind", "counsel_cases", "counsel_scoring", "counsel_page", "page_reconcile", "transaction_drafts",
    "authority_currentness", "source_review", "word_check", "pack_review", "live_store", "custom_form", "workspace_vault", "studio_forms", "workspace_admin", "studio_cli", "studio_page", "jurisdiction", "template_compiler", "role_library",
    "document_studio", "compare", "quote_verifier", "pdf_ingest",
    "workspace_app", "workspace_store", "workspace_service", "workspace_export", "workspace_page",
    "__init__", "clause_dependencies", "cross_references", "fallback_positions",
    "knowledge_paths", "negotiation", "services_desk", "services_pack",
    "services_workflow", "validation", "word_redline", "services_rounds", "round_diff",
    "round_word", "round_decisions", "round_desk", "readiness",
)
ENTRY = '''"""Standalone M01 runner. Requires Python 3.10+."""
import argparse
import json
import sys
from pathlib import Path
from contract_intelligence.validation import load_json_file_strict
from contract_intelligence.services_workflow import check_pack, export_pack

parser = argparse.ArgumentParser(description="Fictional services drafting exercise")
from contract_intelligence.studio_cli import execute, register, TOOLS
if len(sys.argv) > 1 and sys.argv[1] in (*TOOLS, "admin"):
    register(parser.add_subparsers(dest="command", required=True))
    try:
        sys.exit(execute(parser.parse_args()))
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"Cannot complete command: {exc}\\n")
if sys.argv[1:2] == ["app"]:
    from contract_intelligence.workspace_app import configure, run
    configure(parser)
    try:
        sys.exit(run(parser.parse_args(sys.argv[2:])))
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"Cannot start workspace: {exc}\\n")
parser.add_argument("request", type=Path)
parser.add_argument("folder", type=Path)
actions = parser.add_mutually_exclusive_group()
actions.add_argument("--check", action="store_true", help="recheck generated text against the request")
actions.add_argument("--word", action="store_true", help="include Word drafts, requires python-docx and lxml")
parser.add_argument("--counter", type=Path, help="M01 full counterproposal JSON")
parser.add_argument("--decisions", type=Path, help="separately recorded draft choices")
args = parser.parse_args()
if args.counter and args.check:
    parser.error("--check applies only to the original services pack")
if args.decisions and not args.counter:
    parser.error("--decisions requires --counter")
try:
    request = load_json_file_strict(args.request)
    if args.counter:
        from contract_intelligence.services_rounds import export_rounds
        report = export_rounds(request, load_json_file_strict(args.counter),
                               load_json_file_strict(args.decisions) if args.decisions else [],
                               args.folder, word=args.word)
    else:
        report = check_pack(request, args.folder) if args.check else export_pack(request, args.folder, word=args.word)
except (OSError, ValueError, ImportError) as exc:
    parser.exit(2, f"Cannot complete the exercise: {exc}\\n")
print(json.dumps(report, indent=2))
sys.exit(0 if report["status"] in ("ok", "DRAFT_FOR_SOLICITOR_REVIEW") else 1)
'''


def build(output: Path) -> None:
    files = {"__main__.py": ENTRY.encode(), "LICENSE": (ROOT / "LICENSE").read_bytes()}
    for module in MODULES:
        name = f"contract_intelligence/{module}.py"
        files[name] = (ROOT / name).read_bytes()
    with ZipFile(output, "x") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
