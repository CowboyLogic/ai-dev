# Changelog

Changes to the `agent-creator-opencode` skill, newest first.

## 2026-12-20 — v1.2 (family standard: structure only; basis unchanged)

Basis unchanged: OpenCode V2 2.6.6 and V1 1.19.6. No claim was re-verified.

- `SKILL.md`: added `license: MIT` and a `Basis:` line for each release line.
- `SKILL.md`: reordered to the family outline. "V2 format (default)" and "V1 format (when
  required)" are "V2 Agent File Format" and "V1 Agent File Format". "Prompt Writing Tips" is
  "Writing the Prompt", before "Creating an Agent: Step-by-Step". "Reference Map" is "Reference
  Files". The version step, the two format sections and the steps stay where they were.
- `SKILL.md`: new "When to Use This Skill" (from the README's "When to Load This Skill" and its
  out-of-scope row), "Where Agent Files Live" (from Step 1's scope bullet), "Writing the
  description" (from Step 2's description bullet and the `description` notes in `references/`),
  "Security Considerations" and "Official Documentation". They state guidance already in this
  skill, or link to its sources, and add no vendor claim. The intro's "Official docs" line is now
  the Official Documentation table.
- `README.md`: rewritten to the family outline (Overview, Scripts, Official Documentation) with the
  standard version banner. "When to Load This Skill" moved to `SKILL.md`; "What This Skill Covers"
  is the Overview table; "Key Files" is gone, since the Reference Files table in `SKILL.md` lists
  the same files. The banner keeps what the old one said about the 2.6.0 nesting depth, the Copilot
  model table and the 2.0.27 binary.
- `references/models.md`, `v1/permissions.md`, `v1/properties.md`, `v2/agents.md`,
  `v2/migration.md`, `v2/permissions.md`: the source notes read "Sources (checked 2026-12-20)" for
  `models.md`, "(checked 2026-12-20, V2 2.6.6)" for the three V2 files, and "(checked 2026-09-24)"
  for the two V1 files. They now read "Sources". The V2 and `models.md` dates are the skill's
  basis. The V1 date has no release to pair it with.

## 2026-12-20 — v1.1 (source manifest, fetch script and self-update procedure; basis unchanged)

Basis unchanged: OpenCode V2 2.6.6 and V1 1.19.6. No claim was re-verified.

- `sources.json` maps the models, V1 property and permission, and V2 agent, permission and
  migration references to their pages, V1 under `opencode.ai/v1/docs/`, and lists both example
  files as written here.
- V2 documentation links under `opencode.ai/v2/docs/` point to `opencode.ai/docs/`, where they
  redirect.
- `scripts/update-references.py` and the self-update procedure in `SKILL.md` are the ones the
  client-config skills share. Python 3.10 or later.
- `sources.json` carries the client's release lines, so the skill can run its self-update on its own,
  without the client-config skill installed.
- No source has a reconciled baseline yet, so the first refresh reads every source.

## 2026-12-20 — v1.0 (changelog started at the current basis)

Basis: OpenCode V2 2.6.6 (tagged 2026-12-20) and V1 1.19.6 (tagged 2026-11-17), checked
2026-12-20. Neither binary was run for that check; V2 notes verified on the 2.0.27 binary keep
that basis.

- Started this changelog so the skill's history travels with it. No content changed.
- Earlier changes are in the git history of `skills/agent-creator-opencode/`, the weekly refresh
  PRs, and the `agent-creator-opencode` notes in the `client-config-opencode` changelog.
