# Changelog

Changes to the `agent-creator-copilot` skill, newest first.

## 2026-12-20 — v1.2 (family standard: structure only; basis unchanged)

Basis unchanged: GitHub Copilot CLI v1.0.125. No claim was re-verified.

- `SKILL.md`: added a `Basis:` line. The opening callout said "This skill was last reviewed in
  December 2026 against the GitHub custom-agents documentation and the GitHub Copilot CLI release
  notes through v1.0.125; the CLI binary was not run." That is the basis; the README banner holds
  it, and the callout keeps its advice and the canonical links.
- `README.md`: the "Associated Copilot CLI version" table is the standard version banner, which
  keeps its rows: the release, the review date, and the sources and their dates. Quick Start,
  Key Concepts and the Example Files list are gone: `SKILL.md` holds the same material, and the
  examples are linked from the Overview. A Scripts section replaces them.
- `references/tools-reference.md`: its source note read "Sources (last verified October 2026)".
  That date has no release to pair it with, so the note is "Sources".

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
