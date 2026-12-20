---
name: agent-creator-opencode
description: Guide for creating custom agents for the OpenCode CLI, V2 (default) and V1. Use this skill whenever a user wants to build, configure, convert, or modify an OpenCode agent — including writing agent Markdown files, configuring agents in opencode.json, setting up permissions, migrating V1 agents to V2, designing primary/subagent workflows, or structuring multi-agent orchestration patterns. ALWAYS load this skill before working on OpenCode agent files.
license: MIT
---

# OpenCode Agent Creator

Custom OpenCode agents combine a system prompt, model, permissions, and display
details into a named assistant profile. They are defined as Markdown files or as
entries in `opencode.json(c)`.

Basis: OpenCode 2.6.6, last verified 2026-12-20.

Basis: OpenCode 1.19.6, last verified 2026-12-20.

## When to Use This Skill

- Writing a new `.md` agent file for OpenCode
- Configuring agents in `opencode.json(c)` (`agents` in V2, `agent` in V1)
- Converting V1 agent definitions to native V2
- Designing subagent workflows and delegation patterns
- Setting up fine-grained tool permissions
- Choosing models and model variants for specialized agents

Out of scope: OpenCode skills, commands, plugins, MCP servers and providers. Use
`client-config-opencode` for those.

---

## Step 0 — Pick the format version

**Native V2 is the default output.** Produce V1 only when:

- The user says they are on OpenCode V1, or
- The existing config or agent files the new agent sits beside are V1-shaped.

Detect the shape from what is already there:

| V1 signals | V2 signals |
|---|---|
| `agent` map, `prompt`, `permission` map, `disable`, `variant`, `temperature`, `top_p`, `maxSteps`, `tools`, `bash` / `task` keys | `agents` map, `system`, `permissions` array of `{action, resource, effect}`, `disabled`, `model: ...#variant`, `request`, `shell` / `subagent` actions |

> [!IMPORTANT]
> Each agent must be **entirely one format**. V2 tolerates V1 and V2 fields side
> by side at the top level of a config file, but it does not infer formats inside
> an individual agent. Never mix `permission` with `permissions`, or `prompt` with
> `system`, in one agent. V1 cannot read native V2 files, so do not convert files
> a V1 install still uses.

If the user asks to convert V1 agents, load `references/v2/migration.md`.

---

## Quick Decision Guide

| Goal | Approach |
|---|---|
| User-selectable main agent | `mode: primary` (V2 default for a new custom agent) |
| Specialist launched by another agent | `mode: subagent` |
| Works both ways | `mode: all` (V1 default when `mode` is omitted) |
| Shared across all projects | `~/.config/opencode/agents/<name>.md` |
| Scoped to one project | `.opencode/agents/<name>.md` |
| Customizing a built-in agent | Config entry with the built-in's ID |

**Always set `mode` explicitly** — the default differs between V1 (`all`) and
V2 (`primary`).

---

## V2 Agent File Format

This is the default output. Markdown — frontmatter holds the fields, the body is the system prompt:

```markdown
---
description: Reviews code for quality and best practices. Does not modify files.
mode: subagent
model: github-copilot/claude-sonnet-5
permissions:
  # Catch-all deny first: V2 starts from allow-all, so unlisted actions
  # (subagent, skill, web, question, shell) would otherwise stay open.
  - action: "*"
    resource: "*"
    effect: deny
  - action: read
    resource: "*"
    effect: allow
  - action: glob
    resource: "*"
    effect: allow
  - action: grep
    resource: "*"
    effect: allow
  - action: shell
    resource: "git diff *"
    effect: allow
---

You are a code reviewer. Focus on security, performance, and maintainability.
Provide specific, actionable feedback. Do not make changes.
```

JSON/JSONC — under `agents`, with the prompt in `system`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "agents": {
    "code-reviewer": {
      "description": "Reviews code for quality and best practices",
      "mode": "subagent",
      "model": "github-copilot/claude-sonnet-5",
      "system": "You are a code reviewer. Do not make changes.",
      "permissions": [
        { "action": "*", "resource": "*", "effect": "deny" },
        { "action": "read", "resource": "*", "effect": "allow" },
        { "action": "glob", "resource": "*", "effect": "allow" },
        { "action": "grep", "resource": "*", "effect": "allow" }
      ]
    }
  }
}
```

V2 essentials (details in `references/v2/`):

- Fields: `description`, `mode`, `model` (`provider/model#variant`), `system`
  (JSON only), `permissions`, `steps`, `hidden`, `color` (six-digit hex),
  `disabled`, `request`.
- `permissions` is an ordered list; **last match wins**; put broad rules first.
  Actions include `read`, `edit` (covers write and patch), `glob`, `grep`,
  `shell`, `subagent`, `skill`, `question`, `webfetch`, `websearch`,
  `external_directory`, and `<server>_<tool>` for MCP tools.
