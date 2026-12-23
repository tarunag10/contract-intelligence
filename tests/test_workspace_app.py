"""Exercise a real loopback workspace and temporary store without any upstream service."""
from http.client import HTTPConnection
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from zipfile import ZipFile

from contract_intelligence.workspace_app import BASE, LIMIT, Server


@unittest.skipUnless(os.name == "posix", "workspace requires POSIX")
class WorkspaceHTTPTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "private"
        self.start()
        self.addCleanup(self.stop)

    def start(self):
        self.server = Server(self.root)
        self.thread = Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()
        self.assertFalse(self.thread.is_alive())

    def request(self, path, expected=200, payload=None, *, overrides=None, duplicate=None):
        headers = {"Host": self.server.host, "X-Workspace-Token": self.server.token}
        body = b""
        if payload is not None:
            body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            headers.update({"Content-Type": "application/json", "Content-Length": str(len(body)),
                            "Origin": "http://" + self.server.host})
        headers.update(overrides or {})
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            conn.putrequest("GET" if payload is None else "POST", path, skip_host=True)
            for key, value in headers.items():
                if value is not None:
                    conn.putheader(key, value)
            if duplicate:
                conn.putheader(duplicate, headers[duplicate])
            conn.endheaders(body)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.status, expected, data[:300])
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            self.assertIn("frame-ancestors 'none'", response.getheader("Content-Security-Policy"))
            self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
            self.assertNotIn(self.server.token.encode(), data)
            if response.getheader("Content-Type") == "application/json":
                return json.loads(data)
            if response.getheader("Content-Type") == "application/zip":
                self.assertRegex(response.getheader("Content-Disposition"),
                                 r'^attachment; filename="m01-[0-9a-f]{32}-r[1-9][0-9]*-(word|export)\.zip"$')
            return data
        finally:
            conn.close()

    def test_loopback_session_and_origin(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertIn(b"<html", self.request("/", overrides={"X-Workspace-Token": None}).lower())
        for key, value in (("Host", "elsewhere.invalid"), ("X-Workspace-Token", None),
                           ("X-Workspace-Token", "invalid"), ("Origin", "http://elsewhere.invalid")):
            with self.subTest(key=key):
                self.request(BASE, 403, overrides={key: value})
                self.request(BASE, 403, {}, overrides={key: value})
        self.request(BASE, 403, {}, overrides={"Origin": None})
        for key in ("Host", "Origin", "X-Workspace-Token"):
            self.request(BASE, 403, {}, duplicate=key)
        self.assertEqual(self.request(BASE), [])

    def test_json_boundaries(self):
        for value in (b'{"a":1,"a":2}', b"{", b"[]", b'{"fee":NaN}', b"\xff", b"null"):
            with self.subTest(value=value):
                self.request(BASE, 422, value)
        for key, value in (("Content-Type", "text/plain"), ("Transfer-Encoding", "chunked"),
                           ("Content-Length", "-1"), ("Content-Length", None)):
            self.request(BASE, 400, b"", overrides={key: value})
        for key in ("Content-Length", "Content-Type"):
            self.request(BASE, 400, b"", duplicate=key)
        self.request(BASE, 413, b"", overrides={"Content-Length": str(LIMIT + 1)})
        self.assertEqual(self.request(BASE), [])

    def test_persisted_decisions_revision_export_and_restart(self):
        payload = self.request("/api/v1/demo")
        first = self.request(BASE, 201, payload)
        matter = BASE + "/" + first["id"]
        self.assertTrue(first["data"]["report"]["blockers"])
        self.assertEqual(self.request(matter), first)
        snapshot = first["data"]["report"]["snapshot_sha256"]
        event = dict(actor="Test reviewer", revision=1, snapshot_sha256=snapshot, unit="MSA:8.1",
                     action="select_draft", version="v2", reason="Internal fixture reason")
        decisions = matter + "/decisions"
        self.request(decisions, 409, dict(event, snapshot_sha256="0" * 64))
        second = self.request(decisions, 201, event)
        self.assertEqual(second["revision"], 2)
        self.request(decisions, 409, event)
        third = self.request(decisions, 201, dict(event, revision=2, unit="SLA:2.2", version="v1"))
        self.assertEqual(third["data"]["report"]["blockers"], [])
        self.assertEqual([r["revision"] for r in self.request(matter + "/history")], [1, 2, 3])
        self.assertEqual(self.request(matter + "/revisions/1"), first)
        self.request(matter + "/revisions/9", 404)
        self.request(matter + "/revisions/1/export", 403, overrides={"X-Workspace-Token": None})
        for row, kind in ((first, "export"), (third, "word")):
            payload = self.request(f"{matter}/revisions/{row['revision']}/{kind}")
            with ZipFile(BytesIO(payload)) as archive:
                self.assertEqual(json.loads(archive.read("manifest.json"))["sha256"], row["sha256"])
                self.assertEqual("v4/MSA.txt" in archive.namelist(), row == third)
                self.assertEqual("word/SLA-v4.docx" in archive.namelist(), kind == "word")
        old = self.server.token
        self.stop()
        self.start()
        self.request(matter, 403, overrides={"X-Workspace-Token": old})
        self.assertEqual(self.request(matter), third)
        self.assertEqual(self.request(matter + "/revisions/1"), first)
        change = dict(actor="Reviewer", revision=3, counter=first["data"]["report"]["versions"]["v1"])
        revised = self.request(matter + "/counter", 201, change)
        self.assertEqual(revised["revision"], 4)
        self.assertNotIn("v4", revised["data"]["report"]["versions"])
        self.request(matter + "/counter", 409, change)
