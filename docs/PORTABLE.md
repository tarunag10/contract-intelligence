# Opening Contract Studio

## Browser edition

1. [Download the repository ZIP](https://github.com/tarunag10/contract-intelligence/archive/refs/heads/main.zip) using a desktop browser, then extract the archive completely. On the repository page the same action is available under **Code → Download ZIP**.
2. Open **OPEN.html** in the extracted top-level folder in a current desktop browser. This is a single self-contained file. No server, login, plugin, Python installation, API key or network connection is needed after download.
3. Choose **Agreement packs** for ten bilateral working agreements and their 26 incorporated schedules, or **Draft a contract** for the original 16 studio forms. Both remain available. Select an agreement and represented party, review the fictional example (or start empty), complete every field, and choose each commercial election. The represented party changes the internal guidance only, not the operative text.
4. Review the browser blockers, the numbered agreement, schedules, signature spaces, party-specific position and counterparty guidance, fallback exchange, escalation triggers and decisions. Blocked agreements withhold the draft and downloads. An empty blocker list is not permission to execute. Review all text with qualified counsel.
5. Download a clean UTF-8 text draft, a self-contained printable HTML working copy, a separate internal review-notes text file, or a JSON agreement request. **Print / PDF** uses your browser's local print dialog; the internal notes are excluded from the print layout. The downloadable HTML keeps schedules and signature spaces and contains no scripts or remote resources. Treat these as working copies only.
6. **Reopen an agreement request** accepts complete valid agreement draft JSON from this browser or the Python agreement command (up to 64 KiB). Review differences in answers, commercial choices and represented role before loading. Duplicate keys, unknown fields, invalid UTF-8, unsupported roles/elections and blocked questionnaires are refused. No current state is replaced before confirmation. The original studio's **Reopen a saved request** still accepts its unchanged browser JSON output.
7. The original tabs still compare both sides of a negotiating point, check a single unique text replacement and browse research prompts.

If you see source code, a static preview or a blank document, download the file locally instead of using the preview. Confirm its name ends in .html rather than .txt. Open it in your browser. Some managed devices block scripts in local files or restrict downloads. Use a permitted desktop environment. The page never sends inputs over the network. It keeps unsaved drafts in memory until you close or reload the tab. Protect downloaded files and print outputs. Use synthetic material only.

## Validation and export boundaries

The portable agreement engine is generated from the same trusted catalogue as Python: questionnaire, clause and schedule templates, commercial option wording, section numbering, guidance and declarative commercial rule expressions. The browser enforces field types, calendar dates, identity/placeholder checks, allowed selections, chronology and the catalogue's linked commercial assumptions. All inputs and processing remain local; there is no account, storage or server. Unsaved data is volatile.

A successful browser check is **DRAFT_FOR_SOLICITOR_REVIEW**, never legal approval or evidence of enforceability. Browser Unicode normalization and character classification can differ from Python across Unicode versions; the casefold exceptions are frozen to Unicode 15.0 for deterministic builds. Submit an agreement request to `contract-intel agreement saved.json` (or `python3 Services.pyz agreement saved.json`) and the original studio request to `contract-intel studio saved.json`. Revalidate with the same trusted catalogue revision. Python reports additionally include text and request digests; browser outputs do not carry Python verification hashes or provenance claims.

Clean TXT, structured HTML and browser Print/PDF are feasible without external dependencies. HTML is not DOCX; PDF pagination and appearance depend on the browser, fonts and print settings. Native Word generation, tracked DOCX, exact accepted/rejected XML projection checks and desktop Microsoft Word acceptance remain in the full workspace. Implementing a browser OOXML writer or comparing Word packages would introduce a second document engine and require its own package, relationship, revision and native compatibility tests; these capabilities are intentionally not presented as verified. See [Agreement packs](AGREEMENT_PACKS.md) and [Native Word checks](NATIVE_WORD.md). Neither version determines current legal applicability or authorises external action.

## Full workspace

From the extracted repository folder on a POSIX computer with Python 3.10 or later, run the following commands in a terminal. Choose an unused archive filename and a new private data directory outside the repository.

```sh
python3 tools/build_services_app.py Services.pyz
python3 Services.pyz app --data-dir ~/ci-fictional
```

Open the displayed local address and use the token from your own terminal. Keep it private. For live encryption, install a compatible SQLCipher binding first and follow [the encrypted workspace guide](LIVE_STORE.md) using a separate data directory from the start. Plain storage is the default. The Python archive includes the application modules but excludes third-party dependencies. The [workspace guide](LOCAL_WORKSPACE.md) explains installation and optional packages.

- [Pack review](PACK_REVIEW.md) checks a proposed hierarchy and shared terms across registered forms. The two fixtures in tests/fixtures/studio_pack demonstrate a complete pack and a blocked pack.
- [Document review](DOCUMENT_STUDIO.md) supports exact replacement batches in TXT and supported Word documents. PDF text is read only. The [desktop acceptance test](WORD_ACCEPTANCE.md) requires an independent Microsoft Word environment.
- [Workspace administration](WORKSPACE_ADMIN.md) covers roles, migration and snapshots. Named grants can be restricted to one existing matter with --matter-id. Unrestricted grants cover the entire workspace. Use distinct private roots for distinct groups.

## Reproduction

Run `python tools/build_portable.py` after changes to the trusted catalogue or tools/portable sources. Commit OPEN.html with its source. The test suite checks the bytes with `python tools/build_portable.py --check`. With Playwright and Chromium installed, run `python tools/check_portable_browser.py` to compare the original 48 studio outputs plus every agreement election across both represented roles (160 agreement outputs at this revision), compare field and commercial-rule blockers against Python, and exercise local downloads, confirmation-based reopens, malformed imports and offline operation. The shared validation fixture includes explicit expected boundary outcomes. The browser rehearsal checks rendered text and internal guidance, not legal accuracy or native Word compatibility. An optional --browser argument selects an existing Chromium executable.