- Per-agent `temperature` / `top_p` / provider options go in `request.body`, but
  V2 **does not send `request` yet**. Use a model variant instead.
- `hidden: true` also removes the agent from the subagent catalog. Do not hide a
  subagent an orchestrator must discover.
- Built-ins: `build`, `plan` (primary); `general`, `explore` (subagent). No
  `scout` in V2.

## V1 Agent File Format

Write this only when V1 is required (Step 0).

```markdown
---
description: Reviews code for quality and best practices. Does not modify files.
mode: subagent
model: anthropic/claude-sonnet-5
temperature: 0.1
permission:
  "*": deny          # default for every tool; specific keys below override it
  read: allow
  glob: allow
  grep: allow
  list: allow
  bash:
    "*": deny
    "git diff*": allow
---

You are a code reviewer. Provide specific, actionable feedback. Do not make changes.
```

V1 JSON uses `agent.<name>` with `prompt` (supports `{file:./path}` relative to
the config file). V1 permission keys are `bash`, `task`, `edit`, and so on, in a
map; `tools` is deprecated. Built-ins: `build`, `plan`, `general`, `explore`,
`scout`. Details in `references/v1/`.

---

## Where Agent Files Live

| Scope | Location |
|---|---|
| Global | `~/.config/opencode/agents/<name>.md` |
| Project | `.opencode/agents/<name>.md` |
| Config entry | `agents.<id>` (V2) or `agent.<id>` (V1) in `opencode.json(c)` |

- Project is for repo-specific agents, global for personal tools.
- The file name (V2: path relative to `agents/`) becomes the agent ID; use lowercase kebab-case.
- V2 only: a string `name` frontmatter field overrides that ID, and any `agents.<id>` config
  entry must then use the same ID to merge with the file, so omit `name` unless you need a
  different ID (`references/v2/agents.md`).

---

## Writing the description

The model uses `description` to choose subagents, so write a precise one for every subagent.
State the specialty and what the agent does not do. Vague descriptions cause the wrong
subagent to be launched. Details are in `references/v2/agents.md` (V2) and
`references/v1/properties.md` (V1).

---

## Writing the Prompt

- **Role first**: "You are a database migration specialist."
- **Explicit negatives**: "Do not create files. Do not run migrations automatically."
- **Output format**: Describe what a good response looks like
- **Scope creep prevention**: State what is out of scope
- In V2, project instructions (`AGENTS.md`), skills, and references are still
  added when an agent sets its own prompt, so do not repeat repo rules in the
  agent. V2 reads `AGENTS.md`, and since 2.3.2 falls back to `CLAUDE.md` in a directory that has no `AGENTS.md`

---

## Creating an Agent: Step-by-Step

### Step 1 — Decide version, mode, and scope

- Version: Step 0 above.
- Primary: the main agent for a session. Subagent: runs in a child session,
  launched by another agent (V2 `subagent` tool, V1 Task tool or `@mention`).
