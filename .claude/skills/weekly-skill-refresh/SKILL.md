---
name: weekly-skill-refresh
description: Run the unattended weekly refresh of one client's agent-creator and client-config skills in CowboyLogic/ai-dev from a fresh cloud clone. Use when a routine names a client (claudecode, codex, copilot, opencode).
---

# Weekly skill refresh

Unattended weekly refresh of one client's two skills against that client's latest stable
release. This is a repository maintenance skill, not an installable artifact. It runs in a
fresh cloud clone: no local worktrees, no `~/projects` paths, no `.venv`, no GraphQL, and no
way to delete remote branches.

Both skills in scope belong to a skill family: load
`.agents/skills/skill-family-standards/SKILL.md` before editing them.

**Parameter:** `client`, one of `claudecode`, `codex`, `copilot`, `opencode`. Use the row
below for everything client-specific; every other step is identical.

| client | Skills in scope | Tool and version source | `sources.json` |
|---|---|---|---|
| `claudecode` | `skills/agent-creator-claudecode`, `skills/client-config-claudecode` | npm `@anthropic-ai/claude-code` `latest` dist-tag and `anthropics/claude-code` releases | `skills/agent-creator-claudecode/sources.json`, `skills/client-config-claudecode/sources.json` |
| `codex` | `skills/agent-creator-codex`, `skills/client-config-codex` | `openai/codex` GitHub releases (tag `rust-v<version>`), stable only | `skills/agent-creator-codex/sources.json`, `skills/client-config-codex/sources.json` |
| `copilot` | `skills/agent-creator-copilot`, `skills/client-config-copilotcli` | `github/copilot-cli` GitHub releases, stable only | `skills/agent-creator-copilot/sources.json`, `skills/client-config-copilotcli/sources.json` |
| `opencode` | `skills/agent-creator-opencode`, `skills/client-config-opencode` | `anomalyco/opencode`: V1 from GitHub releases, V2 from git tags (no releases); release notes are the repository `CHANGELOG.md` | `skills/agent-creator-opencode/sources.json`, `skills/client-config-opencode/sources.json` |

Branch name: `refresh/<client>`. This run owns that branch and nothing else.

## Rules that override this file

Read `AGENTS.md` first. It governs git, documentation and PR rules. Never commit or push
to `main` or `master`, never merge a PR, never bypass hooks, never `git add -A` or
`git add .`, and never edit `site/`. Put scratch files in `.agent-output/`. If anything
below conflicts with `AGENTS.md`, `AGENTS.md` wins, with one standing exception: the
maintainer (Micheal) pre-approved, for these scheduled refresh runs, the two outward
actions section 3 and 5 call for: posting the one tracking issue per client per run
(`AGENTS.md` "Planned work" asks for a draft and approval; the issue content here is
generated from `.github/ISSUE_TEMPLATE/weekly_maintenance.md` and contains nothing
private), and opening one **ready-for-review** (not draft) PR per client per run. The
approval is Micheal's instruction on 2026-11-01 in the project thread that created this
procedure, which required the issue-first, PR-every-run flow, and his answer "READY PR's".
It covers only that issue and that PR. It does not cover merging, any other issue
(including deferrals under section 6, which are reported, not posted), or any other PR.

## 1. Prepare

1. The clone may be shallow and single-branch, so a plain `git fetch origin <branch>` can
   update only `FETCH_HEAD`. Always fetch into explicit remote-tracking refs:
   `git fetch --unshallow origin 2>/dev/null || true`, then
   `git fetch origin +refs/heads/main:refs/remotes/origin/main`.
2. Set up tooling from the repo's own instructions (`AGENTS.md`, "Python environment"):

   ```bash
   uv venv --python 3.14
   source .venv/bin/activate
   uv pip install pyyaml mkdocs mkdocs-material mkdocs-callouts
   ```

   markdownlint runs through `npx --yes markdownlint-cli2 <changed files>` (config in
   `.markdownlint.json`). If it cannot be installed, say so in the PR; do not claim it passed.
