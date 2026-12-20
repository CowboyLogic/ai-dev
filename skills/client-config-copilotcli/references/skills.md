# Skills Reference

Skills are folders of instructions, scripts, and resources. Copilot injects a skill's `SKILL.md`
when the prompt matches its `description`, or when invoked as `/SKILL-NAME`. All files in the
skill's directory are available to the agent.

## Locations (priority order — first found wins for a duplicate name)

| Location | Scope |
|----------|-------|
| `.github/skills/<name>/SKILL.md` | Project |
| `.agents/skills/<name>/SKILL.md` | Project |
| `.claude/skills/<name>/SKILL.md` | Project (Claude-compatible) |
| Parent directories' `.github/skills/` | Inherited (monorepos) |
| `~/.copilot/skills/<name>/SKILL.md` | Personal |
| `~/.agents/skills/<name>/SKILL.md` | Personal |
| Plugin `skills/` directories | Plugin |
| `COPILOT_SKILLS_DIRS` (comma-separated) and the `skillDirectories` setting | Custom |
| `.github/skills/` under `--add-dir` / `/add-dir` / SDK `additionalDirectories` | Added root (a trust decision: runs with project-skill trust) |
| Bundled with the CLI | Built-in (lowest; overridable by any other source) |
| Org/enterprise remote skills | Remote — listed last in the docs, but not given a rank: the docs say remote skills follow the same name-based priority as local skills, so whether one overrides a built-in with the same name isn't stated. Projected via the AHP relay and fetched on invocation |

The v1.0.129 release notes also report that project skills load from `.copilot/skills/` in trusted
workspaces (release notes only). Its rank relative to the locations above is not verified, so do not infer a
winner for duplicate skill names from it.

The `ignoredSkillsLocations` setting (`string[]`, `~` paths allowed) excludes directories and their
descendants from discovery regardless of which location would surface them.

`~/.claude/skills/` is not a documented location — only the project-level `.claude/skills/` is.
Skill directory names should be lowercase with hyphens. Two plugins with the same skill name
coexist as `/plugin-a/search` and `/plugin-b/search`; the bare name routes to the higher-priority
plugin (skills only — commands keep tier-based dedup).

**Commands** (alternative format): individual `.md` files in `.claude/commands/`; the filename is
the command name; they support `argument-hint`, `description`, `allowed-tools`, and
`disable-model-invocation`. Skills beat commands with the same name.

---

## SKILL.md

```markdown
---
name: image-convert
description: Converts SVG images to PNG. Use when asked to convert SVG files.
allowed-tools: shell
---

When asked to convert an SVG to PNG, run `convert-svg-to-png.sh` from this skill's base
directory, passing the input SVG path as the first argument.
```

### Frontmatter fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Starts with a letter or number; letters, numbers, hyphens, underscores, dots, colons, spaces; max 64 chars. Colons allow namespaced names (`my-plugin:search`). Lowercase-with-hyphens is the documented convention and usually matches the directory |
| `description` | string | Yes | What it does and when to use it; max 1024 chars; drives auto-activation |
| `license` | string | No | Description of the license that applies to the skill |
| `argument-hint` | string | No | Hint shown in the skill picker, e.g. `"[target] [mode]"` |
| `allowed-tools` | string or string[] | No | Tools auto-allowed while the skill is active (comma list or YAML array; `"*"` for all) |
| `user-invocable` | boolean | No | Allow `/SKILL-NAME` (default `true`) |
| `disable-model-invocation` | boolean | No | Prevent automatic invocation (default `false`) |

**v1.0.99 release notes only:** a rule in `allowed-tools` keeps commas that appear inside its
arguments instead of splitting there, and where a list's structure is ambiguous its unscoped rules
now prompt instead of being granted. Prefer a YAML array over a comma list for rules with arguments.

> [!WARNING]
> Only pre-approve `shell` or `bash` in `allowed-tools` for skills (and scripts) you have reviewed
> and trust. It removes the confirmation step for terminal commands.

---

## Using skills

- Automatic: Copilot matches the prompt against `description`.
- Explicit: `Use the /frontend-design skill to ...` or just `/frontend-design`.
- Disable without deleting: `disabledSkills` setting (user or repo), `/skills` toggle, or
  `copilot skill disable NAME`.
- `dynamicRetrieval: { "skills": false }` turns off embeddings-based retrieval for skills.

## Management

### In a session

| Command | Purpose |
|---------|---------|
| `/skills` | Plugins dashboard on the Skills tab (enable/disable) |
| `/skills list` | List available skills |
| `/skills info NAME` | Details, including file location and source plugin |
| `/skills add [--project] <FILE\|URL\|DIRECTORY>` | Add a skill; `--project` scopes a file/URL install to this repo |
| `/skills remove <NAME\|DIRECTORY>` | Remove a skill, or unregister a custom directory |
| `/skills reload` | Reload without restarting |

### In the terminal

```bash
copilot skill list [--json]                  # rows: { name, description, source, path, enabled }
copilot skill add ./my-skill/SKILL.md        # personal (default)
copilot skill add --project ./my-skill/SKILL.md   # into .github/skills (file or URL only)
copilot skill enable my-skill
copilot skill disable my-skill
copilot skill remove my-skill
```

- Adding a **directory** registers it as a custom skill source (no copy). Adding a **file or URL**
  copies it into the personal or project skills directory.
- Only personal/project skills can be removed; plugin and built-in skills can only be disabled.
  v1.0.121 release notes only: `copilot skill remove <name>` deletes project skills found in
  `.agents/skills`, `.claude/skills` and the current directory's `.github/skills`, which can include
  checked-in files you did not add. Run `copilot skill list` and check the path before removing, and
  review `git status` afterwards.
- `gh skill` (GitHub CLI) can also search, install, update, and publish skills.
- The retired `copilot plugins install --skill` / `--skill` flags are replaced by `copilot skill`.

---

## Skills vs custom instructions

| | Skills | Custom instructions |
|---|--------|---------------------|
| Best for | Detailed, task-specific guidance | Rules relevant to almost every task |
| Loaded | When relevant, or `/skill-name` | Always |
| Can bundle scripts | Yes | No |

## Changes in v1.0.106–v1.0.125 (release notes only)

From the github/copilot-cli release notes read on 2026-12-13; not checked against docs.github.com.

- `disabledSkills`, `skills.disable` and `skills.enable` match names in any letter case (v1.0.108);
  a path or URL in a prompt no longer loads a skill named after its first segment (v1.0.108);
  `disabledSkills` entries are excluded from the budget warning and reported skill list in `copilot -p`
  and `--resume` (v1.0.123).
- `SKILL_CHAR_BUDGET` sets the prompt budget for skill info and the CLI warns when skill text is
  shortened or omitted; budget warnings are not repeated within a session (v1.0.123, v1.0.124).
- A warning appears when a selected custom agent's configured skills are missing or fail to load
  (v1.0.108).

## Changes in v1.0.126–v1.0.129 (release notes only)

From the github/copilot-cli release notes read on 2026-12-20; not checked against docs.github.com.

- Project skills load from `.copilot/skills/` in trusted workspaces (v1.0.129). MCP servers load from
  `.copilot/mcp-config.json` in trusted workspaces (v1.0.129; see `mcp.md`).
- Agent Plugins skills with Copilot-specific frontmatter load; unknown frontmatter fields now warn instead
  of skipping the skill (v1.0.129).
