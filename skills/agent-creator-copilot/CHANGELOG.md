# Changelog

Changes to the `agent-creator-copilot` skill, newest first.

## 2026-12-20 — v1.1 (source manifest, fetch script and self-update procedure; basis unchanged)

Basis unchanged: GitHub Copilot CLI v1.0.125. No claim was re-verified.

- `sources.json` maps the frontmatter and tools references to their docs.github.com and VS Code
  pages, the latter as raw Markdown from `microsoft/vscode-docs`, and lists the prompt guide and
  example profiles as written here.
- `scripts/update-references.py` and the self-update procedure in `SKILL.md` are the ones the
  client-config skills share. Python 3.10 or later.
- `sources.json` carries the client's release line, so the skill can run its self-update on its own,
  without the client-config skill installed.
- No source has a reconciled baseline yet, so the first refresh reads every source.

## 2026-12-20 — v1.0 (changelog started at the current basis)

Basis: GitHub Copilot CLI v1.0.125 (released 2026-12-11). References last reviewed 2026-12-13
against the documentation and release notes; the CLI binary was not run. Release-notes-only labels
were re-checked against the docs on 2026-12-20.

- Started this changelog so the skill's history travels with it. No content changed.
- Earlier changes are in the git history of `skills/agent-creator-copilot/` and the weekly refresh
  PRs.