3. Look for this client's unmerged work with GitHub MCP `list_pull_requests` (state `open`,
   head `CowboyLogic:refresh/<client>`, no base filter). Reset or force-push only after a
   successful and complete lookup: the call returned without error, you paged until no
   further page remained, and it returned zero open PRs for this head. On any error,
   truncated or ambiguous result, retry once, then stop and report; never treat a failed
   lookup as "no open PR". If an open PR targets a base other than `main`, do not continue
   or reset the branch: stop and report.
   - **Open PR exists:** continue it. `git fetch origin +refs/heads/refresh/<client>:refs/remotes/origin/refresh/<client>`
     and `git checkout -B refresh/<client> origin/refresh/<client>`. Take the issue number from the
     `Closes #<n>` or `Refs #<n>` line in the PR body. Open no new issue or PR this run.
   - **No open PR:** start fresh. Cloud sessions cannot delete remote branches, so reset
     instead: `git checkout -B refresh/<client> origin/main`. If `refresh/<client>` exists on
     origin (check with `git ls-remote --heads origin refresh/<client>`; if it does, fetch it
     with the same explicit refspec as above so `origin/refresh/<client>` exists), the first
     push is
     `git push --force-with-lease=refresh/<client>:<sha-you-fetched> -u origin refresh/<client>`,
     where the sha is `git rev-parse origin/refresh/<client>`. Force only here, only on this
     branch, only when no open PR exists. If the branch is not on origin, plain
     `git push -u origin refresh/<client>`.
4. Before the first edit, confirm `git rev-parse --abbrev-ref HEAD` is `refresh/<client>`.

## 2. Establish the basis

1. Find the latest **stable** release from the table's source. Skip alpha, beta, rc and
   other prereleases.
2. Find the basis recorded by the previous refresh in each skill's `README.md`, `SKILL.md`
   and `CHANGELOG.md`.
3. The window is the previous basis through the new version.

## 3. Open the tracking issue (every run, even if nothing changed)

Skip when step 1.3 found an open PR; use the issue its body names.

1. Read `.github/ISSUE_TEMPLATE/weekly_maintenance.md`, drop its frontmatter, and fill in
   every section from what you know now. Tick only what is true. In "Before starting", the
   worktree line is satisfied by this run's fresh clone; say so.
2. Create it with GitHub MCP `issue_write` (method `create`), title
   `[<skill 1>, <skill 2>] Weekly refresh against <Tool> <version>`, issue type
   `Maintenance`, labels `documentation` and `skill`. If the MCP tool cannot set the type,
   use `gh api -X POST repos/CowboyLogic/ai-dev/issues ... -f type=Maintenance`.
3. Keep the number. If the issue cannot be created, stop and report why.

## 4. Refresh the skills

1. Read both skills in full (`SKILL.md`, everything under `references/`, `README.md`,
   `CHANGELOG.md`). Then run steps 1 to 5 of the "Self-update procedure" in the client-config
   skill's `SKILL.md`, with its "Client-specific checks": `fetch`, `release-notes` from the
   previous basis to the new version for each release line with a newer release, read every
   `new` or `changed` source, update, and `reconcile`. Steps 3 to 7 below govern those
   updates, so reconcile a reference file's mappings only once they are met for it. If
   `fetch` or `release-notes` exits nonzero, stop the run: comment on the issue with the
   command and its error, which names the host and the reason, and report it. Never work
   from a partial set or a summarizing fetch.
2. Run steps 1 to 5 of the agent-creator skill's "Self-update procedure" the same way, with
   its "Client-specific checks". It carries the same release lines but keeps its own basis,
   so run its `release-notes` from this skill's recorded basis to the new version, not with
   step 1's window. If its `fetch` or `release-notes` exits nonzero, stop as in step 1. Where section 5 commits `state`, reports coverage and
   deletes the staging folder, do the same for this skill. Use authoritative sources only.
   Release notes are input for the window, not a source: release notes are configured only
   in `release_notes`; never add a release, tag or changelog URL to `references`.
3. Make targeted edits. Do not rewrite sections that are still accurate.
4. Integrate each change into the section of the reference it affects, so each behavior has
   one current statement. Never add a section that collects a version window's changes,
   such as "Changes in v1.0.106–v1.0.125" or "Release-note additions (0.167.0-0.177.4)";
   history belongs in `CHANGELOG.md` and the PR. Where a new behavior has no section yet,
   add it to the section a reader would look in, or add a topic section, never a version one.
