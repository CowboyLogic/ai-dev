# Changelog

Changes to the `agent-creator-opencode` skill, newest first.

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
