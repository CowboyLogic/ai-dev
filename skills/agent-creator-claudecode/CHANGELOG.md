# Changelog

Changes to the `agent-creator-claudecode` skill, newest first.

## 2026-12-20 — v1.2 (family standard: structure only; basis unchanged)

Basis unchanged: Claude Code 2.1.353. No claim was re-verified.

- `SKILL.md`: added a `Basis:` line.
- `README.md`: rewritten to the family outline (Overview, Scripts, Official Documentation) with
  the standard version banner. Quick Start, Key Concepts and Example Files are gone: `SKILL.md`
  holds the same material, and the examples are linked from the Overview.
- `references/frontmatter-reference.md`: its source note said "last verified 2026-12-20 against
  Claude Code 2.1.353"; that is the skill's basis, so only the docs-page version note stays.
- `references/worktree-implementer-example.md`: the example `description` says "how it confirmed
  the result" where it said "how it verified it", so no verification wording stands in a command
  block.

## 2026-12-20 — v1.1 (source manifest, fetch script and self-update procedure; basis unchanged)

Basis unchanged: Claude Code 2.1.353. No claim was re-verified.

- `sources.json` maps the frontmatter, tools and troubleshooting references to their
  `code.claude.com` pages and lists the prompt guide and both examples as written here.
- `scripts/update-references.py` and the self-update procedure in `SKILL.md` are the ones the
  client-config skills share. Python 3.10 or later.
- `sources.json` carries the client's release line, so the skill can run its self-update on its own,
  without the client-config skill installed.
- No source has a reconciled baseline yet, so the first refresh reads every source.

## 2026-12-20 — v1.0 (changelog started at the current basis)

Basis: Claude Code 2.1.353 (published to npm 2026-12-18; the npm `latest` and `next` tags on
2026-12-20, with `stable` at 2.1.352). Field behavior comes from the sub-agents and errors pages
at `code.claude.com/docs`, checked against the Claude Code changelog through 2.1.353; last
re-verified 2026-12-20.

- Started this changelog so the skill's history travels with it. No content changed.
- Earlier changes are in the git history of `skills/agent-creator-claudecode/`, the weekly refresh
  PRs, and the `skills/agent-creator-claudecode` items in the `client-config-claudecode`
  changelog.