5. Before writing a claim, search both skills (`SKILL.md`, `references/`, `README.md`) for
   statements it contradicts or makes stale: grep for the setting, command, path, field or
   event name and its synonyms. Fix or label each match in the same change.
6. Keep every change verifiable. If a claim cannot be checked against a source, do not make
   it. Record conflicts between sources instead of resolving them, naming both sources
   inline. Label a claim that rests on release notes alone inline, with the version that
   introduced it and the date you last checked the docs:
   `(release notes only: v1.0.110; not in the docs as of 2026-12-20)`.
   The label marks a claim the docs do not cover yet. It never replaces checking the docs:
   read the pages that should cover the claim before you label it.
7. Re-check every existing release-notes-only label in both skills against the current docs, not
   only the ones this window touches. Find them case-insensitively in every spelling, for example
   `grep -rniE 'release[- ]notes?'`, so that "Release notes only", "release-note" and
   "(release notes)" are all caught. If the docs now confirm the claim, drop the label and cite the
   doc page. If they disagree, record the conflict inline. Otherwise keep the label and update its
   date. List each outcome in the PR.
8. Update the version basis and verification date in each skill's `README.md` and
   `SKILL.md`. Add a `CHANGELOG.md` entry to each of the two skills, every run: each skill's
   entry records that skill's changes only, in the format its existing entries use. A refresh
   with no content change still gets the entry, saying what was verified and that no content
   changed. If a skill has no `CHANGELOG.md`, create one with this run's entry as its first.
9. Update the matching `docs/` pages per `AGENTS.md` "Artifact and documentation
   synchronization". Docs link to the skill folder and never copy its content.
10. Run, with the venv active, and fix every failure:

    ```bash
    python scripts/validate_artifact_sync.py
    mkdocs build --clean --strict
    npx --yes markdownlint-cli2 <changed .md files>
    ```

11. If `npm` blocks installing a version this new (release-age guard), do not override it.
    Verify from the release docs and source, and say in the README and the PR that the
    binary was not run.

## 5. Record the outcome

Every run produces a PR, because the verification date and basis change every run.

### Coverage decides `Closes` or `Refs`

Coverage is **complete** only when it is complete for every skill in scope. A skill's is
complete when it has a `sources.json`, its last `fetch` succeeded and was a full one (no
`--ref`), so every source was fetched (0 `failed`), and every mapping of every source is
reconciled, to each reference file it feeds and to the index (0 `new`, 0 `changed`). The
last line of that skill's `report --format pr-table` says so. A skill without a
`sources.json` is never complete, however its sources were checked. Never use content staged
by a failed `fetch`.

- Complete: the PR body says `Closes #<issue>`.
- Otherwise: it says `Refs #<issue>` and the issue stays open, also when a source is missing
  or unreachable. The PR body and the final report list every source that was not fetched or
  not reconciled, with the mappings still pending, and, as uncovered, the sources checked by
  hand for a skill without a `sources.json`. A partial refresh is still worth a PR; it does
  not finish the issue.

Put no other closing keyword (`close`, `fix`, `resolve` or a variant) before the issue
number in the PR body or a commit message: GitHub acts on it even in "does not close #12".

### Steps

1. Commit in logical units, conventional style (`docs(skills): ...`), staging exact paths.
   Commit the `state` changes that `fetch` and `reconcile` made to the client-config skill's
   `sources.json`. Then, in that skill's folder, run `python scripts/update-references.py report`
   and `python scripts/update-references.py report --format pr-table`, and keep the counts, the
   unreconciled sources and the table for the PR body. In the table, replace each `TODO` with the
   reference files this run changed for that source, or `no`; change no other cell. Keep the
   staging folder until section 7, so the table can be regenerated after a later `reconcile`.
2. Continuing an open PR with incomplete coverage: demote the body **before** pushing. With
   GitHub MCP `update_pull_request`, change its keyword line to `Refs #<issue>` and its
   "Sources checked" tables and coverage lines to this run's, then read the body back
   (`pull_request_read`) and confirm it says `Refs`. If the update or the read-back fails, don't push: stop and report.
