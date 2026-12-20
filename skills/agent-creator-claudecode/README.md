# Claude Code Agent Creator

A skill for creating and troubleshooting custom subagents for Claude Code. Its history is in
[CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **Claude Code version:** verified against [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353) (released 2026-12-18; last verified 2026-12-20)
> The release date is the npm publish date. On 2026-12-20 this was the npm `latest` and `next`
> release, with `stable` at 2.1.352. Field behavior comes from
> <https://code.claude.com/docs/en/sub-agents>, with failure behavior from
> <https://code.claude.com/docs/en/errors>, checked against the changelog through 2.1.353. Where
> only the changelog supports a claim (`CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL`,
> `CLAUDE_CODE_SUBAGENT_EFFORT`, a cross-model subagent's default effort level and model
> handling, a subagent's `autoCompactWindow` lowering `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, MCP
> server names containing `__` in `tools`, fork mode defaulting on in `-p`, the Agent SDK, the
> desktop app and VS Code), the reference says so. Re-verify when Claude Code ships a new release.

## Overview

Claude Code silently ignores frontmatter fields it does not recognize and silently skips files
with certain problems, so a typo looks exactly like a working agent. This skill makes those
failures visible and helps write an agent that loads, has the tools and model you intended, and
gets delegated to. It covers:

- Every supported frontmatter field, with allowed values, minimum Claude Code versions, and
  per-scope support (project, user, managed, `--agents` JSON, plugin)
- The conditions under which a file is skipped without notice
- Tools, models and permission modes, and how the parent session can override them
- Hooks, MCP servers, preloaded skills, persistent memory, and worktree isolation in frontmatter
- Symptom-to-cause troubleshooting tables
- Writing effective `description` and prompt bodies for subagents
- Two example agents: a [read-only reviewer](references/read-only-agent-example.md) and a
  [worktree implementer](references/worktree-implementer-example.md) with a `PreToolUse` hook,
  project memory, and a preloaded skill

## Scripts

Both scripts are in `scripts/`. To refresh the references, ask the agent to update the skill; the
procedure is in [SKILL.md](SKILL.md).

| Script | What it does |
|---|---|
| `validate-agent.py` | Checks an agent file or a directory of them. Needs `pyyaml`. It reports missing `name` or `description`, an opening `---` off line 1, `name` values Claude Code skips, YAML that does not parse, unknown and mis-cased fields (with a "did you mean" hint), Copilot and OpenCode fields Claude Code ignores, invalid enum values, `tools` and `disallowedTools` conflicts, over-long names, more than 32 preloaded skills, fields ignored for plugin agents, and duplicate names. It cannot know whether a tool name exists in your build. `--strict` and `--plugin` change what it flags |
| `update-references.py` | Stages the sources listed in `sources.json` and the release notes for a version window, reports which sources are new or changed, and records which have been reconciled with the reference files. Needs Python 3.10+ |

## Official Documentation

| Resource | URL |
|---|---|
| Create custom subagents | <https://code.claude.com/docs/en/sub-agents> |
| Tools reference | <https://code.claude.com/docs/en/tools-reference> |
| Errors reference | <https://code.claude.com/docs/en/errors> |
| Permission modes | <https://code.claude.com/docs/en/permission-modes> |
| Hooks | <https://code.claude.com/docs/en/hooks> |
