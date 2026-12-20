# AI-DEV Weekly Maintenance Pull Request

<!-- Open with: gh pr create --body-file <filled copy of this template>, after asking. Fill in every section and delete these comments. -->

## What does this PR do?

<!--
One short paragraph: which skills or agents were refreshed and against what. Link the
tracking issue. Write `Closes #N` only when coverage is complete: every source of every
skill with a `sources.json` was fetched and is reconciled for each reference file it feeds
and for the index (the last line under "Sources checked" says so). Otherwise keep `Refs #N`,
so the issue stays open. Use no other closing keyword before the issue number, here or in a
commit message.
-->

Refs #

## Basis

- **Upstream tool and version:** <!-- the latest stable release on the refresh date; say how you confirmed it is the latest -->
- **Refresh date:** <!-- YYYY-MM-DD -->
- **Previous refresh:** <!-- PR number and the version it used -->
- **Window covered:** <!-- previous version through this one; note prereleases that were skipped -->

## Sources checked

<!--
For each skill with a `sources.json`: replace the table and the coverage line below with
the output of `python scripts/update-references.py report --format pr-table`, run before
the staging folder is deleted. Replace each `TODO` with the reference files this refresh
changed for that source, or `no`. Change no other cell. Every added claim must trace to a
source listed in this section.
-->

| Source URL | Fetched | Hash changed | Read in full | Reference file updated |
|---|---|---|---|---|
|  |  |  |  |  |

Coverage <!-- "complete" or "INCOMPLETE", as the script printed it -->

Sources outside the table (skills without a `sources.json`, inline links), with the date
you checked each:

-

Release-notes-only claims and source conflicts:

<!--
Say which claims rest on release notes alone, and give the outcome of each existing
release-notes-only label you re-checked (promoted, conflict recorded, or kept with a new
date). The label marks a claim the docs do not cover yet; it never replaces checking the
docs. Record conflicts between sources instead of resolving them silently.
-->

-

## Source coverage

<!--
For each skill with a `sources.json`: the `fetch` and `release-notes` commands you ran (with
the window for each release line), then the counts and the unreconciled sources from
`python scripts/update-references.py report`. List every source that was not fetched or not
reconciled, and write "None" only if there is none. N/A if no skill in scope has a
`sources.json`.
-->

-

## Changes made

<!-- One block per skill, agent, or harness item. Name the file and what changed in it. -->

`skills/NAME` (CHANGELOG vN):

-

`docs/`:

-

## Not changed, and why

<!--
Upstream changes you saw and left out, unresolved source conflicts, and anything you
could not verify (for example a binary blocked by the npm release-age guard, or a
benchmark you did not re-run). Write "None" only if it is true.
-->

-

## Type of change

- [ ] Skill refresh
- [ ] Agent refresh
- [ ] Harness config refresh
- [ ] Documentation update that follows from the refresh

## Checklist

- [ ] Branch was created from `origin/main` (or stacked on a named open refresh PR)
- [ ] `python scripts/validate_artifact_sync.py` is clean
- [ ] `mkdocs build --clean --strict` passes with no warnings
- [ ] Topology validators pass if `agents/` or `harness/` changed
- [ ] markdownlint reports no issues on the changed files
- [ ] Changes edit the sections they affect; no version-window ("Changes in v…") section was added
- [ ] Skills: every skill in scope has a `CHANGELOG.md` entry for this run, even with no content change, and updated version/verification dates in `README.md` and `SKILL.md` (N/A if no skill was in scope)
- [ ] Documentation updated for every artifact type changed, per AGENTS.md "Documentation Synchronization", and no artifact content is copied into it:
  - skills: `docs/skills/<name>.md` and `docs/skills/index.md`
  - agents: the matching `docs/agents/` pages, with `python scripts/validate_artifact_sync.py --write` run
  - harness: the matching `docs/harness/` pages
- [ ] `fetch` and `release-notes` exited 0, and the `state` changes in `sources.json` are committed (N/A without a `sources.json`)
- [ ] Source URLs were checked and resolve
- [ ] `Closes #N` is used only with complete coverage; otherwise `Refs #N`, with the missing sources listed
- [ ] No hardcoded secrets or tokens
- [ ] Only the files this refresh changed are staged

## Verification

<!--
State what you ran and what it reported, with counts where the tool gives them. State
what you did not run.
-->
