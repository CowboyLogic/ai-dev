# Agent Skills

This directory contains documentation for Agent Skills available in this repository. Agent Skills are specialized instruction sets that enhance AI assistants' capabilities for specific development tasks and workflows.

## What are Agent Skills?

Agent Skills are structured collections of instructions, templates, examples, and resources that teach AI agents how to perform specialized tasks more effectively. They follow the [Agent Skills open standard](https://agentskills.io) and enable agents to:

- Access domain-specific knowledge and best practices
- Follow established workflows and conventions
- Use project-specific tools and configurations
- Generate code and documentation with higher accuracy
- Maintain consistency across team development efforts

## Available Skills

### Core Skills

- **[About-Me Skill Creator](about-me-skill-creator/README.md)** - Create a private personal-context skill through a conversational wizard
- **[Google Style Docs](google-style-docs/README.md)** - Write technical documentation following Google's Developer Documentation Style Guide
- **[Handoff](handoff/README.md)** - Carry task state from one Claude Code session to the next with a `/handoff` command and a `SessionStart` hook
- **[Skill Router](skill-router/README.md)** - Find an installed skill in a library kept outside the harness's discovery path, so hundreds of skills cost one description per session, search GitHub for a skill the library lacks, and install, update, and remove the skills in that library
- **[Copilot Agent Creator](agent-creator-copilot/README.md)** - Create custom agents for GitHub Copilot in VS Code, the Copilot CLI, and the cloud agent
- **[Copilot Instruction Creator](copilot-instruction-creator/README.md)** - Create custom instructions to tailor GitHub Copilot responses

### Development Skills

- **[Git Commit Messages](git-commit-messages/README.md)** - Write descriptive yet succinct git commit messages
- **[Docker Image Management](docker-image-management/README.md)** - Build, manage, and publish Docker images
- **[MkDocs Site Management](mkdocs-site-management/README.md)** - Build and maintain MkDocs documentation sites
- **[Markdownlint Validator](markdownlint-validator/SKILL.md)** - Identify and fix Markdown formatting violations

### AI Platform Skills

- **[Claude Code Agent Creator](agent-creator-claudecode/README.md)** - Create and troubleshoot custom subagents for Claude Code, with a complete frontmatter reference and validator
- **[OpenCode Agent Creator](agent-creator-opencode/README.md)** - Create custom agents for the OpenCode CLI (V2 native, V1 supported)
- **[Codex Agent Creator](agent-creator-codex/README.md)** - Create and troubleshoot custom subagents for OpenAI Codex (TOML files), with a config reference and validator
- **[Copilot Worker](copilot-worker/README.md)** - Run GitHub Copilot as a research, review, or implementation worker from Claude Code

### AI Client Configuration Skills

- **[Claude Code Configuration Manager](client-config-claudecode/SKILL.md)** - Manage and maintain `~/.claude/settings.json` and all Claude Code configuration files
- **[Codex Configuration Manager](client-config-codex/SKILL.md)** - Manage OpenAI Codex CLI configuration files including `config.toml`, sandbox and approvals, rules, MCP servers, hooks, skills, plugins, and `AGENTS.md`
- **[Copilot Configuration Manager](client-config-copilotcli/SKILL.md)** - Manage GitHub Copilot CLI configuration files including `settings.json`, permissions, MCP and LSP servers, hooks, agents, plugins, and custom instructions
- **[OpenCode Configuration Manager](client-config-opencode/SKILL.md)** - Manage opencode V2 and V1 configuration files including `opencode.json`, `cli.json`, providers, agents, MCP servers, and permissions

## Skill Structure

Each skill directory typically contains:

- **`SKILL.md`** - Main instruction file with YAML frontmatter and detailed guidance
- **`README.md`** - Human-readable overview and usage examples
- **Templates and examples** - Code samples, configuration files, and reference implementations
- **Supporting scripts** - Validation tools, generators, and utilities

The `agent-creator-*` and `client-config-*` families also follow the
[skill family standards](https://github.com/CowboyLogic/ai-dev/blob/main/.agents/skills/skill-family-standards/SKILL.md).

## Using Skills

Skills are automatically discovered by AI agents when working in this repository. You can also:

1. **Reference skills explicitly** - Ask agents to "use the [skill name] skill" for specific tasks
2. **Browse skill documentation** - Read the README.md and SKILL.md files for detailed guidance
3. **Apply skill templates** - Use provided templates and examples as starting points

## Contributing Skills

To add new skills to this repository:

1. Follow the [Agent Skills standard](https://agentskills.io)
2. Use the [Skill Creator skill](https://github.com/anthropics/skills/tree/main/skills/skill-creator) to generate it
3. Add the definition under `skills/<skill-name>/`
4. Add the skill to `docs/skills/index.md` and `cerebro-catalog.yaml`
5. Run `python scripts/validate_artifact_sync.py`

> [!TIP]
> **Want to create a new skill?** Anthropic publishes their own [Skill Creator skill](https://github.com/anthropics/skills/tree/main/skills/skill-creator) on GitHub — you can use it directly to generate new skills. It's also a great example of how well-crafted skills are structured.

## Additional Resources

- [Agent Skills Open Standard](https://agentskills.io) - Official specification and documentation
- [GitHub Copilot Skills](https://docs.github.com/en/copilot/using-github-copilot/using-extensions-to-integrate-external-tools-with-copilot) - Copilot-specific skill integration
- [Claude Skills Documentation](https://docs.anthropic.com/claude/docs/skills) - Claude-specific skill usage
- [The Complete Guide to Building Skill for Claude](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) - Anthropic's complete guide for building skills for Claude. These also work with other GenAI agents! Must read!

## Repository Structure

```text
skills/                    # Authoritative, installable skill definitions
├── <skill-name>/
│   ├── SKILL.md           # Required instruction and frontmatter
│   ├── README.md          # Human-readable overview, when provided
│   ├── references/        # Supporting reference material, when provided
│   └── scripts/           # Skill-specific utilities, when provided
└── README.md              # This catalog

docs/skills/               # Published catalog and selected overview pages
├── index.md
└── client-config-*.md
```
