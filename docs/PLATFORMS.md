# Platform setup

Use the full repository, including `core/`, `knowledge/` and `templates/`, with `skills/`; copying a single skill folder will leave referenced guidance unavailable. If links cannot be opened, request the full package and describe the missing material. Do not claim successful installation without a host-specific test.

- **ChatGPT:** attach the full package or supply the router skill and relevant referenced files in an approved workspace. Product features and data controls vary; an uploaded ZIP is not proof of plugin installation.
- **Codex:** the root `plugin.json` follows the portable Agent Plugins layout; `.codex-plugin/plugin.json` is the compatibility manifest. Follow [OpenAI packaging guidance](https://developers.openai.com/plugins/build/plugins) for the target host and test discovery. For a repository workspace, `AGENTS.md` is the entrypoint.
- **Claude Code:** `.claude-plugin/plugin.json` and `skills/` provide a plugin-shaped layout; `CLAUDE.md` is the workspace entrypoint. Test using your specific Claude Code version and its current documentation.
- **Other assistants:** provide the skill and referenced files manually, or adapt to the host's documented discovery format. No universal plugin compatibility is claimed.

Do not upload live matters unless authorised and the host's confidentiality, privilege, retention and access controls are approved. Keep real contracts and output outside the public repository.

## Local checks

Claude Code 2.1.78: `claude plugin validate .` passed with an author-attribution warning. Codex CLI 0.142.3 was present, but no isolated install/discovery test was completed. ChatGPT plugin installation and actual end-to-end execution have not been verified. Manifest validation does not prove skill loading, runtime access to referenced files or output quality.
