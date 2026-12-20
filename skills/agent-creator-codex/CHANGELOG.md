# Changelog

Changes to the `agent-creator-codex` skill, newest first.

## 2026-12-20 — v1.1 (source manifest, fetch script and self-update procedure; basis unchanged)

Basis unchanged: Codex CLI 0.177.4. No claim was re-verified.

- `sources.json` maps the config reference to the subagents and config reference pages and to
  five Codex source files at `rust-v0.166.0`, the role-file parser included, and lists the examples and troubleshooting as
  written here.
- Documentation links point to `learn.chatgpt.com`, where `developers.openai.com/codex`
  redirects.
- `scripts/update-references.py` and the self-update procedure in `SKILL.md` are the ones the
  client-config skills share. Python 3.10 or later.
- `sources.json` carries the client's release line, so the skill can run its self-update on its own,
  without the client-config skill installed.
- No source has a reconciled baseline yet, so the first refresh reads every source.

## 2026-12-20 — v1.0 (changelog started at the current basis)

Basis: Codex CLI 0.177.4 (released 2026-12-12; last verified 2026-12-13). Role-file behavior comes
from the Codex source at `rust-v0.166.0`, compared with `rust-v0.163.0`, and from running 0.163.0;
the 0.167.0–0.177.4 binaries were not run.

- Started this changelog so the skill's history travels with it. No content changed.
- Earlier changes are in the git history of `skills/agent-creator-codex/` and the weekly refresh
  PRs.
