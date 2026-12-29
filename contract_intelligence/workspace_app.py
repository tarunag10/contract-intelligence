"""Role-aware loopback interface for fictional contract exercises."""
import argparse
import json
import re
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import lifecycle, workspace_service as service
from .validation import load_json_strict
from .workspace_export import export_revision
from .workspace_page import ASSETS
from .workspace_admin import authenticate, authenticated_scope
from .studio_cli import TOOLS, invoke, limit
from .workspace_store import ConflictError, Store

BASE = "/api/v1/matters"
LIMIT = 1024 * 1024
_FILENAME = re.compile(r"[A-Za-z0-9._-]{1,128}")


def _attachment_filename(name: str) -> str:
    """Return a header-safe attachment filename or raise ValueError.

    Removes CR/LF and quoting characters (so the value cannot split the
    Content-Disposition header) and then requires a single safe filename token.
    """
    safe = name.replace("\r", "").replace("\n", "").replace('"', "").replace("\\", "")
    if not _FILENAME.fullmatch(safe) or safe in {".", ".."}:
        raise ValueError("Invalid attachment filename")
    return safe


class Server(ThreadingHTTPServer):
    def __init__(self, root: Path, port: int = 0, *, password: str | None = None):
        if not 0 <= port <= 65535:
            raise ValueError("Invalid port")
        from .live_store import open_encrypted
        self.encrypted = password is not None
        self.store = Store(root) if password is None else open_encrypted(root, password)
        self.token = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"

    def handle_error(self, request: Any, client_address: Any) -> None:
        print("Workspace connection closed.", file=sys.stderr)


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = 10

    def log_message(self, *args: Any) -> None:
        pass

    def reply(self, code: int, obj: Any, mime: str = "application/json", name: str = "") -> None:
        body = obj if isinstance(obj, bytes) else json.dumps(obj, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{_attachment_filename(name)}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        try:
            self.dispatch()
        except ConflictError:
            self.reply(409, "Newer revision available. Reopen the matter and compare before saving.")
        except KeyError:
            self.reply(404, "Matter or revision unavailable.")
        except ImportError:
            self.reply(422, "Missing optional dependencies. Check pypdf for PDF or python-docx and lxml for Word.")
        except (ValueError, RecursionError, OverflowError, TypeError):
            self.reply(422, "Cannot verify inputs or stored data. Check the file, fields, supported format and revision.")
        except Exception:
            self.reply(500, "Workspace unavailable. Reopen to check the latest revision.")

    do_POST = do_GET

    def dispatch(self) -> None:
        post = self.command == "POST"
        origins = self.headers.get_all("Origin", [])
        if (self.headers.get_all("Host") != [self.server.host]
                or ((post or origins) and origins != ["http://" + self.server.host])):
            self.reply(403, "Invalid host or origin.")
            return
        if not post and self.path in ASSETS:
            mime, content = ASSETS[self.path]
            self.reply(200, content.encode(), mime)
            return
        tokens = self.headers.get_all("X-Workspace-Token", [])
        store = self.server.store
        identity = None
        if len(tokens) == 1 and tokens[0].isascii() and len(tokens[0]) <= 128:
            if secrets.compare_digest(tokens[0], self.server.token):
                identity = ("", "owner")
            else:
                identity = authenticate(store, tokens[0])
        if not identity:
            self.reply(403, "Enter a valid workspace token.")
            return
        user, role = identity
        scope = authenticated_scope(tokens[0]) if user else None
        if scope and self.path == BASE and post:
            self.reply(403, "A matter grant cannot create a new matter.")
            return
        if scope and self.path.startswith(BASE + "/") and self.path.removeprefix(BASE + "/").partition("/")[0] != scope:
            self.reply(404, "Matter or revision unavailable.")
            return
        if not post and self.path == "/api/v1/session":
            session = {"user": user, "role": role, "encrypted": self.server.encrypted}
            if scope:
                session["matter_id"] = scope
            self.reply(200, session)
            return
        tool = self.path.removeprefix("/api/v1/")
        if post and self.path == "/api/v1/" + tool and tool in TOOLS:
            pass  # Stateless tools cannot read stored matters.
        elif post:
            needed = "reviewer" if self.path.endswith("/decisions") else "editor"
            if role not in ("admin", "owner", needed):
                self.reply(403, "Role cannot perform this operation.")
                return
        elif role == "viewer" and self.path.endswith(("/word", "/export")):
            self.reply(403, "Viewer role cannot request archive exports.")
            return
        if post:
            sizes = self.headers.get_all("Content-Length", [])
            if ("Transfer-Encoding" in self.headers or len(sizes) != 1 or not re.fullmatch("[0-9]{1,9}", sizes[0])
                    or self.headers.get_all("Content-Type") != ["application/json"]):
                self.reply(400, "Use a single JSON body with a byte length.")
                return
            size = int(sizes[0])
            if size > limit(tool):
                self.reply(413, "Request exceeds the size limit.")
                return
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError
            payload = load_json_strict(raw.decode())
            if not isinstance(payload, dict):
                raise ValueError
            if self.path == "/api/v1/" + tool and tool in TOOLS:
                if tool == "counsel-eval" and payload.get("action") not in ("example", "run"):
                    self.reply(403, "Use the private CLI for blind evaluation records.")
                    return
                self.reply(200, invoke(tool, payload))
                return
            if user:
                payload["actor"] = user
            life = re.fullmatch(BASE + "/(?:([a-f0-9]{32})/)?lifecycle", self.path)
            if life:
                self.reply(201, lifecycle.save(store, payload, life[1]))
                return
            if self.path == BASE:
                self.reply(201, service.create(store, payload))
                return
            match = re.fullmatch(BASE + "/([a-f0-9]{32})/(decisions|counter)", self.path)
            if match:
                if store.get(match[1])["data"].get("kind") == "lifecycle":
                    raise ValueError("Wrong operation")
                operation = service.decide if match[2] == "decisions" else service.revise
                self.reply(201, operation(store, match[1], payload))
                return
        elif self.path == "/api/v1/portfolio":
            self.reply(200, lifecycle.portfolio(store, scope))
            return
        elif self.path == "/api/v1/demo":
            self.reply(200, service.demo())
            return
        elif self.path == BASE:
            # Do not even traverse histories outside the grant.
            self.reply(200, [store.history(scope)[-1]] if scope else store.list_matters())
            return
        else:
            match = re.fullmatch(BASE + "/([a-f0-9]{32})(?:/(history)|/revisions/([1-9][0-9]{0,9})(?:/(export|word))?)?", self.path)
            if match:
                if match[2]:
                    self.reply(200, store.history(match[1]))
                    return
                row = store.get(match[1], int(match[3]) if match[3] else None)
                if match[4] and row["data"].get("kind") == "lifecycle":
                    raise ValueError("No services archive for lifecycle records")
                if match[4]:
                    self.reply(200, export_revision(row, word=match[4] == "word"), "application/zip",
                               f"m01-{match[1]}-r{match[3]}-{match[4]}.zip")
                else:
                    self.reply(200, row)
                return
        self.reply(404, "Unknown route.")


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data-dir", required=True, type=Path, help="private folder outside Git for fictional matters")
    parser.add_argument("--encrypted", action="store_true", help="open a SQLCipher database")
    parser.add_argument("--port", type=int, default=0)


def run(args: argparse.Namespace) -> int:
    from .studio_cli import secret
    password = None
    if args.encrypted:
        password = secret("Workspace", not (args.data_dir / "workspace.sqlcipher").exists())
    with Server(args.data_dir, args.port, password=password) as server:
        print(f"Open http://{server.host}/\nWorkspace token: {server.token}\nFictional data only. Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
