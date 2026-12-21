# AGENTS.md — Lane Topology Maintenance Directive

> Read this file before modifying any agent in this directory tree.

---

## Purpose

This directory contains the Lane Topology — a nine-agent system whose defining
property is that **process is assigned mechanically, before work starts.**

It ships in two client formats: `opencode/` (canonical) and `copilot/` (derived).
There is no `claude/` mirror yet — add one only when it is actually requested, not
speculatively. `opencode/` is the canonical source; `copilot/` frontmatter is adapted
per the mapping below, but **the body (everything after the frontmatter `---`) must
be character-for-character identical between the two.** A body that diverges is a
bug, not a variant — see Frontmatter Differences below for the synchronization rule
this implies.

---

## Directory Structure

```text
agents/lane-topology/
├── opencode/          # Agent definitions (canonical)
├── copilot/           # GitHub Copilot format (derived from opencode/)
├── validate.py        # Frontmatter + invariant checks — run after any change
├── AGENTS.md          # This file
└── README.md          # Human-facing pattern documentation

harness/opencode-lane/
├── opencode.jsonc     # default_agent, MCP
├── commands/          # lane-override slash commands (/change, /plan, ...)
└── guardrails.md      # persistent session guardrails — deployed as ~/.config/opencode/AGENTS.md
```

`opencode/conductor.md` is the **authoritative technical reference** for the
topology — the classifier table, lane procedures, verdict handling, the ledger, and
escalation tiers all live there. `README.md` explains the same system to a human and
must not contradict it. When they disagree, the agent file is right and the README is
a bug.

---

## The Roster

| File | Identifier | Model | Family | Tools | Role |
|---|---|---|---|---|---|
| `conductor.md` | `conductor` | `claude-opus-5.5` | Claude | read, subagent, edit→ledger + `AGENTS.md`/`CLAUDE.md`, shell (scoped: git/gh) | Classify, dispatch, ledger, human interface, shipping |
| `planner.md` | `planner` | `claude-opus-5.5` | Claude | read, grep, edit→`.agent-output/**` | Socratic planning, design, ADs, requirements |
| `investigator.md` | `investigator` | `gpt-6.2-sol` | GPT | read, grep, shell, edit→`.agent-output/**` | Read-only comprehension and root cause |
| `builder.md` | `builder` | `gpt-6.2-sol` | GPT | read, edit, shell, grep | Implementation |
| `mechanic.md` | `mechanic` | `gpt-6-luna` | GPT | read, edit, shell | Trivial mechanical edits |
| `verifier.md` | `verifier` | `gemini-4-hydrogen` | Gemini | read, grep, shell | Cross-family review + independent execution |
| `adversary.md` | `adversary` | `claude-opus-5.5` | Claude | read, grep, shell | Security review |
| `scribe.md` | `scribe` | `gpt-6-luna` | GPT | read, edit, grep | Documentation |
| `researcher.md` | `researcher` | `gpt-6-luna` | GPT | read, grep, webfetch, websearch, edit→`.agent-output/**` | External research |

`conductor` is `mode: primary`. Everything else is `mode: subagent`.

