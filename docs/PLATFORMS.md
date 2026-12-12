# Using with AI platforms

The canonical instruction is `skills/contract-intelligence/SKILL.md`; it references `docs/WORKFLOW.md`. Keep both available together.

- **ChatGPT and other assistants:** where supported, attach or paste both files and ask the assistant to follow them. Product capabilities, upload limits and data-handling settings vary by account and change over time. Verify the applicable configuration before use.
- **Claude and coding assistants:** open the repository in an environment that reads `CLAUDE.md` or `AGENTS.md`, or explicitly instruct the assistant to read the skill and workflow. Automatic discovery depends on the host and configuration.
- **Plugin-capable hosts:** this package contains a minimal Codex-style manifest and a Claude plugin manifest with a skill directory. Installation and discovery have not been verified in every host. Follow the host's current documentation and test the workflow before use.

Public repository content is visible to others. Keep client documents, contracts, outputs, credentials and private instructions in approved private storage; `.gitignore` alone cannot prevent accidental disclosure.