3. Push `refresh/<client>` per step 1.3. Otherwise never force-push.
4. Continuing an open PR: the push updates it. Confirm the PR head is the commit you pushed.
   Only if coverage of that head is complete, set the body to `Closes #<issue>` with this
   run's tables and coverage lines. Comment on the PR with what this run added, including the
   coverage counts and unreconciled sources, then go to section 6. Otherwise open the PR with
   GitHub MCP `create_pull_request` (head `refresh/<client>`, base `main`), body filled from
   `.github/PULL_REQUEST_TEMPLATE/weekly_maintenance.md`, with `Closes #<issue>` or
   `Refs #<issue>` as coverage decides. Title:
   `docs(skills): weekly <Tool> skills refresh against <Tool> <version> (<YYYY-MM-DD>)`.
   The body is the maintainer's review surface, since the maintainer reads it before
   merging. It must summarize, in plain terms: what changed per skill and why (with the
   source for each claim), the sources table, coverage counts and unreconciled sources from
   step 1, what was verified with no change, what was deliberately left out or could not be
   verified, which claims rest on release notes alone, and the outcome of each
   release-notes-only label re-checked under step 4.7. A date-only
   refresh says so under "Changes made" and lists the sources checked. Begin the
   body with any attribution block the routine or session context requires.
5. Comment on the issue with the PR link and leave it open. With `Closes` it closes when the
   PR merges; with `Refs`, say in the comment which sources are missing.
6. Only if there is no diff at all (dates already match today), skip the PR: comment on the
   issue with the basis and sources checked. Close it as completed only if coverage is
   complete; otherwise leave it open and list the missing sources.

## 6. Answer the review and verify merge readiness

Follow `.agents/skills/pr-review-cycle/SKILL.md` for the review cycle and the merge-readiness
check. It defines the reviewers, the 10-minute wait limit, finding classification, commits,
replies, the 3-cycle cap and the readiness conditions. Only these differences apply to this
run:

- **Tools.** GraphQL is blocked in cloud. Use GitHub MCP `pull_request_read` (methods for
  reviews, review comments, review threads, PR details and status) to read;
  `add_reply_to_pull_request_comment` to reply; `resolve_review_thread` to resolve. REST via
  `gh api repos/CowboyLogic/ai-dev/pulls/<n>/...` is the fallback for reading and replying
  only; REST cannot resolve threads. Page through every result.
  In REST and MCP results, the readiness conditions are `mergeable: true`,
  `mergeable_state: clean` and `rebaseable: true`; read `rebaseable` from REST if the MCP
  result omits it.
- **First read.** Wait 2 to 3 minutes after the PR opens or after a push before reading
  reviews. This counts toward the 10-minute limit.
- **Deferrals.** No human is present to approve an issue. Draft it in `.agent-output/`,
  report it as a deferral in the final report instead of posting it, and leave its thread
  unresolved, saying so. The PR is then unfinished, not ready.
- **Draft state.** The PR must not be a draft unless the routine said draft.
- **Coverage.** Merge readiness also requires complete coverage (section 5). A PR without it
  is never reported ready, whatever its checks and threads say: report it as unfinished and
  list the missing and uncovered sources.
- **Every push.** A push in this section follows section 5 steps 2 to 4: regenerate the
  tables, demote the body to `Refs` and read it back before pushing a head with incomplete
  coverage, and set `Closes` only after the pushed head's coverage is verified complete.
- **Conflicts.** Check `git merge-tree --write-tree origin/main HEAD` exits 0 after
  `git fetch origin +refs/heads/main:refs/remotes/origin/main`. If it conflicts, merge
  `origin/main` into `refresh/<client>`, resolve, rerun the validators, push, and repeat
  this section on the new head.

## 7. Final report

Also post this as a final comment on the PR (the maintainer reads the PR, not the session),
and update the PR body if the review cycles changed its content. Then delete the staging
folder.
State: client and version, issue and PR links, whether the PR is draft or ready, whether it says
`Closes` or `Refs`, every source not fetched, not reconciled or uncovered (or "none"), review cycles
used, fixes (with commits), refutations, deferrals, and the merge-readiness result with
anything unverified.
