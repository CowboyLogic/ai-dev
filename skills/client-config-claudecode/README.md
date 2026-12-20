# Claude Code Configuration Manager

A skill for viewing, editing, and explaining Claude Code settings. Its history is in
[CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **Claude Code version:** verified against [Claude Code 2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353) (released 2026-12-18; last verified 2026-12-20)
> The release date is the npm publish date. On 2026-12-20 this was the npm `latest` and `next`
> release, with `stable` at 2.1.352. References come from the `code.claude.com/docs` pages listed in
> [sources.json](sources.json), checked against the changelog through 2.1.353.
> Where only the changelog supports a claim, the reference says so. Re-verify when Claude Code
> ships a new release.

## Overview

Claude Code reads its settings from several files with different precedence. This skill works from
the reference material for the area you ask about, so an answer does not rest on an agent's memory
of an older release. It covers:

- Permission rules and permission modes
- Hooks
- MCP servers
- Other `settings.json` keys: model and effort, sandbox, auto mode, environment variables, and the
  interface

Edits go to your user settings, `~/.claude/settings.json`.

## Scripts

The scripts are in `scripts/`.

| Script | What it does |
|---|---|
| `show-settings.py` | Prints your current settings across scopes. It changes nothing |
| `validate-settings.py` | Reports bad JSON, bad values, unknown or deprecated keys, and keys a project file can't set. It changes nothing |
| `update-references.py` | Stages the sources listed in `sources.json` and the release notes for a version window, reports which sources are new or changed, and records which have been reconciled with the reference files. Needs Python 3.10+ |

## Evaluation results

Benchmark run: **2026-04-26 · iteration 1** · 3 scenarios · 6 total runs

These results predate the 2026-09-24 v2.0 refresh, the 2026-10-11 v2.1 update, the
2026-10-13 v2.2 update, the 2026-10-14 v2.3 update, and the 2026-10-18 v2.4 update, the 2026-11-01 v2.5 update, the 2026-11-08 v2.6 update, the 2026-11-15 v2.7 update, the 2026-11-22 v2.8 update, the 2026-11-29 v2.9 update, the 2026-12-06 v2.10 update, the 2026-12-13 v2.11 update, and the 2026-12-20 v2.12 update.
[evals/evals.json](evals/evals.json) holds the eval cases; it also includes five cases that
this run did not cover: `default-mode-scope` (added in v2.0), `hook-fail-closed` (added in
v2.1), `stop-hook-loop-cap` (added in v2.2), `idle-compaction` (added in v2.3), and
`mcp-server-name-with-double-underscore` (added in v2.4). The v2.5 update added no eval cases.

### Overall

| | With skill | Baseline (no skill) | Delta |
|---|---|---|---|
| Assertions passed | 15 / 15 | 12 / 15 | — |
| Pass rate | **100%** | **80%** | **+20 pp** |

### By scenario

| Scenario | With skill | Baseline | Delta | Notes |
|---|---|---|---|---|
| Lint hook on file edit/write (`PostToolUse`, `Edit\|Write`, `$CLAUDE_PROJECT_DIR`) | 5 / 5 | 5 / 5 | 0% | Well-established; both answered correctly |
| Git read-allow / destructive-deny (`Bash()` rule syntax, deny precedence) | 5 / 5 | 5 / 5 | 0% | Baseline has accurate permissions knowledge |
| Voice dictation + model (`voice` object, tap mode, `autoSubmit`) | 5 / 5 | 2 / 5 | +60% | Baseline used deprecated `voiceEnabled: true`; stated `voice.mode` and `voice.autoSubmit` do not exist |

> [!NOTE]
> This skill has marginal but measurable value when used with Claude models. For well-established
> configuration areas (hooks, permissions), the baseline is already reliable. Value increases for
> settings that postdate the model's training cutoff.

### Key takeaway

For Claude Code's established configuration surface (hooks structure, `Bash()` permission
rules), the baseline model is already reliable — the skill reinforces rather than corrects.
The gap opens on settings that have changed since training: the baseline defaults to the
deprecated `voiceEnabled: true` boolean, asserts the `voice` object sub-fields don't exist,
and confidently gives the user a configuration that will behave differently than expected.
The skill closes this gap entirely.

> [!TIP]
> **When does this skill matter most?** Any time a user asks about voice dictation
> settings, or any other Claude Code feature that postdates the model's training cutoff.
> The skill reference reflects the current schema; the baseline cannot.

## Official Documentation

| Resource | URL |
|---|---|
| Documentation index | <https://code.claude.com/docs/llms.txt> |
| Settings reference | <https://code.claude.com/docs/en/settings-reference.md> |
| Settings files and precedence | <https://code.claude.com/docs/en/settings.md> |
| Permissions | <https://code.claude.com/docs/en/permissions.md> |
| Hooks | <https://code.claude.com/docs/en/hooks.md> |
| MCP | <https://code.claude.com/docs/en/mcp.md> |
| Claude Code releases | <https://github.com/anthropics/claude-code/releases> |