> [!IMPORTANT]
> **This column is a summary, not the grant.** OpenCode V2 starts every agent from a
> base policy whose first rule allows *every* action, so an action no rule mentions is
> **allowed** — in OpenCode this table is only true because every agent explicitly
> denies what it must not have. Read [Default-Allow Is The
> Trap](#default-allow-is-the-trap) before editing any `permissions:` list. In Copilot
> the equivalent `tools:` list *is* a strict allowlist, so the same table is
> load-bearing there by construction.

The eight subagents ship `hidden: false`. In OpenCode V2 this is load-bearing, not a
convenience: `hidden: true` removes an agent from the **subagent catalog** the
Conductor dispatches from, as well as from listings and `@` discovery. It also lets
them be `@`-mentioned directly — the fastest way to prove the roster is loading.
`conductor` omits `hidden` entirely; it is the primary agent and there is nothing for
it to be hidden from.

> [!WARNING]
> Direct `@`-mention has a real cost. An `@`-mentioned subagent bypasses **every**
> control in the topology at once: no classifier, no branch check, no ledger, no
> verdict, no cross-family review. It is the human's own escape hatch. Under V1 the
> advice was to set `hidden: true` on the six a human has no reason to drive directly
> once a setup was validated. **Do not do that under V2** — it would remove those six
> from the Conductor's subagent catalog and break dispatch. Visibility and dispatch are
> one switch in V2; the escape hatch is the price of a working roster.

---

## External Dependency — the `about-me` skill

The Conductor reads the personal **`about-me`** profile file as step 1 of its Session Start
sequence. It carries the working context and philosophy of the person running the
session, and it shapes brief construction, question framing, and escalation tone.

**The repository ships an `about-me-skill-creator` at
`skills/about-me-skill-creator/`, never a filled-in profile.** The creator runs a
wizard that produces a private `about-me` skill. It defaults to writing
`~/.claude/skills/about-me/SKILL.md`, but lets the user choose
`~/.agents/skills/about-me/` or another absolute destination. The generated profile
contains personal context and is deliberately not published.

The creator confirms the destination before replacing an existing profile. It gathers
only durable, high-signal facts and excludes secrets, repository-local instructions,
and temporary task details.

On a machine with no copy at all, the Conductor prints a one-line notice and runs
without personal context — degraded, not broken.

> [!IMPORTANT]
> **The degraded path is still the default for a new adopter, and that is worth
> stating plainly.** `about-me` is load-bearing: it shapes brief construction,
> question framing, autonomy, and escalation tone. A reader who installs the topology
> without generating a profile is running without this calibration, so the creator
> should be offered during setup rather than silently substituted as personal context.

Read the personal file directly from a trusted personal location. A project can
publish a skill of the same name, and Copilot project skills take precedence over
personal skills and can pre-approve tools. The Conductor denies the OpenCode
`skill` action and omits the Copilot `skill` tool. Its session start lists the
trusted personal locations and skips the profile if its origin cannot be confirmed.
See [Copilot CLI skill locations and tool approvals](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills).

> [!NOTE]
> `planner` is the other candidate for this skill — it is the only other agent that
> addresses the human directly, and its QUESTION BRIEF would be better calibrated with
> personal context. It is deliberately *not* loaded there yet: it would cost tokens on
> every PLAN run, and the Conductor relays those questions anyway. Revisit if the
> Planner's questions read as poorly pitched.

---

## OpenCode Discovery Notes

**These agents are harness-specific.** The body is shareable across clients.
OpenCode uses provider-qualified model IDs, ordered `permissions` rules, `mode`,
and `hidden`; the Copilot CLI uses its own model IDs and tool and invocation fields.
Translate the frontmatter for each client. OpenCode files must be `<identifier>.md`
(see below).

**Format:** the frontmatter is native OpenCode V2 — an ordered `permissions` list of
`{ action, resource, effect }` rules, with V2 action names (`shell`, not `bash`;
`subagent`, not `task`). `validate.py` fails on any V1 field or action name. V2 still
reads V1 frontmatter, but a file must be entirely one format, and V1 clients must not
be pointed at these files.

**Discovery:** `~/.config/opencode/agents/<name>.md` globally, `.opencode/agents/`
per-project. The directory is `agents/` — plural. There is no `name:` property; the
identifier is the filename **minus `.md` only** — V2 loads `conductor.agent.md` as
`conductor.agent`, which no routing table names.

**`default_agent` must name a `primary`-mode agent.** It is `conductor` here. The
OpenCode default is the built-in `build` agent.

### Verified behavior — do not re-derive these from the schema docs

Each of these was established against a running OpenCode install, and each one
contradicts a plausible reading of the reference documentation. Trust this list over
the schema. Rows marked **V2** were re-established for OpenCode V2 (2.0.16, via
`opencode debug agents`) or taken from the V2 docs where noted; the V1 behavior they
replace is kept for anyone still diagnosing a V1 install.

| Behavior | Status |
|---|---|
| `.agent.md` and `.md` both load | **V2: both load, but naming is load-bearing.** `x.agent.md` gets ID `x.agent`, so dispatch by `x` fails. Use `x.md`. (V1: both loaded as `x`.) |
| `hidden: true` blocks agent-to-agent dispatch | **V2: True** (V2 docs: `hidden` removes the agent from the subagent catalog). Subagents ship `hidden: false`. (V1: false — it only removed the agent from user selection.) |
| Agents are portable across clients | **False.** Each client requires its own model ID and frontmatter configuration. Bodies are shareable. |
| `default_agent` may name a subagent | **False.** It must name a `primary`-mode agent. |
| A `general` dispatch means the roster failed to load | **False.** The roster loaded and the Conductor *chose* `general`, because no single agent covered the request. See Roster Closure. |
| An action no permission rule mentions is withheld | **False.** V2's base policy allows every action first. See Default-Allow Is The Trap. |
| A `shell` deny pattern blocks the command it names | **V2: per command** (V2 docs: the scanner checks each command of a compound command, so `cd x && git push` is checked as `git push` too). **V1: only unwrapped** — the full string was matched. Denies are written to hold under both. |

### Default-Allow Is The Trap

**A permission action you did not write is a permission you granted.** OpenCode V2
starts every agent from a base policy whose first rule is
`{ action: "*", resource: "*", effect: allow }`, and agent rules are appended after it
(source: `skills/agent-creator-opencode/references/v2/permissions.md`). Only
`.env` reads have an `ask` rule in the base policy (subject to later rules);
`external_directory` defaults to `allow`. V1 had the same trap as an
implicit default, and the history below happened under V1 — hence its `bash` and
`task` names.

This produced two invariants that were false in this repository for as long as they
had been written down:

- `planner`, `scribe`, and `researcher` declared no `bash` key, so all three held
  **unrestricted shell** — including `git push --force`, `git reset --hard`, and
  `gh pr merge`. Invariant 9 claimed the permission engine enforced the opposite.
- No subagent declared `task`, so **all eight could dispatch other agents**.
  Invariant 1 claimed only the Conductor could.

Neither was reachable by reading the files as written; both required knowing the
default. Both are now closed by explicit `deny` on every key an agent must not have.

**When adding or editing an agent, deny by enumeration.** The relevant V2 actions are
`shell`, `subagent`, `edit`, `webfetch`, `websearch`, `read`, `grep`, `glob`, and
`skill`. Anything the role does not need gets an explicit `deny` rule, even when
leaving it out "obviously" means the same thing. It does not.

### Shell patterns and compound commands

Under V1, `bash` patterns matched the full command string, so a deny
anchored at the start was evaded by any prefix:

```bash
git push --force          # denied by "git push *--force*"
cd . && git push --force  # V1: matched "*" — not "git push *--force*"
```

V2's shell scanner checks each command of a compound command separately, and any deny
denies the whole operation — so the second line is also checked as `git push --force`.
The docs call directory inference best effort, and a command the scanner cannot
analyze is not split. Every shell-holding subagent therefore still carries
`"* git *": deny` and `"* gh *": deny`, and `validate.py` requires every forbidden
command to be denied **both** whole-string and per-command. **This is defense in
depth, not a boundary.** It does not stop `bash -c`, `env`, `xargs`, an alias, or a shell script the
agent writes and then runs, and no pattern list will — the five agents based on
`"*": allow` need arbitrary build and test commands, and that is the same grant.

**The same shape appears inside the Conductor's own allowlist.** `git add` is granted
broadly (`"git add *": allow`) because "an explicit file path" cannot be expressed as
a glob, so every stage-everything form has to be denied by enumeration: `-A`,
`--all`, `-u`, `--update`, any dot path (`.`, `./`, `../`), pathspec-magic `:/`, and
the `--` separator form. That list was incomplete on the first pass — only `.`, `-A`,
and `--all` were denied, so `git add ./` and `git add -u` both staged everything. A
denylist over an allow base is best-effort by construction; `validate.py` now asserts
every one of these resolves to `deny` so the list cannot silently regress again.

The Conductor is the only agent whose shell grant is genuinely enforced, because it is
the only one based on `"*": deny`. **State this honestly in any documentation of this
topology**: the git boundary for the producing agents is prompt discipline plus a
speed bump, and the real control is that only the Conductor is *asked* to ship.

> [!IMPORTANT]
> **A `general` dispatch is a roster problem, not a config problem.** That was the
> original misdiagnosis and it cost several rounds. The roster loads fine; `general`
> gets chosen when the eight leave a request with no legal move.
>
> When a dispatch problem appears, ask the Conductor to list its available subagents
> by identifier. If it names the eight, the configuration is sound and the cause is
> in the roster or the prompt — do not go looking at file names, `hidden`, or
> symlinks.

---

## Copilot Format & Synchronization

`opencode/` is canonical. `copilot/` targets the GitHub Copilot CLI and is derived
from it: same nine bodies, character for character, with frontmatter translated
per the tables below. This is the same
rule `agents/matrix-topology/` uses for its three formats — see that directory's
`AGENTS.md` for the fuller version of this discipline if a `claude/` mirror is ever
added here.

### Frontmatter mapping

| OpenCode | Copilot | Note |
|---|---|---|
| `name` | *(derived from filename)* | Copilot has no `name:` requirement; the filename (`<identifier>.agent.md`) carries it. |
| `description` | `description` | Copied verbatim. |
| `model` | `model` | Use the bare Copilot CLI model ID, without the provider prefix. |
| — | `model-policy: required` | All nine agents require their authored model; unavailable models cause dispatch to fail. |
| `permissions` | `tools` | See Tool Mapping below. |
| `mode: primary` | *(omit `user-invocable`, defaults to shown)* | Only `conductor` is primary. |
| `mode: subagent` | `user-invocable: false` | All eight subagents. |
| — | `include-custom-instructions: true` | All eight specialists load the repository's instructions, including promoted facts. |
| `hidden` | *(no equivalent — omit)* | OpenCode's `hidden` controls listings, `@` discovery, and (V2) the subagent catalog; subagents ship `hidden: false`. Copilot's nearest concept, `user-invocable`, is already carrying the primary/subagent distinction above. |

The Copilot CLI exposes delegation through the `task` tool (`"agent"` alias). It
does not support the Local VS Code `agents:` allowlist. The Conductor's Routing
Table and closed-roster instructions govern which eight agents it may dispatch.
The eight specialists omit the delegation tool from their `tools` lists.
The CLI requires explicit opt-in for repository instructions in delegated agents.
Keep `include-custom-instructions: true` on the specialists and leave the session's
`--no-custom-instructions` option unused so the Facts Protocol remains effective.

### Tool mapping

Only the aliases this roster actually uses:

| OpenCode V2 action | Copilot tool alias |
|---|---|
| `read` | `"read"` |
| `edit` | `"edit"` |
| `shell` | `"execute"` |
| `grep` | `"search"` |
| `webfetch` / `websearch` | `"web"` |
| `subagent` | `"agent"` |

### Model ID mapping

| OpenCode `model` | Copilot `model` |
|---|---|
| `github-copilot/claude-opus-5.5` | `claude-opus-5.5` |
| `github-copilot/gpt-6.2-sol` | `gpt-6.2-sol` |
| `github-copilot/gpt-6-luna` | `gpt-6-luna` |
| `github-copilot/gemini-4-hydrogen` | `gemini-4-hydrogen` |

Use the hyphenated YAML field `model-policy: required` documented for
[Copilot CLI agent profiles](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli).
Copilot CLI 1.0.129 ignores the camel-case `modelPolicy` frontmatter field.

Start the CLI with `copilot --agent=conductor --model=claude-opus-5.5`.
Selecting Auto for the session makes subagents inherit its resolved model,
which breaks the cross-family review invariant. Keep the `continueOnAutoMode`
setting `false` (the default) to prevent fallback to Auto when a model rate limit
is reached. If the session switches to Auto, pause dispatch until the explicit
Conductor model is restored. Accept a Verifier result from an affected session
only after confirming the producers and Verifier used their pinned models;
otherwise rerun the affected work and verification. See the
[Copilot CLI configuration settings](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#configuration-file-settings)
and the
[Copilot CLI custom agents reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#custom-agents-reference).

### Scoped `edit` does not port

`investigator` and `researcher` hold `edit` scoped to `.agent-output/**` in OpenCode
— they write their own artifacts without touching the working tree. Copilot cannot
express a path-scoped tool grant, so both get an unscoped `"edit"`. The scope is
preserved by prompt discipline in the body (both name their exact output path) but is
**not harness-enforced in the Copilot format.** Do not read the unscoped `"edit"` in
`copilot/investigator.agent.md` or `copilot/researcher.agent.md` as license to widen
either role — the Constraints section in the body is still the actual boundary.

### Scoped shell does not port

`conductor` holds a `shell` grant in OpenCode scoped to an exact allowlist of git/gh
commands (see its frontmatter and its Shipping section) — every command not on that
list is denied by the permission engine itself. Copilot's `tools:` grant is a flat
boolean list with no per-command scoping, so `copilot/conductor.agent.md` carries an
unscoped `"execute"`. The git-only boundary there is enforced by the body's Shipping
section and Constraints alone — the same category of gap already accepted for
`investigator`/`researcher`'s `.agent-output/**` edit scope. Do not read the unscoped
`"execute"` in the Copilot Conductor as license to widen its job; Shipping is still the
actual boundary.

The same asymmetry applies in the other direction for `builder`, `mechanic`,
`verifier`, `adversary`, and `investigator`: their OpenCode `shell` rules deny every
git-mutation command bare and wrapped, which raises the bar for invariant 9 without
reaching enforcement — they are based on `"*": allow` and need to be, so a shell
indirection still gets through (see Shell patterns and compound commands).
Their Copilot mirrors keep the unscoped `"execute"` they always had, which was prompt-only
before and remains so.

`planner`, `scribe`, and `researcher` are the exception in both formats: they carry
a `shell` `"*": deny` rule in OpenCode and no `"execute"` in Copilot, so for those three the boundary is
real on both sides.

### Synchronization checklist

When modifying any agent body:

- [ ] Updated the body in both `opencode/` and `copilot/` — identical, character for
      character
- [ ] If frontmatter changed: applied the correct translation per the tables above
- [ ] Verified `description` is identical across both folders
- [ ] Body/frontmatter agreement, **in both directions**:
      - every capability the body assumes is actually granted — a missing grant is a
        hard failure in Copilot, where `tools:` is a strict allowlist, and invisible
        in OpenCode, where it silently defaults to allow
      - every capability the body **disclaims** is explicitly denied in OpenCode. A
        Constraints line saying "never touches git" is not a grant boundary. This is
        the direction that was wrong for three agents at once (see Default-Allow Is
        The Trap)

Verify mechanically rather than by eye — **run this after any change to any agent**:

```bash
python3 agents/lane-topology/validate.py
```

It exits non-zero on failure and covers body parity plus everything below. Each check
exists because that exact mistake was made here and was **not visible by reading the
files** — which is the whole argument for having it:

| Check | The failure it catches |
|---|---|
| Body parity, opencode ↔ copilot | Silent divergence between the two formats |
| Native V2 frontmatter — `permissions` list, well-formed rules, no V1 field or action name | A V1 key that V2 silently translates or ignores, so the file stops saying what runs |
| `shell`, `subagent`, `webfetch`, `websearch` denied by name | The default-allow trap — three agents held unrestricted shell, all eight could dispatch |
| Forbidden commands resolved through real pattern semantics, whole-string and per-command | A deny that is present but *shadowed* by a later rule, bare and wrapped (`cd x && git merge …`) |
| Sandboxed `edit` resolves correctly for a source path *and* `.agent-output/` | The rule-ordering inversion that denied every path, including the one the grant existed for |
| Conductor allowlist resolves exactly | `checkout -- .`, `commit --amend`, `add -A` creeping back in |
| Verifier is cross-family from every producer | Invariants 3 and 4, including the Investigator's map channel |
| Routing table ↔ files on disk | A dispatch identifier that resolves to nothing |
| `AGENTS.md` roster ↔ real model pins | This table drifting from reality after a repin |

> [!IMPORTANT]
> The checks resolve permissions the way OpenCode V2 does — **base policy first, last
> matching rule wins, compound commands checked per command** (and whole-string as
> well, for commands the scanner cannot split) — rather than grepping for pattern text. A
> deny that is present but shadowed reads correct and does nothing, and that is the
> failure this repository actually shipped. Do not replace these with string matching.

---

## Invariants

These are the properties the topology depends on. Breaking one is a redesign, not an
edit — if you change one, update `README.md` and `conductor.md` in the same
change and say what replaced it.

1. **Only the Conductor has `subagent`.** Nested subagent delegation does not run
   reliably in OpenCode. Every dispatch is one level deep. A subagent that needs
   another agent returns an up-ramp or escalation notice instead. All eight subagents
   carry an explicit `subagent` `"*": deny` rule — omitting it grants the action (see
   Default-Allow Is The Trap).

2. **The Conductor produces nothing and reviews nothing.** No source reads, no grep,
   no test runs, no artifacts, no reviews. Its `read` is for the personal profile, ledger, and artifact
   files; its `edit` is for the ledger. This is what keeps its context routing-shaped
   over a long session.

3. **The Verifier is cross-family from every producer.** Currently satisfied by a
   static Gemini pin against a roster of Claude and GPT producers. **Adding a
   Gemini-family producer breaks this.** Fix it by pinning that producer to another
   family — not by relaxing the requirement.

   **The Investigator counts as a producer for this purpose**, even though nothing
   reviews its findings. Its `MAP` is carried into the Verifier's brief and the
   Verifier is told to start from it rather than rebuild it — so a same-family map is
   a same-family model of the codebase that the reviewer is instructed not to
   re-derive. That is the shared-blindspot failure invariant 10 exists to prevent,
   arriving through a channel invariant 10 does not cover. This is why the
   Investigator is pinned to GPT and not to Gemini.

4. **The Builder is GPT-pinned.** This is structural, not a preference: it makes code
   — the highest-risk artifact — cross-family from both the Verifier (Gemini) and the
   Adversary (Claude) with no routing logic.

   Plans get no such guarantee. The Planner is pinned to Claude Opus 5.5, the same
   model as the Adversary, so the Adversary's review of a Plan or Design Brief is
   same-model. This is a known, accepted gap: the Verifier's cross-family review
   (invariant 3) is the independent control on plans.

5. **The Verifier executes.** It runs the build and test suite itself. No lane
   advances on a working agent's self-reported green. Removing `shell` from the
   Verifier removes the topology's main reliability property.

6. **Verdicts are exactly `PASS` / `FIX` / `ESCALATE`.** One field, three values. Do
   not add a fourth, a conditional pass, or a separate outstanding-items count. A
   missing or malformed verdict is treated as `FIX`, retried once, then escalated —
   never as `PASS`.

7. **Every loop has a hard cap.** Two fix cycles per artifact; two Socratic rounds per
   plan; two attempts per failing agent. Each cap has a defined action on exhaustion.
   No loop in this topology may be open-ended.

8. **The classifier is a lookup, first-match-wins.** If lane selection becomes a
   judgment call, the system loses the property it is named for. Fix misclassification
   by tightening trigger wording, not by adding discretion.

9. **Only the Conductor ships, and only the safe verbs.** Once every gating verdict
   for a lane that produced a diff (MECHANICAL, DIRECT, BUILD) is `PASS`, the
   Conductor may `git add`/`commit`/`push` and open a PR (`gh pr create`) — see
   `conductor.md` → Shipping. **No agent, including the Conductor, ever merges,
   rebases, resets, or force-pushes, in any lane, under any circumstance.** Merging a
   PR stays a human action, always. **Undoing landed work is `git revert`** — a new
   commit, on a branch, verified and shipped like any other change. See the REVERT
   lane in `conductor.md`. That lane does not relax this line; it exists so nobody
   reaches past it under pressure.

   For the Conductor this is **permission-enforced**: its `shell` rules are based on
   `"*": deny`, so only the enumerated safe verbs run at all, and `merge`, `rebase`,
   `reset`, `cherry-pick`, `gh pr merge`, force-push, and `git checkout` other than
   `-b` are all denied outright.

   For the other eight it is **enforced in layers, and the layers are not equal.**
   `planner`, `scribe`, and `researcher` carry a `shell` deny-all — nothing runs, full stop.
   The five that need shell to build and test (`builder`, `mechanic`, `verifier`,
   `adversary`, `investigator`) are based on `shell` `"*": allow` with git and `gh` denied
   both bare and wrapped; that stops the ordinary case and does not stop a determined
   one (see Shell patterns and compound commands). Do not describe those five
   as permission-enforced. The real control is that nothing ever *asks* them to ship.

10. **Facts propagate; reasoning does not flow sideways.** Agents return a `FACTS:`
    block; the Conductor is the single writer that collects it and carries it into
    later briefs. A producing agent's *justification* for its choices must never
    reach that same artifact's reviewer — that anchors the independent review to the
    producer's frame and silently voids the cross-family control. Rationale flows
    forward to the Conductor and to the next producer, never sideways to a peer
    reviewer. See `conductor.md` → Facts Protocol.

---

## Roster Closure — the failure this topology actually hit

OpenCode always offers `general` (full tool access, no role constraint). It is
permanently available as an escape hatch, and it will be taken whenever the roster
leaves a request with no legal move.

**Observed in real use.** A request combined external research with writing a file.
The Conductor read the roster as having no agent that could do both — `researcher`
was the web agent and could not write to the tree, `scribe` was the writer and was not
the web agent — so it dispatched `general`, which then ignored the brief and did its
own thing. Asked afterward, it explained the correct decomposition perfectly. **The
reasoning was available in retrospect and not at the decision point.**

> [!NOTE]
> The original write-up of this incident said `scribe` "had no web access." That was
> wrong on the mechanics: `scribe` declared no `webfetch`/`websearch` key at the time,
> which under OpenCode's defaults *granted* both (see Default-Allow Is The Trap). The
> Conductor was routing off the roster's **stated roles**, not its effective
> permissions — which is the more interesting finding and the one that survives.
> Both keys are now explicitly denied on `scribe`, so the description and the grant
> finally agree.

Two rules follow, and both are load-bearing.

**1. Close the escape hatch explicitly.** `conductor.md` bans `general` and `explore`
unconditionally — not "if the roster fails to load," which was the original and
useless framing. A rule stated as a diagnostic for a *config* problem does not fire
when the config is healthy and the agent simply finds the roster inconvenient.

**2. Any two agents must compose without a third.** When adding or narrowing an
agent, check the roster for a plausible request that no single agent can serve. If
one exists, either the Conductor has an explicit decomposition path for it, or the
gap gets filled by `general` the first time it comes up.

This is why `researcher` and `investigator` hold `edit` scoped to
`.agent-output/**`. It is not a relaxation of their read-only role — the working
tree is still off limits — it is what lets them hand a large artifact to the next
agent by path instead of pushing it through the Conductor's context, which is re-sent
on every turn.

> [!WARNING]
> **Rule order matters, and the failure is silent.** OpenCode evaluates permission
> patterns in order and **the last matching rule wins**, so the catch-all `"*"` goes
> **first** and the specific grant after it:
>
> ```yaml
> permissions:
>   - { action: edit, resource: "*", effect: deny }                 # catch-all FIRST
>   - { action: edit, resource: ".agent-output/**", effect: allow } # override AFTER
> ```
>
> Both agents originally shipped this inverted — `".agent-output/**": allow` first,
> `"*": deny` last — which made `"*"` the last match for every path and denied them
> **all** edits, including the directory the grant was written for. The roster-closure
> fix was therefore inert: `researcher` still could not write, and the two-concern
> request that caused the original `general` dispatch would have reproduced exactly.
>
> This is the same lesson one layer down. The block *reads* correct, OpenCode raises
> no error, and nothing surfaces until an agent quietly fails to produce its artifact.
> Authoritative source:
> `skills/agent-creator-opencode/references/v2/permissions.md` → rule matching. Load that skill before editing any OpenCode frontmatter.

Both failures above share one root, and it generalises past agent selection.

> [!IMPORTANT]
> **A rule that requires reasoning at the decision point will lose to a convenient
> default.** Prefer closed sets, lookups, and unconditional prohibitions over
> guidance the agent has to weigh. This is the same principle the lane classifier is
> built on; agent selection needed it too and did not have it.

### The same gap, in the other direction: fan-out

The roster gap made the Conductor reach for one agent that was *too broad*. The
absence of a fan-out rule made it use one agent where several were needed — a
request producing six independent files was handled by a single dispatch.

Both are the same missing question: **how many dispatches does this request need?**
The original design only ever answered "which agent," never "how many."

`conductor.md` now carries a dependency test — *does producing A require knowing the
contents of B?* Yes means one artifact and one dispatch; no means separate artifacts
and separate dispatches. The Conductor states the count out loud before dispatching,
because an unstated count defaults to one.

Note that this is a **context-quality** rule, not a concurrency rule. An agent
producing many independent outputs in one run degrades on the later ones. That is
true whether or not the harness runs dispatches in parallel, which remains
unverified and does not matter to the decision.

---

## Changing an Agent

- **Body change** (anything after the frontmatter `---`) → update it in both
  `opencode/<name>.md` and `copilot/<name>.agent.md`, identically. A body that
  diverges between the two is a bug.
- **Model change** → update the `model:` field in both formats (see Model ID
  Mapping), then update that agent's *Model Selection Rationale* section (body — so
  update it once, in both files). If the change alters the agent's model *family*,
  check invariants 3 and 4 before proceeding.
- **Tool change** → update `permissions:` in `opencode/` and `tools:` in `copilot/`
  (see Tool Mapping), and the agent's Constraints section in the body. Granting
  `subagent` (`"agent"` in Copilot) to a subagent violates invariant 1.
- **Role change** → update the agent file in both formats, the Conductor's routing
  table (body — updates both automatically once synced), the classifier table if
  lane assignment changed, and the README roster.
- **Any change touching lanes, verdicts, or caps** → update `conductor.md` /
  `conductor.agent.md` first; it is authoritative. Then reconcile the README.
- Run the synchronization checklist above, then `python3 agents/lane-topology/validate.py`,
  before considering the change done.

---

## Adding an Agent

An agent earns a slot only by providing either a **distinct cognitive job** or a
**distinct cost tier**. "This stage feels like it deserves an agent" is not a reason —
every agent is a dispatch, a handoff, and a place for context to be lost.

1. Write the canonical agent in `opencode/` as `<identifier>.md` — the filename is
   the dispatch identifier, and there is no `name:` property. Ship `hidden: false`
   (see OpenCode Discovery Notes)
2. Copy the body verbatim to `copilot/<identifier>.agent.md`, applying the Copilot
   CLI frontmatter mapping above, including `model-policy: required`.
3. Add it to the roster table above, with its model family
4. Check invariants 3 and 4 against its model family
5. Add it to the Conductor's routing table (body — covers both formats once synced)
6. Add a classifier trigger if it introduces a lane, or name the lane it serves
7. Add it to the README roster and model-tier table
8. Run `python3 agents/lane-topology/validate.py` — it will fail until the roster
   table, the routing table, and the permission denies all include the new agent

---

## Agent File Structure

Every agent file carries these sections. Keep them in this order.

1. Frontmatter (native OpenCode V2) — `description`, `model`, `permissions`, `mode`,
   and `hidden: false` on subagents. There is no `name:` property; the filename is the identifier
2. `# <Name>` and `## Role` — what it does and, where non-obvious, why it exists
3. `## Inputs` — the brief it receives from the Conductor, as a fenced block
4. `## Working Protocol` — how it does the work
5. `## Outputs` — the structured return block
6. Up-ramp / escalation criteria — when it stops instead of continuing
7. `## Model Selection Rationale` — the pin, the family, and the argument for it
8. `## Constraints` — the hard "does not" list

Keep files short. Prompt length is both a resilience cost and a direct token cost —
every line competes for attention with every other line, and the primary agent's
prompt is re-sent on every turn of every session.

Current state: `conductor.md` is 376 lines, every other agent is under 200.
The Conductor is the one that should worry you, because it is the file that gets
re-sent most often. It is a standing candidate for the skills refactor below.

> [!NOTE]
> **Planned: move methodology into skills.** OpenCode discovers skills globally from
> `~/.agents/skills` and follows the Agent Skills standard, including progressive
> disclosure — so procedural knowledge loads only when it is actually triggered,
> instead of on every dispatch.
>
> An agent file should carry only what a skill cannot: the **model pin**, the **tool
> permissions**, the **role boundary**, and the **output contract** the Conductor
> parses. Everything else is a skill.
>
> Clear candidates already written into these files:
> `adversary.md` → Review Discipline (trust boundaries, hostile input,
> fail-closed, what leaks, what was removed) ·
> `scribe.md` → Markdown Standards (largely duplicates the existing
> `google-style-docs` and `markdownlint-validator` skills) ·
> `planner.md` → the AD format and RFC 2119 requirement templates ·
> `investigator.md` → the hypothesis-first protocol.
>
> The model pin is the one thing that genuinely cannot become a skill, and it is
> load-bearing here: dynamically spawned agents inherit the session model, which
> would collapse both the cross-family review control (invariants 3 and 4) and the
> four-tier cost ladder into a single model.

---

## Relationship to the Matrix Topology

`agents/matrix-topology/` is the predecessor and remains published and usable. The
two are independent: separate agent directories, separate harness configs, separate
symlink targets. Switching between them is re-pointing `~/.config/opencode`.

Changes to one do **not** propagate to the other. They are different patterns, not
different formats of the same pattern.
