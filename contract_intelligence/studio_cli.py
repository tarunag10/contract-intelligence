"""Shared offline command entry points for the installed and archive builds."""
import argparse
import json
from pathlib import Path
from typing import Any

from .validation import load_json_file_strict

TOOLS = ("agreement", "precedents", "clause-bank", "source-monitor", "execution-intake", "lifecycle", "lifecycle-preview", "executed", "obligations", "closing", "page-check", "transaction", "commercial", "counsel", "review-files", "exposure", "counsel-eval", "source-review", "word-check", "pack", "custom", "studio", "document", "jurisdiction")


def limit(tool: str) -> int:
    return (4 if tool == "counsel-eval" else 6 if tool == "review-files" else 3 if tool == "word-check" else 1) * 1024 * 1024


def invoke(tool: str, body: dict[str, Any]) -> dict[str, Any]:
    if tool == "agreement":
        from .agreement import compile_pack
        return compile_pack(body)
    if tool == "precedents":
        from .precedents import compile_form
        return compile_form(body)
    if tool == "clause-bank":
        from .clause_bank import lookup
        return lookup(body)
    if tool == "source-monitor":
        from .source_monitor import watch
        return watch(body)
    if tool == "execution-intake":
        from .execution_intake import prepare
        return prepare(body)
    if tool in ("lifecycle", "lifecycle-preview"):
        from .lifecycle import preview, review as lifecycle_review
        return preview(body) if tool == "lifecycle-preview" else lifecycle_review(body)
    if tool == "executed":
        from .executed import reconcile as replay
        return replay(body)
    if tool == "closing":
        from .closing import check
        return check(body)
    if tool == "obligations":
        from .obligations import calculate as dates
        return dates(body)
    if tool == "page-check":
        from .page_reconcile import reconcile
        return reconcile(body)
    if tool == "transaction":
        from .transaction_drafts import draft
        return draft(body)
    if tool == "commercial":
        from .commercial_review import review
        return review(body)
    if tool == "counsel":
        from .counsel import advise
        return advise(body)
    if tool == "review-files":
        from .review_files import inspect_files
        return inspect_files(body)
    if tool == "counsel-eval":
        from .counsel_eval import evaluate
        return evaluate(body)
    if tool == "exposure":
        from .exposure import calculate
        return calculate(body)
    if tool == "word-check":
        from .word_check import verify
        return verify(body)
    if tool == "source-review":
        from .source_review import review as review_source
        return review_source(body)
    if tool == "pack":
        from .pack_review import review as pack_review
        return pack_review(body)
    if tool == "custom":
        from .custom_form import compile_custom, example
        return example() if body == {"action": "example"} else compile_custom(body)
    if tool == "studio":
        from .template_compiler import studio
        return studio(body)
    if tool == "document":
        from .document_studio import document
        return document(body)
    if tool == "jurisdiction":
        from .jurisdiction import assess
        return assess(body)
    raise ValueError("Unknown tool")


def register(sub: Any) -> None:
    for name in TOOLS:
        sub.add_parser(name, help=f"process an offline {name} request").add_argument("input", type=Path)
    admin = sub.add_parser("admin", help="manage a private local workspace")
    admin.add_argument("--data-dir", required=True, type=Path)
    admin.add_argument("action", choices=["backup", "restore", "migrate", "seal", "unseal", "grant", "revoke"])
    admin.add_argument("--destination", type=Path)
    admin.add_argument("--encrypted", action="store_true", help="use a SQLCipher workspace with grant, revoke, seal or unseal")
    admin.add_argument("--matter-id", help="limit a grant to one existing matter")
    admin.add_argument("--user")
    admin.add_argument("--role", choices=["editor", "reviewer", "viewer", "admin"])


def secret(label: str, confirm: bool = False) -> str:
    import getpass
    import sys
    import warnings
    if not sys.stdin.isatty():
        raise ValueError("Use an interactive terminal for passphrases")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            value = getpass.getpass(label + " passphrase: ")
            if confirm and value != getpass.getpass("Confirm passphrase: "):
                raise ValueError("Passphrases differ")
            return value
        except (getpass.GetPassWarning, EOFError) as exc:
            raise ValueError("A private terminal prompt is required") from exc


def manage(args: argparse.Namespace) -> Any:
    from . import workspace_admin as wa
    from .workspace_store import Store
    from .live_store import open_encrypted
    if args.action != "grant" and args.matter_id is not None:
        raise ValueError("--matter-id is for grant only")
    root = args.data_dir
    if args.encrypted and args.action in ("backup", "restore", "migrate"):
        raise ValueError("Use seal and unseal for encrypted workspaces")
    filename = "workspace.sqlcipher" if args.encrypted else "workspace.sqlite3"
    if args.action in ("backup", "restore", "migrate", "seal", "unseal"):
        if not args.destination or args.user or args.role:
            raise ValueError("Supply --destination alone with --data-dir")
        if args.action in ("seal", "unseal"):
            from .workspace_vault import seal, unseal
            if args.action == "seal":
                if not (root / filename).is_file():
                    raise ValueError("No matching workspace at source")
                live = open_encrypted(root, secret("Workspace")) if args.encrypted else root
                return seal(live, args.destination, secret("Backup", True))
            password = secret("Backup")
            if args.encrypted:
                return unseal(root, args.destination, password, live_password=secret("New workspace", True))
            return unseal(root, args.destination, password)
        return getattr(wa, args.action)(root, args.destination)
    if args.destination or not args.user or bool(args.role) != (args.action == "grant"):
        raise ValueError("Supply --user and, only for grant, --role")
    if not (root / filename).is_file():
        raise ValueError("Start the workspace before managing users")
    store = open_encrypted(root, secret("Workspace")) if args.encrypted else Store(root)
    if args.action == "grant":
        token = wa.grant(store, args.user, args.role, matter_id=args.matter_id)
        return {"user": args.user, "role": args.role, "token": token, "matter_id": args.matter_id}
    wa.revoke(store, args.user)
    return {"revoked": args.user}


def execute(args: argparse.Namespace) -> int:
    if args.command == "admin":
        result = manage(args)
    else:
        if args.input.stat().st_size > limit(args.command):
            raise ValueError("Input exceeds the command size limit")
        payload = load_json_file_strict(args.input)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")
        result = invoke(args.command, payload)
    print(json.dumps(result, indent=2, allow_nan=False))
    return int(isinstance(result, dict) and bool(result.get("blockers") or result.get("status") == "blocked"))
