# Codex Agent Creator

Create and troubleshoot custom subagents for OpenAI Codex, defined as standalone TOML files
in `.codex/agents/` or `~/.codex/agents/`.

- **Skill name:** `agent-creator-codex`
- **Source:** [skills/agent-creator-codex](https://github.com/CowboyLogic/ai-dev/tree/main/skills/agent-creator-codex)
- **History:** [CHANGELOG](https://github.com/CowboyLogic/ai-dev/blob/main/skills/agent-creator-codex/CHANGELOG.md)
- **Codex version:** verified against [Codex CLI 0.177.4](https://github.com/openai/codex/releases/tag/rust-v0.177.4) (released 2026-12-12; last verified 2026-12-13)

---

## What it does

A Codex agent has no Markdown body: its instructions are a field in the TOML file. Codex also
delegates only when asked, and it applies only a bounded set of keys from an agent file. The
skill gives an agent a workflow for planning, writing, validating, and testing a Codex agent,
and loads detailed reference material only when the task needs it. It also bundles a script that
stages the upstream Codex documentation and source files for a refresh and tracks which sources
have been reconciled with the reference files.

**Topics covered:**

- The agent file format and its three required fields
- Which keys Codex applies from an agent file, and which it accepts but ignores
- Model and reasoning-effort precedence
- Sandbox, approval, and MCP inheritance from the parent session
- The `[agents]` table and `[agents.<name>]` role tables in `config.toml`
- Built-in `default`, `worker`, and `explorer` agents
- How to trigger delegation
- Symptom-to-cause troubleshooting, based on the messages Codex actually prints
- A validator script for a file or directory of agents

## Where it applies

Use it when an agent writes or debugs custom Codex subagents.

---

## Install

### Using `npx skills` (recommended — works across all agents)

```bash
# Install globally for all detected agents
npx skills add CowboyLogic/ai-dev --skill agent-creator-codex -g

# Install for Codex only
npx skills add CowboyLogic/ai-dev --skill agent-creator-codex --agent codex -g
```

### Verify installation

```bash
npx skills ls -g
```

---

## Related

- [Codex Configuration Manager](client-config-codex.md) — the rest of Codex configuration
- [Claude Code Agent Creator](agent-creator-claudecode.md) — the equivalent skill for Claude Code
- [Copilot Agent Creator](agent-creator-copilot.md) — the equivalent skill for GitHub Copilot
- [OpenCode Agent Creator](agent-creator-opencode.md) — the equivalent skill for OpenCode
