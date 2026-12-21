# The Lane Topology

A multi-agent development pattern that sizes itself to the work: process is assigned
**mechanically, before any work starts**, instead of every task running the same
lifecycle.

All agent files for this topology live at
[`agents/lane-topology/`](https://github.com/CowboyLogic/ai-dev/tree/main/agents/lane-topology)
in the repository. It ships in two client formats — [OpenCode](#installing-it-opencode)
(canonical) and [GitHub Copilot](#installing-it-github-copilot) (derived, same
prompts, translated frontmatter).

<!-- artifact-sync:inventory:start -->
| Kind | Name | Status | Source |
|---|---|---|---|
| Client | OpenCode | Canonical | [opencode/](https://github.com/CowboyLogic/ai-dev/tree/main/agents/lane-topology/opencode) |
| Client | GitHub Copilot | Derived mirror | [copilot/](https://github.com/CowboyLogic/ai-dev/tree/main/agents/lane-topology/copilot) |
| Harness | OpenCode | Runtime configuration | [opencode-lane/](https://github.com/CowboyLogic/ai-dev/tree/main/harness/opencode-lane) |
<!-- artifact-sync:inventory:end -->

---

## What Problem Does This Solve?

It is the successor to the [Matrix Topology](matrix-topology.md), built on the same
core ideas — separate the producer from the reviewer, review cross-family, keep
delegation one level deep — and fixing what made that pattern expensive to use
day-to-day:

1. **There was no middle.** Work was either a two-line express change or a
   nine-stage lifecycle. A real bugfix, a refactor, or "how should I approach this"
   got the wrong one.
2. **Nothing asked questions.** There was no mode for "I know what I want, I don't
   know how to get there" — where a lot of real work actually lives.
3. **Green was self-reported.** The reviewer was read-only. Nobody independently
   confirmed the tests actually ran.

---

## The Lanes

Every request is classified into one of six lanes by a **table lookup, not a
judgment call** — first match wins.

| Lane | Trigger | Agents | Feels like |
|---|---|---|---|
| **REVERT** | Undo something already committed or shipped | Conductor + Verifier | Seconds — a revert commit on a branch |
| **MECHANICAL** | Textual/config change, no logic, no new dependency | Mechanic → Verifier | Seconds |
| **INVESTIGATE** | A question, or a bug with unknown cause | Investigator | Read-only, ends in an answer |
| **DIRECT** | Scope understood, approach obvious, bounded blast radius | Builder → Verifier | Minutes |
| **PLAN** | Goal known, approach isn't; a tradeoff; a contract change | Planner (Socratic) → Verifier | One question round, then a plan |
| **BUILD** | Net-new with no existing shape to follow | Planner → Builder → Verifier → Scribe → Verifier | The full lifecycle |

When two lanes both apply, the Conductor takes the lighter one — except a new
architectural decision, a public contract change, or a security-critical surface
always takes the heavier lane, no matter how small the diff looks.

An INVESTIGATE lane ends in findings, not a change. The Conductor then re-classifies
the original request plus the findings, so "the fix is a one-line guard" becomes
DIRECT and "the whole session model is wrong" becomes PLAN.

See the [Lane Topology README](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/README.md)
for the full pattern — the Socratic planning protocol, verification-by-execution,
cross-family review, security bands, and the Facts Protocol that carries durable
findings between agents without re-deriving them.

---

## Agent Roster

<!-- artifact-sync:roster:start -->
| Agent | Model | Role | Source |
|---|---|---|---|
| **Conductor** | `github-copilot/claude-opus-5.5` | Primary interactive agent | [conductor.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/conductor.md) |
| **Adversary** | `github-copilot/claude-opus-5.5` | Security review | [adversary.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/adversary.md) |
| **Builder** | `github-copilot/gpt-6.2-sol` | Implementation | [builder.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/builder.md) |
| **Investigator** | `github-copilot/gpt-6.2-sol` | Codebase comprehension and root-cause analysis | [investigator.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/investigator.md) |
| **Mechanic** | `github-copilot/gpt-6-luna` | Trivial mechanical edits — typos, version bumps, config values, formatting, comments, log lines, mechanical renames | [mechanic.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/mechanic.md) |
| **Planner** | `github-copilot/claude-opus-5.5` | Socratic planning, design, and specification | [planner.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/planner.md) |
| **Researcher** | `github-copilot/gpt-6-luna` | External information retrieval | [researcher.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/researcher.md) |
| **Scribe** | `github-copilot/gpt-6-luna` | Documentation | [scribe.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/scribe.md) |
| **Verifier** | `github-copilot/gemini-4-hydrogen` | Cross-family review of every artifact and diff that leaves a lane | [verifier.md](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/opencode/verifier.md) |
<!-- artifact-sync:roster:end -->

The Conductor is the only agent you talk to and the only one with dispatch
authority (`mode: primary`); the other eight are subagents it routes work to. It
does not read source, write code, or review anything itself — every one of those is
a dispatch, which is what keeps its context small enough to stay coherent over a
long session.

At startup, the Conductor reads the user's `about-me` profile directly from a
trusted personal location. This protects the profile from project-level skill
name collisions and tool approvals. If the trusted profile is unavailable, the
Conductor continues without personal context.

---

## Verification Is Executed, Not Claimed

The Verifier **runs the build and the test suite itself** before reviewing anything
— a working agent's "it's green" is a claim, and the Verifier is where it becomes
evidence. It also hunts gaps before bugs: the unhandled case, the requirement with
no test, the error path that returns success.

Every review resolves to exactly one of three verdicts — `PASS`, `FIX`, or
`ESCALATE` — so a verdict can never half-agree with itself, and a missing verdict is
always treated as `FIX`, never as an implicit pass.

Reviewers run cross-family from whoever produced the artifact: the Verifier is
statically pinned to Gemini, and the Builder — the highest-risk artifact producer —
is pinned to GPT, so code is cross-family from both of its reviewers by
construction.

---

## Installing It: OpenCode

OpenCode is the canonical format. Symlink the harness config and the agent
directory into a **real** `~/.config/opencode/` directory — do not replace the
directory itself, OpenCode keeps its own state there.

```bash
git clone https://github.com/CowboyLogic/ai-dev ~/src/ai-dev

mkdir -p ~/.config/opencode
ln -sfn ~/src/ai-dev/harness/opencode-lane/opencode.jsonc  ~/.config/opencode/opencode.jsonc
ln -sfn ~/src/ai-dev/harness/opencode-lane/guardrails.md   ~/.config/opencode/AGENTS.md
ln -sfn ~/src/ai-dev/harness/opencode-lane/commands         ~/.config/opencode/commands
ln -sfn ~/src/ai-dev/agents/lane-topology/opencode          ~/.config/opencode/agents
```

> [!IMPORTANT]
> The `opencode/` agents use native **OpenCode V2** frontmatter (an ordered
> `permissions` rule list with V2 action names such as `shell` and `subagent`).
> Subagents ship `hidden: false`, which V2 requires for the Conductor to dispatch
> them. Do not point an OpenCode V1 client at these files.

`default_agent` is `conductor`. See the
[README's Deploying It section](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/README.md#deploying-it)
for the Windows junction commands and the two verification checks worth running
after every re-point.

---

## Installing It: GitHub Copilot

The [`copilot/`](https://github.com/CowboyLogic/ai-dev/tree/main/agents/lane-topology/copilot)
directory mirrors the same nine agents for the GitHub Copilot CLI. It shares the
OpenCode prompts and translates `permissions` to `tools`, `mode` to
`user-invocable`, and model pins to bare CLI model IDs with `model-policy: required`.
See
[`agents/lane-topology/AGENTS.md`](https://github.com/CowboyLogic/ai-dev/blob/main/agents/lane-topology/AGENTS.md#copilot-format--synchronization)
for the full mapping.

From a local clone at `~/src/ai-dev`, copy the profiles into the CLI's user-level
agent directory, using `COPILOT_HOME` when set. For repository-specific installation,
use `.github/agents/` in the target repository. Personal profiles take precedence
over project profiles with the same agent ID, so update or move any conflicting
personal profiles when using a project-specific roster. See the
[Copilot CLI configuration directory](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference)
and [custom agent locations](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#custom-agent-locations).

<!-- artifact-sync:install:start -->
```bash
# Install all 9 agents
lane_copilot_agents_dir="${COPILOT_HOME:-$HOME/.copilot}/agents"
mkdir -p "$lane_copilot_agents_dir"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/conductor.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/adversary.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/builder.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/investigator.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/mechanic.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/planner.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/researcher.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/scribe.agent.md" "$lane_copilot_agents_dir/"
cp "$HOME/src/ai-dev/agents/lane-topology/copilot/verifier.agent.md" "$lane_copilot_agents_dir/"
```
<!-- artifact-sync:install:end -->

Start a session with the Conductor and its explicit model:

```bash
copilot --agent=conductor --model=claude-opus-5.5
```

Auto model selection makes subagents inherit the session model. Keep
`continueOnAutoMode` set to `false` (the default) in the effective Copilot CLI
settings to prevent automatic fallback on model rate limits. If the session
switches to Auto, pause dispatch and restore the explicit Conductor model before
continuing. Count a Verifier result from an affected session as cross-family only
after confirming the actual models used by the producers and the Verifier match
their pins. If any model is unknown or different, rerun the affected work and
verification after restoring the explicit model. See the
[Copilot CLI configuration settings](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#configuration-file-settings).

The CLI's `task` tool supports custom agent dispatch. The Conductor's prompt
restricts dispatch to the Lane roster.
All eight specialists set `include-custom-instructions: true` so they load the
repository's conventions and promoted facts. Leave custom instructions enabled
throughout the Lane session.
See the [Copilot CLI custom agents reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#custom-agents-reference).

> [!NOTE]
> Model pins and tool permissions are per-format frontmatter, not portable prompt
> content — installing the Copilot mirror gets you the same lane discipline and
> review loop, translated to what Copilot's agent schema can express. Path-scoped
> `edit` grants (Planner, Investigator, and Researcher, scoped to `.agent-output/**` in
> OpenCode) do not port; see the AGENTS.md mapping linked above for the tradeoff.
