# OpenCode Agent Creator

A skill for creating and configuring custom agents for the [OpenCode CLI](https://opencode.ai).
Its history is in [CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **OpenCode version:** verified against [OpenCode 2.6.6](https://github.com/anomalyco/opencode/tree/v2.6.6) (released 2026-12-20; last verified 2026-12-20)
> and verified against [OpenCode 1.19.6](https://github.com/anomalyco/opencode/tree/v1.19.6) (released 2026-11-17; last verified 2026-12-20)
> The first entry is V2 and the second is V1; their release dates are tag dates. Since the 2.5.1
> refresh the agent-authoring surface changed in one place: the default subagent nesting depth rose
> from one to two (2.6.0); the agents, permissions, and migration docs are otherwise unchanged
> through 2.6.6. V1 1.19.6 is still the newest V1 tag. The Copilot model table in
> `references/models.md` was re-checked against GitHub's supported-models, comparison, and
> retirement pages and the models.dev `github-copilot` catalog on 2026-12-20: Gemini Helium and
> Kimi K3.1 Pro were added, and Gemini 3.8 Flash, Gemini 4 Argon, Grok 4.6, Claude Haiku 4.5
> (annual plans excepted), Claude Fable 5, Kimi K3, and MAI-Code-1.1-Flash were retired. Neither
> binary was run for this check, so V2 notes that were verified on the 2.0.27 binary keep that
> basis. Re-verify when either line ships a new release.

## Overview

OpenCode has two agent formats: native V2, which this skill writes by default, and V1, which it
writes when the user is on V1 or the existing files are V1-shaped. This skill works out which
format applies, then loads only the reference for that version and task. It covers:

| Topic | Coverage |
|---|---|
| Markdown agent files (`.opencode/agents/*.md`), V2 and V1 | Full |
| JSON config (V2 `agents` / V1 `agent` block) | Full |
| Built-in agent customization | Full |
| Permission model (V2 `permissions` array / V1 `permission` map) | Full |
| V1 to V2 agent migration | Agents and permissions only |
| Multi-agent orchestration | Full |
| Model selection, variants, cost gating | Full |
| Config-level policies (`policies`) | Summary |
| OpenCode skills, commands, plugins, MCP servers, providers | Out of scope |

## Scripts

`scripts/update-references.py` is the only script. It uses only the Python standard library and
needs Python 3.10+. It stages the sources listed in `sources.json` and the release notes for each
release line, reports which sources are new or changed, and records which have been reconciled with
the reference files. To refresh the references, ask the agent to update the skill; the procedure is
in [SKILL.md](SKILL.md).

## Official Documentation

| Resource | URL |
|---|---|
| Agents (V2) | <https://opencode.ai/docs/agents/> |
| Permissions (V2) | <https://opencode.ai/docs/permissions/> |
| Models (V2) | <https://opencode.ai/docs/models/> |
| Migrate from V1 | <https://opencode.ai/docs/migrate-v1/> |
| Agents (V1) | <https://opencode.ai/v1/docs/agents/> |
| Permissions (V1) | <https://opencode.ai/v1/docs/permissions/> |
| Models (V1) | <https://opencode.ai/v1/docs/models/> |
