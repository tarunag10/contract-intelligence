# Opening Contract Studio

## Browser edition

1. [Download the repository ZIP](https://github.com/tarunag10/contract-intelligence/archive/refs/heads/main.zip) using a desktop browser, then extract the archive completely. On the repository page the same action is available under **Code → Download ZIP**.
2. Open **OPEN.html** in the extracted top-level folder in a current desktop browser. This is a single self-contained file. No server, login, plugin, Python installation, API key or network connection is needed after download.
3. Choose **Draft a contract** and review the fictional example. Change the answers and expand **Clause positions** to choose each side's wording. Save a text draft or a studio JSON request. The JSON can be submitted to the Python studio command. Use **Reopen a saved request** to compare the saved answers and clause positions with the current form before loading them. This accepts an unchanged JSON request from the portable edition, up to 64 KiB. No local state is replaced until you choose **Load these answers**.
4. Compare both sides of a negotiating point, check a single unique text replacement or browse research prompts. Treat every example as a starting point for professional review.

If you see source code, a static preview or a blank document, download the file locally instead of using the preview. Confirm its name ends in .html rather than .txt. Open it in your browser. Some managed devices block scripts in local files or restrict downloads. Use a permitted desktop environment. The page never sends inputs over the network. It keeps unsaved drafts in memory until you close or reload the tab. Protect downloaded files and print outputs. Use synthetic material only.

The portable browser edition does not run the Python document engine, store matters or determine legal applicability. Browser validation is a convenience. Use the Python service to validate saved requests. HTML printing is a local browser function and is not a tracked Word export.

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

Run `python tools/build_portable.py` after changes to the trusted catalogue or tools/portable sources. Commit OPEN.html with its source. The test suite checks the bytes with `python tools/build_portable.py --check`. With Playwright and Chromium installed, run `python tools/check_portable_browser.py` to compare 48 rendered drafts with the Python compiler, validate a download and check offline operation. An optional --browser argument selects an existing Chromium executable.
