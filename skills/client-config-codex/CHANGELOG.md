# Changelog

Changes to the `client-config-codex` skill, newest first.

## 2026-12-20 — v1.2 (family standard: structure only; basis unchanged)

Basis unchanged: Codex CLI 0.177.4. No claim was re-verified.

- `SKILL.md`: added `license: MIT` and a `Basis:` line.
- `README.md`: standard version banner; "Refreshing the references" removed, since `SKILL.md` holds
  the procedure.
- `references/agents-plugins.md`, `cli-commands.md`, `config-schema.md`, `hooks.md`: their basis
  notes are now one `Basis:` line each (Codex CLI 0.163.0, docs checked 2026-12-20). What the notes
  said: the binary was not run after 0.163.0. `cli-commands.md` flag tables were verified against
  `codex-cli 0.163.0`, the `rust-v0.166.0` and `rust-v0.177.4` source where marked, and the
  published CLI page including its rendered flag tables. `agents-plugins.md` and `hooks.md` were
  verified against 0.163.0 and the published docs.

## 2026-12-20 — v1.1 (one manifest schema, fetch script and self-update procedure; basis unchanged)

Basis unchanged: Codex CLI 0.177.4. No reference file changed, and no claim was re-verified.

- `sources.json`: schema version 1. Release notes are read from the docs changelog,
  `learn.chatgpt.com/docs/changelog`, which is reachable where the GitHub releases API is not.
- `scripts/update-references.py` is now the script the four client-config skills share: `fetch`,
  `release-notes`, `reconcile` and `report`. Fetching a source no longer counts as reviewing it,
  and a run with a failed URL keeps and records nothing. Python 3.10 or later.
- `scripts/update-references.py report --format pr-table` prints the "Sources checked" table of a
  weekly refresh PR.
- `SKILL.md`: the self-update procedure is the shared one, with the installed-CLI check under
  "Client-specific checks".
- No source has a reconciled baseline yet, so the first refresh reads every source.
- Reconciliation is recorded per reference mapping, so a new mapping or a changed `covers` is unreconciled;
  a release window is also checked against the published releases, so a gap in the notes fails.

## 2026-12-20 — v1.0 (changelog started at the current basis)

Basis: Codex CLI 0.177.4 (released 2026-12-12; last verified 2026-12-13). Docs pages were
re-fetched for that refresh; 0.167.0–0.177.4 changes beyond them rest on release notes alone, and
the binary was not run. On 2026-12-20 every release-notes-only claim was re-checked against the
published docs and the `rust-v0.177.4` source.

- Started this changelog so the skill's history travels with it. No content changed.
- Earlier changes are in the git history of `skills/client-config-codex/` and the weekly refresh
  PRs.
