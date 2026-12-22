# Release runbook

Release files are built from a Git commit and never modified in place. This runbook does not authorise a release; a maintainer checks the result.

## Before tagging

1. Confirm the working tree is clean and the branch is reviewed.
2. Update `CHANGELOG.md` and the version in every manifest (`pyproject.toml`, `plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `gemini-extension.json`).
3. Run the full local checks:

   ```sh
   python tools/check_release_docs.py
   PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
   python -m unittest discover -s formal-bridge/tests -v
   CONTRACTREVIEW_REQUIRE_REAL_BINARY=1 python -m unittest discover -s formal-bridge/tests -v
   ```

4. Build and inspect the archive locally:

   ```sh
   python tools/package_release.py --commit HEAD --output-dir dist
   cat dist/*.sha256
   ```

   The script rejects symlinks, unexpected binaries, private paths, corrupt members and version drift. It refuses to overwrite an existing archive or checksum.

## Tag and workflow

Push a signed tag `vX.Y.Z` that matches every manifest. `.github/workflows/release.yml` then:

1. Verifies the tag against manifests, runs tests and the documentation check.
2. Builds the ZIP from the commit, writes SHA-256, generates an SPDX SBOM and attests build provenance.
3. Publishes in a separate job. It refuses to overwrite an existing release asset.

If any step fails, do not work around it by deleting a published asset. Fix the cause and release a new version.

## After release

- Record observed test counts, skipped checks, SBOM result and attestation result.
- State that software checks and synthetic evaluations are not legal approval or host interoperability evidence.
- Keep the restrictive licence in place.
