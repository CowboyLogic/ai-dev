# Agent Skills

Structured instruction sets that give AI agents specialized domain knowledge and workflows.
Skills follow the [Agent Skills open standard](https://agentskills.io) and are installable
across all major agent tools using `npx skills`.

All skill files live at the root of the repository under
[`skills/`](https://github.com/CowboyLogic/ai-dev/tree/main/skills).

---

## Installing Skills

### Using `npx skills` (recommended — works across all agents)

```bash
# Install a specific skill globally for all detected agents
npx skills add CowboyLogic/ai-dev --skill <skill-name> -g

# Install for a specific agent only
npx skills add CowboyLogic/ai-dev --skill <skill-name> --agent <agent> -g

# Preview available skills without installing
npx skills add CowboyLogic/ai-dev -g -l

# List all installed skills
npx skills ls -g
```

### Using `gh copilot` (Copilot CLI only)

```bash
# Install a specific skill
gh copilot skill install CowboyLogic/ai-dev/skills/<skill-name>

# Browse all skills
gh copilot skill list CowboyLogic/ai-dev
```

---

## Core Skills

### About-Me Skill Creator

Create a private `about-me` skill containing durable personal context — background,
tooling, constraints, and how much autonomy you want — for agents to load each session.
The conversational wizard drafts the profile and writes it to a user-selected location,
defaulting to `~/.claude/skills/about-me`.

The generated `about-me` profile is personal and is not meant to be committed. It is
used by the [Lane Topology](../agents/lane-topology.md) Conductor as step one of every
session.

[Skill Overview](about-me-skill-creator.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/about-me-skill-creator)

---

### Google Style Docs

Write technical documentation following the Google Developer Documentation Style Guide.
Covers voice and tone, sentence structure, code samples, cross-references, and all
formatting conventions from Google's published standard.

[Skill Overview](google-style-docs.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/google-style-docs)

---

### Git Commit Messages

Write descriptive yet concise git commit messages following the Conventional Commits specification.
Covers type selection, scope notation, subject line rules, and multi-paragraph body formatting.

[Skill Overview](git-commit-messages.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/git-commit-messages)

---

### Handoff

Carry task state from one Claude Code session to the next. `/handoff` writes a short,
curated file of what is half done and what comes next, and a `SessionStart` hook loads it
into a fresh session instead of re-reading a long transcript.

[Skill Overview](handoff.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/handoff)

---

### Skill Router

Keep hundreds of skills installed without loading every description into every session.
The skills live in a library directory that no harness scans, and the router searches it
and returns the directory of the skill that fits the task. When it has none, it searches
GitHub and offers what it finds. It also installs skills into the library after you approve
their source, and updates and removes them.

[Skill Overview](skill-router.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/skill-router)

---

## Development Skills

### Docker Image Management

Build, tag, push, and manage Docker images across registries. Covers Dockerfile best practices,
multi-stage builds, docker-compose patterns, registry authentication, and image lifecycle management.

[Skill Overview](docker-image-management.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/docker-image-management)

---

### MkDocs Site Management

Build and maintain MkDocs documentation sites. Covers `mkdocs.yml` configuration, nav structure,
Material theme features, build validation, and resolving common build errors and warnings.

[Skill Overview](mkdocs-site-management.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/mkdocs-site-management)

---

### Markdownlint Validator

Validate and fix Markdown files against markdownlint rules. Covers rule reference, configuration
options, integration with VS Code and CI, and automated fix workflows.

[Skill Overview](markdownlint-validator.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/markdownlint-validator)

---

## Copilot / VS Code Skills

### Copilot Agent Creator {#copilot-agent-creator}

Create custom `.agent.md` files for GitHub Copilot across VS Code, the Copilot CLI, and the
GitHub.com cloud agent. Covers frontmatter schema and per-surface compatibility, tool aliases
and VS Code tool names, current model selection, handoffs, hooks, and MCP servers. Includes
working examples for workspace agents, user-profile agents, and cloud agents with MCP.

[Skill Overview](agent-creator-copilot.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/agent-creator-copilot)

---

### Copilot Instruction Creator

Create custom instructions that tailor Copilot's behavior at the personal, repository, and
organization level. Covers `copilot-instructions.md`, path-specific `.instructions.md` files with
`applyTo` and `excludeAgent` frontmatter, `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` agent instructions,
precedence, and per-surface support.

[Skill Overview](copilot-instruction-creator.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/copilot-instruction-creator)

---

## AI Platform Skills

### Claude Code Agent Creator

Create and troubleshoot custom subagents for Claude Code. Covers every frontmatter field with
allowed values and version requirements, the conditions under which Claude Code silently skips
a file or ignores a field, tool and permission behavior, hooks, MCP servers, memory, and
worktree isolation. Includes a validator script and symptom-to-cause troubleshooting tables.

[Skill Overview](agent-creator-claudecode.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/agent-creator-claudecode)

---

### OpenCode Agent Creator

Create custom agent definitions for the OpenCode CLI, in native V2 format by default with V1
still supported. Covers the agent configuration schema, V1 → V2 migration, model and variant
selection, ordered permission rules, and subagent patterns.

[Skill Overview](agent-creator-opencode.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/agent-creator-opencode)

---

### Codex Agent Creator

Create and troubleshoot custom subagents for OpenAI Codex, defined as standalone TOML files.
Covers the required fields, model and sandbox settings, the `[agents]` table in `config.toml`,
how delegation is triggered, and why parent runtime settings override an agent file. Includes a
validator script and symptom-to-cause troubleshooting tables.

[Skill Overview](agent-creator-codex.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/agent-creator-codex)

---

### Copilot Worker

Run GitHub Copilot as a worker from Claude Code. Research and review run read-only
in the current checkout; implementation runs in a throwaway Git worktree. Each mode has
its own default model, and every run leaves a result record for the parent agent to
verify.

[Skill Overview](copilot-worker.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/copilot-worker)

---

## AI Client Configuration Skills

### Claude Code Configuration Manager

Manage and maintain `~/.claude/settings.json` and all Claude Code configuration files.
Covers permissions, hooks, MCP servers, environment variables, model settings,
sandbox configuration, and auto mode.

[Skill Overview](client-config-claudecode.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/client-config-claudecode)

> [!NOTE]
> When using a newer Claude model for configuring Claude Code, this skill has marginal value.

---

### Codex Configuration Manager

Manage OpenAI Codex CLI configuration — `config.toml` and the project `.codex/` layer,
sandbox and approval settings, permission profiles and rules, MCP servers, hooks, skills,
plugins, model providers, and `AGENTS.md`. Covers project trust, profiles, authentication,
and admin-enforced `requirements.toml`.

[Skill Overview](client-config-codex.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/client-config-codex)

---

### Copilot Configuration Manager

Manage GitHub Copilot CLI configuration files — `settings.json`, `config.json`,
`permissions-config.json`, `mcp-config.json`, `lsp-config.json`, hooks, skills, custom agents,
plugins, and custom instructions. Covers trusted folders, tool permissions and sandboxing,
MCP and LSP servers, BYOK models, and authentication.

[Skill Overview](client-config-copilotcli.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/client-config-copilotcli)

---

> [!NOTE]
> The Gemini CLI Configuration Manager skill was removed following Google's [announcement that Gemini CLI is being replaced by Antigravity CLI for unpaid-tier and Google One users](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

---

### OpenCode Configuration Manager

Manage opencode configuration files for OpenCode V2 and V1 — `opencode.json`, `cli.json`
(V2) or `tui.json` (V1), providers, agents, MCP servers, permissions, plugins, keybinds,
themes, formatters, and custom commands, plus V1 → V2 migration.

[Skill Overview](client-config-opencode.md) · [View on GitHub](https://github.com/CowboyLogic/ai-dev/tree/main/skills/client-config-opencode)

---

## Skill Structure

Each skill directory contains:

- **`SKILL.md`** — Main instruction file with YAML frontmatter and detailed guidance
- **`README.md`** — Human-readable overview (most skills)
- **`references/`** — Supporting reference material, schemas, and examples (where applicable)
- **`scripts/`** — Validation tools and utilities (where applicable)

The `agent-creator-*` and `client-config-*` families also follow the
[skill family standards](https://github.com/CowboyLogic/ai-dev/blob/main/.agents/skills/skill-family-standards/SKILL.md).

---

## Additional Resources

- [Agent Skills Open Standard](https://agentskills.io) — Official specification
- [The Complete Guide to Building Skills for Claude](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Anthropic's guide (applies broadly to other agents too)
