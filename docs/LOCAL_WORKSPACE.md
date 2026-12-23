# Local services workspace

Use this offline, single-user pilot to rehearse a fictional services negotiation. It compares the ten-document M01 pack, records draft choices and exports internal review material. It needs no model, plugin or API key. It does not assess general contracts, establish legal correctness or authorise sending, signing or accepting anything.

## Quick start

On a POSIX host with Python 3.10 or later, use an installed build containing the workspace command. Choose a new private directory outside every Git checkout. The application creates that directory.

```sh
contract-intel app --data-dir ~/ci-fictional
```

To build the archive from the repository root, run `python tools/build_services_app.py Services.pyz` with an unused output name. For optional Word comparisons install `python-docx` and `lxml` in the same environment. See [implementation progress](build/progress/B13.md).

Alternatively, from the directory containing the supplied Python archive, run the same workspace with this command.

```sh
python Services.pyz app --data-dir ~/ci-fictional
```

Run one command at a time. Open the exact loopback URL printed in the terminal on the same computer. Keep the launch token private. Use the terminal token for the workspace session and never paste it into URLs, documents, logs or screenshots. Stop the server with Ctrl+C. Relaunch with the same directory to read saved revisions and use the new session token. Word export requires the optional document dependencies available to that Python interpreter.

## Try the fictional negotiation

1. Load the demonstration and create a matter. The demo supplies fictional parties, GBP 10,000 in fees paid, a GBP 60,000 proposed floor and an illustrative GBP 80,000 claim. Check the customer objective and starting figures before reviewing.
2. Compare the original pack (v1), proposed change (v2) and supplier response (v3). Inspect the cap in MSA 8.1 and the credit remedy in SLA 2.2. Check the fee measurement date, the loss of the proposed floor and the effect of an exclusive remedy. These are review questions.
3. Record a reasoned draft selection for each changed unit. For a rehearsal, choose v2 for MSA 8.1 and v1 for SLA 2.2. A rejection or request for more facts leaves the issue open. A consolidated v4 requires current choices and no blocking checks.
4. Inspect history and reopen a previous revision. The workspace revision is a saved event number. It is independent of the v1–v4 labels within the negotiation. Updating the counterproposal can invalidate choices even if earlier text is later restored. Review stale decisions again.
5. Export a particular revision for internal review. Inspect its manifest and blockers. The archive can contain internal reasoning, historical drafts and private information. Keep it private. Blocked consolidation withholds clean v4 files. Word comparison support is limited to the supported structures and may be withheld. Never infer a successful comparison from the presence of an archive.

## Local API

Prefix every path below with `/api/v1`. Supply `X-Workspace-Token` with the value printed in the terminal. For POST send JSON with `Content-Type: application/json` and an `Origin` matching the exact scheme, loopback host and port printed at launch. Switching between localhost and an IP address changes the origin. Keep tokens out of shell history. Never expose this server via a proxy, tunnel or public interface.

| Method | Path | Purpose |
|---|---|---|
| GET | /demo | Obtain the fictional create payload without saving it |
| GET | /matters | List latest summaries |
| GET | /matters/{id} | Read the current record |
| GET | /matters/{id}/history | Read revision summaries in ascending order |
| GET | /matters/{id}/revisions/{n} | Read one saved record |
| GET | /matters/{id}/revisions/{n}/export | Download that revision's internal archive |
| GET | /matters/{id}/revisions/{n}/word | Request the archive with supported Word files |
| POST | /matters | Create with title, actor, request and counter from the demo |
| POST | /matters/{id}/counter | Supply actor, current revision and full replacement counter pack |
| POST | /matters/{id}/decisions | Supply actor, current revision, snapshot_sha256, unit, action, version and reason |

Use the returned matter ID and positive integer revision. For a decision copy the current record's `data.report.snapshot_sha256`, not the revision checksum. Valid pairs are `select_draft` with v1, v2 or v3, `reject_counter` with v3 and `needs_more_facts` with JSON null. On a conflict, reload the current record, inspect changes and reconsider the decision. Do not retry stale edits automatically. After an interrupted request, check history before resubmitting.

## Storage and recovery

- Use synthetic material only. The pilot stores readable SQLite data in `workspace.sqlite3`. It supplies no database encryption, account authentication, matter-level access controls or independent audit certification. Actor labels are supplied by the user. Use a private OS account and protected local disk. Avoid network shares, synced folders and shared machines.
- The owner must control the workspace directory (0700) and database (0600). Symlink paths, hard-linked database files and unexpected permissions are refused. Use a real path with no parent traversal. Do not relax permissions to troubleshoot startup. Treat other processes running as the same user as trusted.
- Revisions are append-only through the application. The store checks schema version and integrity, and verifies the revision chain while reading. Checksums can detect damage but cannot authenticate a database edited by someone with filesystem access. There is no deletion endpoint. Keep private backups and downloaded archives under the same safeguards as the originals.
- Before an upgrade, stop all workspace processes and back up the entire directory, including sidecars, while preserving permissions. Record the application version. Test restoration into a separate private directory with the matching build. Compare the matter inventory, revision counts and representative archived outputs.
- If storage or replay validation fails, stop writes, preserve the affected directory unchanged and investigate permissions, available storage, software version and backup history. Restore a known-good copy separately. Never delete a journal, reset a schema version or overwrite a damaged database to force startup. An export is a review artefact, not a database backup.
