# Agent workflow setup

Use the coordinator and protocol in `knowledge/agents/HANDOFF_PROTOCOL.md`. The host-neutral planner, `python3 -m contract_intelligence plan-agents examples/formal/agent_plan.json`, returns ordered role waves, source IDs and gaps. It is a deterministic plan; it does not invoke a model, validate legal work or contact anyone. Each host must actually launch and collect the roles using its supported agent tools, subject to authorisation and confidentiality controls.

Five role definitions are provided under `.codex/agents/` for project-scoped Codex agents and `agents/` for Claude Code plugin agents. They cover intake, risk, drafting, execution and quality review. Claude role definitions request only Read, Glob and Grep; these restrictions do not replace the host's permissions or confidentiality policy. Codex roles inherit the parent's permissions. A coordinator should pass the actual scope, role, jurisdiction, source versions, locators, missing evidence and task; validate each handoff, preserve disagreements, and require human decisions. The QA role is independent only where a separate authorised reviewer actually performed it.

[Codex subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [Claude Code subagent documentation](https://code.claude.com/docs/en/sub-agents) describe host configuration. Copying a role file or obtaining a syntactically valid manifest does not demonstrate runtime discovery or independent review.

## Test status

Five Codex TOML files were parsed locally with Python 3.12, and five Claude role frontmatters were parsed as YAML with required fields checked. Claude Code 2.1.78 validated the plugin manifest with an author warning; its `validate agents` command did not validate the agent directory, and Claude CLI reported no active login. No live Codex or Claude agent dispatch was verified. ChatGPT plugin discovery was not tested. Use only fictional material for a first end-to-end test and record host version, actual role identifiers, results and evidence separately.
