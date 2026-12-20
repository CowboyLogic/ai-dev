# Copilot Configuration Manager

A skill for viewing, editing, and explaining GitHub Copilot CLI configuration. Its history is in
[CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **GitHub Copilot CLI version:** verified against [GitHub Copilot CLI 1.0.125](https://github.com/github/copilot-cli/releases/tag/v1.0.125) (released 2026-12-11; last verified 2026-12-13)
> It was the latest stable release on 2026-12-13, and the npm `latest` dist-tag pointed to it.
> Sources are the docs.github.com Copilot CLI pages in [sources.json](sources.json) and the release
> notes. Claims that rest only on release notes, and not on the documentation, are labeled inline in
> the reference files with the release that introduced them and the date the docs were last checked
> (every label was re-checked on 2026-12-20).

## Overview

Copilot CLI spreads its configuration over user, repository, and local files, and changes it
between releases. This skill loads the reference for the area you ask about and edits the right
file. It covers:

- Settings, trusted folders, permissions, and sandboxing
- MCP and LSP servers
- Hooks, skills, custom agents, and plugins
- Custom instructions
- Environment variables, authentication, and bring-your-own-key models
- CLI commands and sessions

## Scripts

Both scripts are in `scripts/`.

| Script | What it does |
|---|---|
| `show-config.py` | Displays the Copilot CLI config files with secrets redacted |
| `update-references.py` | Stages the sources listed in `sources.json` and the release notes for a version window, reports which sources are new or changed, and records which have been reconciled with the reference files. Needs Python 3.10+ |

## Evaluation results

Benchmark run: **2026-04-26 · iteration 1** · 4 scenarios · 8 total runs

These results predate the 2026-09-24 v2.0 refresh and the 2026-10-11, 2026-10-12, 2026-10-13, 2026-10-14, 2026-10-18, 2026-10-25, 2026-11-01, and 2026-12-13 refreshes, and no benchmark has
been re-run since. The eval cases for this benchmark are not stored in the skill folder.

### Overall

| | With skill | Baseline (no skill) | Delta |
|---|---|---|---|
| Assertions passed | 20 / 20 | 6 / 20 | — |
| Pass rate | **100%** | **30%** | **+70 pp** |

### By scenario

| Scenario | With skill | Baseline | Delta | Notes |
|---|---|---|---|---|
| Add PostgreSQL MCP server | 5 / 5 | 4 / 5 | +20% | Baseline used wrong field name (`allowedTools` → `tools`) and omitted `type` field |
| HTTP audit hook (shell events only) | 6 / 6 | 2 / 6 | +67% | Baseline invented event name, wrong file path, wrong filter field, missing `version` field |
| Session naming + auto-switch (`--name`, `--resume`, `continueOnAutoMode`) | 4 / 4 | 0 / 4 | +100% | Baseline stated these features don't exist |
| BYOK Anthropic Claude Opus (`COPILOT_PROVIDER_*` env vars) | 5 / 5 | 0 / 5 | +100% | Baseline used wrong env vars and a non-existent `settings.json` model block |

### Key takeaway

The two largest gaps — session management and BYOK — are features added in
v1.0.35 that postdate the model's training data. The baseline doesn't give partial
answers for these; it confidently tells the user the features don't exist. The
skill closes that gap entirely.

## Official Documentation

| Resource | URL |
|---|---|
| Copilot CLI how-tos | <https://docs.github.com/en/copilot/how-tos/copilot-cli> |
| Command reference | <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference> |
| Config directory reference | <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference> |
| Hooks reference | <https://docs.github.com/en/copilot/reference/hooks-reference> |
| Copilot CLI releases | <https://github.com/github/copilot-cli/releases> |
