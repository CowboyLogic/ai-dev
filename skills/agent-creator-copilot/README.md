# Copilot Agent Creator

A skill for creating custom agents for GitHub Copilot: Copilot cloud agent on GitHub.com, GitHub Copilot CLI, VS Code, and other supported IDEs. Its history is in [CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **GitHub Copilot CLI version:** verified against [GitHub Copilot CLI 1.0.125](https://github.com/github/copilot-cli/releases/tag/v1.0.125) (released 2026-12-11; last verified 2026-12-13)
> It was the latest stable release on 2026-12-13, and the npm `latest` dist-tag pointed to it. The
> references were checked against the documentation and release notes only; the CLI binary was
> not run. Release-notes-only labels were re-checked against the docs on 2026-12-20. Sources are
> the docs.github.com Copilot custom-agent and CLI pages, the supported-models page, and the VS
> Code documentation at code.visualstudio.com as published through 2026-10-30; only the GitHub
> custom-agents configuration page was re-read on 2026-12-13. The model roster and retirement
> dates change often. Re-verify when Copilot CLI ships a new release.

## Overview

Custom agents are specialized Copilot configurations defined in `.agent.md` Markdown files called **agent profiles**. They encode a domain role, behavioral instructions, tool access, and optionally a model into a reusable, shareable file, without requiring any extension development.

This skill covers:

- Agent profile format and supported frontmatter properties, with a per-surface compatibility table
- Where to store agent files (repository, user, organization, enterprise, CLI plugins)
- Tools configuration: cross-platform aliases, VS Code tool names (user-defined tool sets are deprecated), MCP namespacing
- Model selection and current model names, including retired models to avoid
- Handoffs and subagents in VS Code, and agent-scoped hooks in VS Code (Local harness) and Copilot CLI
- CLI-only fields (`models`, `modelPolicy`, `reasoningEffort`, `include-custom-instructions`)
- MCP server configuration and secrets for the cloud agent
- Writing effective agent prompts and descriptions
- The Claude agent format for cross-tool compatibility
- Example files:
  - [workspace-agent-example.agent.md](references/workspace-agent-example.agent.md): VS Code workspace agent with a model fallback list, `argument-hint`, and handoffs
  - [user-profile-agent-example.agent.md](references/user-profile-agent-example.agent.md): minimal personal agent
  - [cloud-agent-with-mcp-example.agent.md](references/cloud-agent-with-mcp-example.agent.md): GitHub.com cloud agent with inline MCP server config, a `COPILOT_MCP_` secret, and metadata

## Scripts

`scripts/update-references.py` is the only script. It uses only the Python standard library and needs Python 3.10+. It stages the sources listed in `sources.json` and the release notes for a version window, reports which sources are new or changed, and records which have been reconciled with the reference files. To refresh the references, ask the agent to update the skill; the procedure is in [SKILL.md](SKILL.md).

## Official Documentation

| Resource | URL |
|---|---|
| About custom agents | <https://docs.github.com/en/copilot/concepts/customizations/custom-agents> |
| Create custom agents (cloud agent) | <https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/create-custom-agents> |
| Configuration reference | <https://docs.github.com/en/copilot/reference/custom-agents-configuration> |
| Custom agents for Copilot CLI | <https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli> |
| Custom agents in VS Code | <https://code.visualstudio.com/docs/agent-customization/custom-agents> |
| Custom agent file reference (VS Code) | <https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference> |
| Migrate Copilot customizations in VS Code | <https://code.visualstudio.com/docs/agent-customization/migrate-customizations> |
| Supported AI models | <https://docs.github.com/en/copilot/reference/ai-models/supported-models> |
| Awesome Copilot agents | <https://github.com/github/awesome-copilot/tree/main/agents> |
