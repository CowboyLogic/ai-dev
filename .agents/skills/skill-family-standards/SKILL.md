---
name: skill-family-standards
description: What a skill in the agent-creator-* or client-config-* family of CowboyLogic/ai-dev must contain. Use when adding, editing, refreshing or reviewing one of those skills.
---

# Skill family standards

This repository publishes two families of skills, `agent-creator-*` and `client-config-*`.
Skills in one family do the same job for different clients, so they share an outline. This
is a repository maintenance skill, not an installable artifact.

[standard.yaml](standard.yaml) holds the exact requirements: frontmatter keys, files,
heading patterns, topics, script roles and exceptions.
`python scripts/validate_artifact_sync.py` enforces it. This file says what each
requirement is for. Where the two disagree, `standard.yaml` wins.

Rules that live elsewhere and are not repeated here:

- Repository layout, `docs/` synchronization and git workflow: [AGENTS.md](../../../AGENTS.md).
- The `sources.json` schema and the fetch script:
  [update_references.py](../../../scripts/update_references.py). The self-update block in the
  `client-config-*` skills is checked by
  [validate_artifact_sync.py](../../../scripts/validate_artifact_sync.py).
- Release refreshes and the `(release notes only: …)` label:
  [weekly-skill-refresh](../../../.claude/skills/weekly-skill-refresh/SKILL.md).

## Two audiences

`SKILL.md` and `references/` are read by agents. They hold instructions and facts, stated
once, in the present tense.

`README.md` is read by people. It says what the skill does and links to the rest. It never
restates `SKILL.md` or reference content: a second copy goes stale without anyone noticing.
The validator fails a sentence of 60 characters or more that appears in both.

History of what was checked, how and when belongs in the README banner and `CHANGELOG.md`.
In instructions it costs an agent context on every use and reads like a condition on the
command beside it.

## Common to both families

| Requirement | What it is for |
|---|---|
| Frontmatter `name`, `description`, `license` | Discovery, triggering, and reuse terms that match the repository's `LICENSE` |
| `README.md` | The human overview |
| `CHANGELOG.md` | What changed in this skill, and against which release |
| `sources.json` | Which upstream pages feed which file, so a refresh is repeatable |

### README outline

The title, a one-sentence intro that links to the CHANGELOG, the version banner, then:

- **Overview**: what the skill does and covers.
- **Scripts**: what each script does. Required when the skill has `scripts/`.
- **Evaluation results**: benchmark results, when there are any.
- **Official Documentation**: links to the client's own documentation.

### Version basis

The basis is written twice, so that each audience sees it, and the two must agree.

The README banner is the first `> [!NOTE]` block before the first section. Its first line is:

```markdown
> [!NOTE]
> **<Tool> version:** verified against [<Tool> <version>](<https url>) (released <YYYY-MM-DD>; last verified <YYYY-MM-DD>)
```

A second release line, as OpenCode has for V1 and V2, adds another
`verified against [...]` item. The rest of the block says what was checked and how.

`SKILL.md` has one line per release line, above its first section:

```text
Basis: <Tool> <version>, last verified <YYYY-MM-DD>.
```

It lets an agent notice that the user runs a newer release than the skill was checked
against.

A reference file carries its own line, `> Basis: <Tool> <version>, last verified
<YYYY-MM-DD>.`, only when it is older than the skill's. It goes above the file's first
section.

### No verification notes in instructions

Outside the `Basis:` line, `SKILL.md` has no "verified", "tested" or "checked against", and
neither does any code block in `SKILL.md` or `references/`, or the text above a reference
file's first section. A code comment is at most 120 characters. Claim-level labels in the
body of a reference stay.

## client-config family

Skills that view and edit a client's configuration.

| `SKILL.md` section | What it is for |
|---|---|
| Config file map | Every file the skill manages and its scope, so the agent edits the right one |
| Workflow | Read, edit, check and confirm, in that order |
| Task → Reference map | Which reference to load, so the agent loads only what the task needs |
| Common quick operations or edits | Frequent changes that need no reference |
| Scripts | What each script does and how to run it |
| Self-update procedure | How to refresh the references from upstream |
| Safety rules | What the agent must not do without asking |

Each topic in `standard.yaml` is something a user configures and expects the skill to
know. A skill maps every topic to the file or files that cover it. Its scripts fill three
roles: show the current configuration, validate it, and fetch the upstream sources. It
keeps its evaluation cases in `evals/evals.json`.

Where a topic is one section of a file that covers several, map it as `path#Heading`:

```yaml
skills: "references/config-schema.md#Skills"
```

`Heading` is the exact text of a `##` or `###` heading outside code blocks. The validator
then fails when the section goes, even though the file stays. Rename the heading and the
mapping together.

## agent-creator family

Skills that write custom agent files for a client. The outline runs from deciding whether
to write an agent, through the file format and where it lives, to writing the description
and prompt, building one step by step, and fixing it when it does not load. Required files
are a field reference, a prompt-writing guide, an example and a troubleshooting reference.

Each skill maps its required files to the references that fill them, and its validator to a
script, in `standard.yaml`. A skill with no reference for one of them has a `known_gap`
exception for it, linked to its tracking issue.

## Outlines are an order and a minimum

Required headings are level-2 headings in the stated order. A skill may add
client-specific headings between them. A heading inside a code block is not counted.

## Exceptions

A requirement a skill does not meet needs an exception in `standard.yaml`, for that skill
and that requirement only:

- `not_applicable`: the client has no such thing. Give the reason, specific to that client
  and that requirement.
- `known_gap`: the client supports it and the skill does not cover it yet. Give the
  tracking issue number. Every validator run prints it as `KNOWN GAP`, so a pass with gaps
  is not mistaken for full conformance.

An exception on a requirement that is met fails as stale: delete it in the change that
closes the gap. Never add an exception to get a failing change through. Filling a gap
needs vendor-verified content, so it goes to its issue.

## Adding a skill to a family

Add it to the family's `skills` list in `standard.yaml`, map its topics or required files
and its scripts, and run the validator. A skill named for a family but not listed fails.
