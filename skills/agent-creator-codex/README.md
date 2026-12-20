# Codex Agent Creator

A skill for creating and troubleshooting custom subagents for OpenAI Codex. Its history is in
[CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **Codex CLI version:** verified against [Codex CLI 0.177.4](https://github.com/openai/codex/releases/tag/rust-v0.177.4) (released 2026-12-12; last verified 2026-12-13)
> It was the latest stable release when the skill was last reviewed. Role-file behavior comes from
> the Codex source at tag `rust-v0.166.0`, compared with `rust-v0.163.0` (the last tag whose CLI
> was run), and from running `codex doctor` on 0.163.0. The 0.167.0-0.177.4 release notes list no
> custom-agent role-file changes; they add multi-agent V3 `stop_agent` and `send_message` and
> deprecate `features.multi_agent` in favor of `agents.enabled`, though the published docs still
> list it as Stable on 2026-12-20. The source was not re-read at those tags and the binaries were
> not run. Re-verify when Codex ships a new release.

## Overview

Codex custom agents are standalone TOML files, and Codex applies only part of what a role file
says. An agent answering from memory tends to carry over Claude Code or Copilot fields that Codex
rejects or ignores. This skill separates the keys a role file can set from the ones it cannot,
and walks through writing an agent that loads and gets used. It covers:

- The agent file format and its three required fields
- The bounded set of keys a role file can set, and the keys Codex accepts but ignores
- The `[agents]` table and `[agents.<name>]` roles
- Built-in `default`, `worker`, and `explorer` agents and how to override them
- Model and reasoning-effort precedence
- Sandbox, approval, and MCP inheritance from the parent, and how to get a read-only agent
- How delegation is triggered
- Symptom-to-cause troubleshooting
- Complete example files: a reviewer, an implementer, an MCP-dependent researcher, a
  capability-disabling role, a `config.toml` role, and an `AGENTS.md` delegation rule, in
  [agent-examples.md](references/agent-examples.md)

## Scripts

Both scripts are in `scripts/` and use only the Python standard library. To refresh the
references, ask the agent to update the skill; the procedure is in [SKILL.md](SKILL.md).

| Script | What it does |
|---|---|
| `validate-agent.py` | Checks an agent TOML file or a directory of them, recursively. Needs Python 3.11+. It reports TOML that does not parse, missing or blank required fields, fields from other clients, misspelled or mis-cased keys, duplicate names, filename and `name` mismatches, and keys Codex accepts but ignores in a role file. It cannot know which models your account can use. `--strict` makes warnings fail |
| `update-references.py` | Stages the sources listed in `sources.json` and the release notes for a version window, reports which sources are new or changed, and records which have been reconciled with the reference files. Needs Python 3.10+ |

## Official Documentation

| Resource | URL |
|---|---|
| Subagents | <https://learn.chatgpt.com/docs/agent-configuration/subagents> |
| Config reference | <https://learn.chatgpt.com/docs/config-file/config-reference> |
