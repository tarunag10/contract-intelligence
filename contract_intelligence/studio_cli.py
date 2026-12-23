"""Shared offline command entry points for the installed and archive builds."""
import argparse
import json
from pathlib import Path
from typing import Any

from .validation import load_json_file_strict

TOOLS = ("custom", "studio", "document", "jurisdiction")


def invoke(tool: str, body: dict[str, Any]) -> dict[str, Any]:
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
    admin.add_argument("--user")
    admin.add_argument("--role", choices=["editor", "reviewer", "viewer", "admin"])


def manage(args: argparse.Namespace) -> Any:
    from . import workspace_admin as wa
    from .workspace_store import Store
    root = args.data_dir
    if args.action in ("backup", "restore", "migrate", "seal", "unseal"):
        if not args.destination or args.user or args.role:
            raise ValueError("Supply --destination alone with --data-dir")
        if args.action in ("seal", "unseal"):
            import getpass
            import sys
            from .workspace_vault import seal, unseal
            if not sys.stdin.isatty():
                raise ValueError("Use an interactive terminal for passphrases")
            password = getpass.getpass("Backup passphrase: ")
            if args.action == "seal":
                if password != getpass.getpass("Confirm passphrase: "):
                    raise ValueError("Passphrases differ")
                return seal(root, args.destination, password)
            return unseal(root, args.destination, password)
        return getattr(wa, args.action)(root, args.destination)
    if args.destination or not args.user or bool(args.role) != (args.action == "grant"):
        raise ValueError("Supply --user and, only for grant, --role")
    if not (root / "workspace.sqlite3").is_file():
        raise ValueError("Start the workspace before managing users")
    store = Store(root)
    if args.action == "grant":
        return {"user": args.user, "role": args.role, "token": wa.grant(store, args.user, args.role)}
    wa.revoke(store, args.user)
    return {"revoked": args.user}


def execute(args: argparse.Namespace) -> int:
    if args.command == "admin":
        result = manage(args)
    else:
        if args.input.stat().st_size > 1048576:
            raise ValueError("Input exceeds 1 MiB")
        payload = load_json_file_strict(args.input)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")
        result = invoke(args.command, payload)
    print(json.dumps(result, indent=2, allow_nan=False))
    return int(isinstance(result, dict) and bool(result.get("blockers") or result.get("status") == "blocked"))