- Scope and ID: see [Where Agent Files Live](#where-agent-files-live).

### Step 2 — Write the prompt

Follow [Writing the Prompt](#writing-the-prompt).

- Open with one sentence stating the agent's role
- List what the agent does and what it does NOT do
- Be specific about output format and behavior constraints
- Aim for under 2000 tokens
- Write a precise `description` (see [Writing the description](#writing-the-description))

### Step 3 — Configure permissions

- Start restrictive with a catch-all deny (V2: `action: "*"`, `resource: "*"`;
  V1: `"*": deny`), then allow only the actions the role needs. Denying just
  `edit` and `shell` is not restrictive: both formats still allow any action no
  rule mentions, including `subagent` (V1: `task`), `skill`, `question`,
  `webfetch`, and `websearch`
- Use per-command shell rules for surgical control; a V2 pattern ending in
  `" *"` also matches the bare command
- For orchestrators, deny `subagent` (V1: `task`) with `"*"` first, then allow
  specific agent IDs
- Subagents cannot launch subagents at the default nesting depth of one (V1, and V2 through 2.5.1). V2 2.6.0 raised the default to two: a subagent such as `general` can launch its own subagents, which cannot launch more, and `explore` cannot launch any

### Step 4 — Choose the model (required unless told otherwise)

- **Always set an explicit `model`** unless the user asks to omit it and inherit
- Match the model to the role (see `references/models.md`); lighter models for
  cheap subagents, stronger ones for coding, orchestration, and deep reasoning
- **Never auto-select extreme-cost models** (Opus fast mode, Fable, and others
  listed in `references/models.md`) without explicit user cost acceptance
- V2: only add `#variant` if that variant exists for the model; an unknown
  variant is an error

### Step 5 — Create the file

- Markdown: `.opencode/agents/<kebab-case-name>.md`
- Do not add a `system` (V2) or `prompt` (V1) field to Markdown frontmatter; the
  body is the prompt

### Step 6 — Test it

- V2: start OpenCode in the project, confirm the agent is listed and its model
  resolves (`/models`), then ask the primary agent to use the subagent
- V1: `opencode agent create` scaffolds interactively; invoke with `@agent-name`

---

## Security Considerations

- **Least privilege.** Start every agent from a catch-all deny (V2: `action: "*"`,
  `resource: "*"`; V1: `"*": deny`) and allow only what the role needs. Denying just `edit`
  and `shell` leaves every other action open (Step 3).
- **Orchestrators.** Deny `subagent` (V1: `task`) with `"*"` first, then allow specific agent
  IDs, so an orchestrator launches only the agents you named.
- **Cost.** Do not select an extreme-cost model without the user's explicit acceptance (Step 4).
- **Shared agents.** Read the prompt and permissions of any agent file you did not write
  before committing or running it. An agent carries the permissions its file grants.
- **Secrets.** Do not put credentials in an agent file or its prompt.

---

## Reference Files

Do **not** load every reference up front. Pick by version and task:

| Task | V2 (default) | V1 |
|---|---|---|
| Fields, types, defaults, locations, built-ins | `references/v2/agents.md` | `references/v1/properties.md` |
| Permission rules, actions, defaults, external dirs | `references/v2/permissions.md` | `references/v1/permissions.md` |
| Full working agent templates | `references/v2/examples.md` | `references/v1/examples.md` |
| Converting V1 agents to V2 | `references/v2/migration.md` | — |
| Model IDs, variants, cost gating (both versions) | `references/models.md` | `references/models.md` |

---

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

---

## Self-update procedure

<!-- self-update:start -->

When the user asks you to **update**, **refresh** or **sync** this skill, work from the
skill folder. `sources.json` lists the sources each reference file is built from and the
release lines to read. The script needs Python 3.10 or later and network access.

1. **Fetch.** Run `python scripts/update-references.py fetch`. It must exit 0. A run with
   any failed URL keeps nothing and records nothing, so never work from a partial set. The
   script prints the path of the coverage report, `coverage.md`.
2. **Release notes.** For each line under `release_notes` in `sources.json` that has a
   stable release newer than this skill's recorded basis, run
   `python scripts/update-references.py release-notes --line <name> --from <basis> --to <version>`.
   It must exit 0. It fails when a published release in the window has no notes, or when the
   line's `inventory` of releases cannot be read. If it fails, stop and report why. Never
   substitute a summarizing web fetch.
3. **Read.** Open `coverage.md`. Read the staged body of each `new` or `changed` source in
   full, alongside every reference file it feeds, and read the staged release notes. The
   index feeds no reference file; use it to find pages `sources.json` doesn't cover yet.
4. **Update.** Update each affected reference file, or decide that no change is needed. Keep
   the existing structure and style, and change only what the sources change.
5. **Reconcile.** Reconciliation is recorded for each reference file a source feeds, and for
   the index, so `coverage.md` lists what is still unreconciled for each source. A new
   mapping, or a changed `covers` text, makes a source `changed` again. Once step 4 is done
   for a reference file and all of its sources, run
   `python scripts/update-references.py reconcile --ref references/<file>.md`. It marks only
   that file's mapping, so a shared source stays unreconciled for its other files.
   `reconcile --url <url>...` marks every mapping of a source, so use it for the index, and
   only for a source whose mappings are all done.
6. **Label.** Label a claim that rests on release notes alone inline, in the format the
   reference files already use, with the version that introduced it.
7. **Record.** Update the version basis and verification date in `README.md`, and in
   `SKILL.md` where it states them, and add a `CHANGELOG.md` entry.
8. **Report.** Run `python scripts/update-references.py report`, delete the staging folder
   that holds `coverage.md`, and tell the user what changed and which sources are still
   unreconciled.

<!-- self-update:end -->

### Client-specific checks

- `release_notes` carries the same `v1` and `v2` release lines as the `client-config-opencode`
  skill, so this skill can refresh on its own. Each line has its own basis.
- Keep the V1 and V2 split. V1 sources are under `opencode.ai/v1/docs/`; `opencode.ai/docs/`
  serves V2. The index lists V2 pages.
- `https://models.dev/api.json` is several megabytes. Don't read it in full: look up the
  providers and model IDs that `references/models.md` names.
- Files listed under `authored` in `sources.json` have no upstream page, so no fetch flags
  them. Check them against every change you make to a mapped reference.
