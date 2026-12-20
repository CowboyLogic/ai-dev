# Changelog

Changes to the `client-config-claudecode` skill, newest first.

## 2026-12-20 — v2.14 (family standard: structure only; basis unchanged)

Basis unchanged: Claude Code 2.1.353. No reference file changed, and no claim was re-verified.

- `SKILL.md`: added `license: MIT` and a `Basis:` line.
- `SKILL.md`: "Settings file locations" is now "Config file map".
- `README.md`: rewritten to the family outline (Overview, Scripts, Evaluation results, Official
  Documentation) with the standard version banner.

## 2026-12-20 — v2.13 (one manifest schema, fetch script and self-update procedure; basis unchanged)

Basis unchanged: Claude Code 2.1.353. No reference file changed, and no claim was re-verified.

- `assets/sources.json` moved to `sources.json`, schema version 1. Release notes are the repository
  `CHANGELOG.md`; the `sections_to_extract` lists are folded into each reference's `covers` text.
- `scripts/update-references.py` is now the script the four client-config skills share: `fetch`,
  `release-notes`, `reconcile` and `report`. Fetching a source no longer counts as reviewing it,
  and a run with a failed URL keeps and records nothing. Python 3.10 or later.
- `scripts/update-references.py report --format pr-table` prints the "Sources checked" table of a
  weekly refresh PR.
- `SKILL.md`: the self-update procedure is the shared one, with the `validate-settings.py` sync
  under "Client-specific checks".
- No source has a reconciled baseline yet, so the first refresh reads every source.
- Reconciliation is recorded per reference mapping, so a new mapping or a changed `covers` is unreconciled;
  a release window is also checked against the published releases, so a gap in the notes fails.

## 2026-12-20 — v2.12 (verified against Claude Code 2.1.353)

Basis: Claude Code 2.1.353 (published to npm 2026-12-18; `latest` and `next`, `stable` is 2.1.352),
the 2.1.347–2.1.353 changelog (read from the repository `CHANGELOG.md`), and the
`code.claude.com/docs` pages fetched 2026-12-20. The Claude Code binary was not run. Claims only
the changelog supports are labeled "changelog only".

- `references/hooks.md`: documents `UserPromptSubmit` `attachments` (v2.1.348), the changed `defer`
  behavior (interactive sessions use the normal flow; several deferred calls keep only the first;
  v2.1.349), `idle_prompt` in terminal and background sessions only, the `ConfigChange` `skills`
  matcher scope, the `/plan` sidebar and `ExitPlanMode` hook matchers (v2.1.346), `mcp_tool`
  handlers on `PermissionRequest`, the wider list of variables a hook doesn't inherit, and hooks
  that add a secret (from February 16, 2027). `Stop` `reason` is no longer documented as required.
  The docs dropped their "no `$CLAUDE_MODEL`" sentence. Changelog only: `SubagentStop` blocking for
  `SubagentHandback` subagents, `mcp_tool` hooks blocking when their connection is lost, a stderr
  warning for failed managed hooks in `claude -p`, `PostToolUse` seeing an empty success for
  commands that move to the background, and user-settings `disableAllHooks` winning over project
  settings (v2.1.353).
- `references/settings-schema.md`: adds `inferenceIdpOidc` (v2.1.347), `allowNestedModelAccessUnderForceLogin`,
  `allowMobileSimulatorToolsOutsideSandbox` and `showNotificationPreviews` (v2.1.348); updates
  `disableDirectMcpSkills` (cloud providers from v2.1.347, January 21, 2027 default change),
  `modelPricing` (`cacheWrite5m`/`cacheWrite1h`, `longPrompt`), `advisorModel` (deprecated,
  off from January 2027), `idleCompaction` (resume summary) and `skipAutoPermissionPrompt` (does
  nothing from v2.1.353); records `feedbackDrafts` as removed (December 7, 2026). Changelog only:
  `sandbox.network.allowLocalPorts` (macOS, v2.1.352), the sandbox startup-file and trailing-space
  path changes, approval for a gateway's `sandbox.autoAllowBashIfSandboxed`, and `claude doctor`
  sandbox warnings.
- `references/permissions.md`: plan mode and the classifier (including prompts replacing the review
  from February 16, 2027), the `/plan` sidebar, auto mode on all providers with minimum versions,
  file-reading and untraceable commands under `blockReadsOutsideWorkingDirectories`, MCP event
  subscriptions, skills loading from `settings.local.json` `additionalDirectories` (v2.1.349),
  trust-dialog wording, `disallowed-tools` semantics. Changelog only: `xargs` no longer covered by
  allow rules, Agent SDK read-only Bash with shell syntax, `git status`/`diff`/`log` prompts,
  parameter-level MCP deny and ask rules (v2.1.352), auto mode showing Claude your block rules.
- `references/mcp.md`: Skills over MCP are generally available (changelog, v2.1.353); connector
  skills need v2.1.347, cloud-session and cloud-provider support, 16 MiB per skill; new "MCP
  events, discovery cache and OAuth" section (the docs say events need v2.1.345, the changelog
  lists them under v2.1.349: recorded, not resolved). Changelog only: MCP tasks in forks and
  subagents, removal of the experimental XAA sign-in.
- `scripts/validate-settings.py`: type-checks the new keys from v2.11 and the new managed keys,
  validates `inferenceIdpOidc`, moves `feedbackDrafts` to removed keys and
  `skipAutoPermissionPrompt` to deprecated keys, accepts `showNotificationPreviews` as a global
  config key.
- `skills/agent-creator-claudecode`: the sub-agents frontmatter field table is unchanged. The
  tools reference adds `CodeHost` to the tools removed from every subagent and records the
  changelog-only change of the concurrent-subagent default (64, or 32 with 4 GB of memory or less,
  v2.1.349; the docs still say at least 20).
- Review follow-up: `references/hooks.md` no longer calls `"continue"` the `onFailure` default. Unset
  behaves like `"continue"` on most events, except Windows shell-form hooks without Git Bash (hooks
  docs) and `mcp_tool` hooks that lose their server connection (changelog only). The failure list
  now includes an `mcp_tool` hook whose server isn't connected. `references/mcp.md` now says the
  HIPAA limit on MCP skills does not apply on a cloud provider, where the administrator decides
  (mcp docs).
- Review follow-up: `references/settings-schema.md` and `scripts/validate-settings.py` now match the
  settings reference's "Variables Claude Code ignores in `env`" section and the env-vars page.
  Added for project and local settings: the three OAuth sign-in variables, the `CLAUDE_AX_*`
  family, `OTEL_RESOURCE_INCLUDE_HOST`, `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR`,
  `CLAUDE_CODE_EXPERIMENTAL_MCP_EVENTS`, `CLAUDE_CODE_DISABLE_EARLY_KEY_GUARD`,
  `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION`, `CLAUDE_CODE_MCP_TOOL_DISCOVERY` and
  `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE` (managed settings can only keep Code Mode off). Added for
  every file: eight launch-environment-only variables. `CLAUDE_CODE_DISABLE_ADMIN_ENV_UNION` is no
  longer named on those pages; it was kept and marked as not re-verified.
- `assets/sources.json` and the `SKILL.md` source table add `env-vars.md` to the settings-schema
  sources, so the next refresh fetches the page those restrictions come from.

Not covered (outside the four `sources.json` pages): Code Mode, mods, plugins and `pluginRedirects`,
the self-hosted runner, the Claude apps gateway, VS Code, terminal and accessibility items, Desktop
and SSH items, OpenTelemetry additions, Remote Control, Claude Code on the web, Code Review, and
environment variables outside those pages.

## 2026-12-13 — v2.11 (verified against Claude Code 2.1.346)

Basis: Claude Code 2.1.346 (published to npm 2026-12-11; `latest` and `next`, `stable` is 2.1.332),
the 2.1.338–2.1.346 changelog (read from the repository `CHANGELOG.md`, which has no 2.1.338, 2.1.342,
2.1.343 or 2.1.344 heading), and the `code.claude.com/docs` pages fetched 2026-12-13. The Claude
Code binary was not run. Claims only the changelog supports are labeled "changelog only".

- `references/hooks.md`: documents the `Interrupt` event (v2.1.335+; now in the hooks docs): events
  row, `source`/`reason`/`via` input, matcher on `source`, ignored output and `async`, 30 s default
  timeout. Replaces last week's "changelog only, unplaced" note. Adds `${CLAUDE_PROJECT_DIR}` after
  `/cd` (v2.1.345), hook approvals in auto mode (v2.1.345), and the `http` hook host needing
  `sandbox.network.allowedDomains` with the sandbox on. Changelog only: `InstructionsLoaded` also
  fires when Claude reads an `AGENTS.md` (v2.1.346); tool, permission and `Stop` hooks receive
  `model` and `context_window.context_window_size` (v2.1.345; the docs still list `model` only for
  `SessionStart`).
- `references/settings-schema.md`: adds `customHeadersHelper` (v2.1.341), `desktopMcpServersListScope`
  (managed), `precomputeCompactionEnabled`, `sandbox.credentials.preset` (v2.1.341),
  `sandbox.allowNewRepositories` (macOS, v2.1.346), the `anthropic-skills` reserved name and the
  `DISABLE_TELEMETRY`/`DO_NOT_TRACK` syncing note for `syncClaudeAiSkills`, and the v2.1.345
  `autoAllowBashIfSandboxed` behavior in auto mode. Changelog only: managed
  `sandbox.allowManagedExcludedCommandsOnly` and `lockedEffortLevel` (neither is in the
  settings-reference docs), the read-only Claude Code program in the sandbox, and the Linux sandbox
  using the system `bwrap` and `socat`.
- `references/permissions.md`: hook approvals in auto mode, sandbox auto-allow in auto mode and plan
  mode, and file transfers to connectors (permission-modes and mcp docs). Changelog only: accept-edits
  `mv` prompts (v2.1.340), managed `permissions.webFetchAllowRulesSkipAsk` and auto-mode checks of
  hook-script edits (v2.1.345), and removal of auto mode's one-time outside-directory read question
  (v2.1.339).
- `references/mcp.md`: adds `desktopMcpServersListScope`. Changelog only: background MCP results over
  50,000 characters saved to a file (`anthropic/maxResultSizeChars`, v2.1.345) and `--callback-port`
  (v2.1.341).
- `scripts/validate-settings.py`: accepts the `Interrupt` hook event, `customHeadersHelper`,
  `precomputeCompactionEnabled`, `desktopMcpServersListScope` (managed-only, enum
  `code`/`all`/`off`), and type-checks `precomputeCompactionEnabled`, `customHeadersHelper` and `sandbox.allowNewRepositories`, and validates `sandbox.credentials.preset` (`standard` or `none`; an explicit `null` is an error, because the settings reference documents a string and no null value); warns when
  `sandbox.allowNewRepositories` or `credentials.preset` appears in project or local settings.
- `skills/agent-creator-claudecode`: the sub-agents docs field table is unchanged apart from the
  `plan` row link, so the field list and validator are unchanged; verification banners and dates are
  refreshed.

Not covered (outside the four `sources.json` pages): Code Mode, mods, plugins, the self-hosted runner,
the Claude apps gateway, VS Code and terminal UI items, Desktop admin console items, OpenTelemetry
additions, and environment variables outside those pages.

## 2026-12-06 — v2.10 (verified against Claude Code 2.1.337)

Basis: Claude Code 2.1.337 (published to npm 2026-12-04; `latest` and `next`, `stable` is 2.1.332),
the 2.1.333–2.1.337 changelog (read from the repository `CHANGELOG.md`), and the
`code.claude.com/docs` pages fetched 2026-12-06. The Claude Code binary was not run. Claims only
the changelog supports are labeled "changelog only".

- `references/settings-schema.md`: adds the managed-only `allowedAdminConsoleOrgUUIDs` key
  (v2.1.336; settings-reference and managed-settings docs) and the `/status` "Partly applied
  sources" line. `modelSettings` now lists its `autoCompactWindow` field (v2.1.288; the `/config`
  Auto-compact window row saves there from v2.1.334), which the row had left out. Changelog only:
  an Enterprise Admin Console organization's hooks and status line apply at sign-in, and sign-in
  keeps the machine's managed allow rules and default mode.
- `scripts/validate-settings.py`: recognizes `allowedAdminConsoleOrgUUIDs` as a managed-only key
  and validates `modelSettings.<model>.autoCompactWindow` (`"auto"` or an integer of 100000 or
  more). `scripts/show-settings.py`: the `modelSettings` note now names `autoCompactWindow`.
- `references/mcp.md`: adds `claude mcp add --web` (docs: v2.1.330, v2.1.332 on Team and
  Enterprise). Changelog only: `allowedMcpServers` no longer blocks Claude Code's own Artifacts
  server (v2.1.337).
- `references/permissions.md`: `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR` and the v2.1.337
  `is_error` result for a run where auto mode could not check an action (env-vars docs). Changelog
  only: auto mode reviews more Bash and PowerShell commands (v2.1.336).
- `references/hooks.md`: documents `tool_response.bashEditDiff` for `PostToolUse`, including the
  `createdFiles` and `deletedFiles` fields (v2.1.335; hooks docs). Records the `Interrupt` event
  in a note below the events table as changelog only and unplaced: the hooks docs page does not
  list it, so it may be a mod event.
- `skills/agent-creator-claudecode`: the sub-agents docs field table is unchanged, so the field list
  and validator are unchanged; verification banners and dates are refreshed.
- Not covered: the 2.1.333–2.1.337 changes to Code Mode, mods, plugins, self-hosted runners, the
  gateway, VS Code and the terminal UI; the `built_in` field on MCP server details that hooks
  receive (v2.1.337, changelog only, no documented hook shape); and environment variables outside
  the four docs pages in `sources.json` (for example `CLAUDE_CODE_WEBFETCH_SILENCE_MS`).

## 2026-11-29 — v2.9 (verified against Claude Code 2.1.332)

Basis: Claude Code 2.1.332 (published to npm 2026-11-24; `latest` and `next`, `stable` is 2.1.326),
the 2.1.331–2.1.332 changelog (read from the repository `CHANGELOG.md`), and the
`code.claude.com/docs` pages fetched 2026-11-29. The Claude Code binary was not run. Claims only
the changelog supports are labeled "changelog only".

- `references/hooks.md`: adds the `PreSkillShellCommand` hook event (v2.1.332; hooks docs): when it
  fires, matcher, handler types and failure handling, input fields, block-only decision control, and
  the auto-mode and settings-file caveats.
- `references/mcp.md`: adds skills from MCP servers (beta, v2.1.331; mcp and skills docs): naming,
  approvals, `Skill(mcp__<server>__*)` rules, organization controls, and unsupported setups. Adds the
  `disableDirectMcpSkills` setting to the MCP settings table.
- `references/settings-schema.md`: adds `disableDirectMcpSkills`. Changelog only: managed
  `extraKnownMarketplaces` entries will auto-update by default on or after 2026-11-30.
- `scripts/validate-settings.py`: recognizes the `PreSkillShellCommand` hook event (including `if`
  filters on it) and the managed-only `disableDirectMcpSkills` key.
- `references/permissions.md`: points the Skill rules at MCP skills. Changelog only: auto mode now
  starts by default for Sonnet 5 and 5.5 sessions on Bedrock Mantle, Agent Platform and Foundry
  (v2.1.332), and `/permissions` refuses rules that would be skipped at the next start (v2.1.332).
- Removes `subagentStatusLine`, which v2.1.323 removed (changelog; the docs no longer list it):
  dropped from the `settings-schema.md` display table, the `allowManagedHooksOnly` row and the
  `disableAllHooks` note in `hooks.md`; `validate-settings.py` now warns that it was removed.
- MCP skills version: the mcp and settings docs say v2.1.331+, the changelog lists the beta under
  2.1.332; recorded in `mcp.md`, not resolved.
- `skills/agent-creator-claudecode`: the sub-agents docs field table is unchanged, so the field list
  and validator are unchanged; verification banners and dates are refreshed.
- Not covered: the 2.1.331–2.1.332 changes to model aliases and defaults on cloud providers, Code
  Mode, mods, plugins, self-hosted runners, the gateway, VS Code and the terminal UI.

## 2026-11-22 — v2.8 (verified against Claude Code 2.1.330)

Basis: Claude Code 2.1.330 (published to npm 2026-11-20; `latest` and `next`, `stable` is 2.1.323),
the 2.1.326–2.1.330 changelog (read from the repository `CHANGELOG.md`), and the
`code.claude.com/docs` pages fetched 2026-11-22. The Claude Code binary was not run. Claims only
the changelog supports are labeled "changelog only".

- `references/hooks.md`: `onFailure` now applies to `mcp_tool` hooks from v2.1.328 (the docs say so;
  the skill had said they do not accept it). Changelog only: in Code Mode a `PreToolUse` hook that
  errors no longer refuses a script's tool call (v2.1.329); `prompt` hook `model` accepts aliases
  such as `haiku` (v2.1.330); `Stop` and `SubagentStop` list a Monitor's script as `monitor` in
  `background_tasks` (v2.1.329).
- `scripts/validate-settings.py`: no longer warns that `onFailure` is ignored on `mcp_tool` hooks.
- `references/permissions.md`: auto mode on Bedrock, Google Cloud's Agent Platform, Foundry and
  Claude apps gateway for Opus 4.6 and Sonnet 4.6 (v2.1.328; the permission-modes docs list the
  supported models).
- `references/mcp.md` (changelog only): a `deniedMcpServers` name entry hides only the named
  claude.ai connector, not others at its URL (v2.1.330).
- `skills/agent-creator-claudecode`: notes the v2.1.330 subagent model-fallback and skill `model`
  behavior (changelog only) and refreshes the verification banners.
- Not covered: the 2.1.326–2.1.330 changes to Code Mode, mods, plugins, self-hosted runners, the
  gateway and the terminal UI.

## 2026-11-15 — v2.7 (verified against Claude Code 2.1.325)

Basis: Claude Code 2.1.325 (published to npm 2026-11-13; `latest` and `next`, `stable` is 2.1.311),
the 2.1.320–2.1.325 changelog (read from the repository `CHANGELOG.md`, which has no 2.1.320 or
2.1.324 heading), and the `code.claude.com/docs` pages fetched 2026-11-15. The Claude Code binary
was not run. Claims only the changelog supports are labeled "changelog only".

- `references/settings-schema.md`: corrects the `sandbox.autoAllowBashIfSandboxed` default from
  `true` to `false` (settings-reference docs: the default was `true` before v2.1.324). Source
  conflict, recorded not resolved: the docs name v2.1.324 while the changelog has no 2.1.324 heading
  and lists the change under 2.1.325. Adds how to keep sandboxed commands unprompted. Changelog only:
  cloud sessions start despite `sandbox.failIfUnavailable`; an unrecognized `teammateMode` value is
  now reported as a skipped entry.
- `references/permissions.md`: `permissions.denyInsteadOfPrompting` is now documented (settings
  reference), so it loses its "changelog only" label and gains scope and behavior. Changelog only:
  Bash and file-tool permission-matching fixes (wrapper commands, attached wildcards, relative deny
  rules after `cd`, `cp`/`mv` into a directory), read-only git commands now asking in repositories
  that are not trusted, and scheduled tasks and `/loop` asking before running a skill with
  `allowed-tools` or hooks. `CLAUDE_CODE_AUTO_MODE_MODEL` is now in the permission-modes docs.
- `references/hooks.md` (changelog only): `agent_id` and `agent_type` on compaction hooks for
  subagents, `PreToolUse` `ask`/`defer` handling, the 16 MiB `mcp_tool` hook answer limit, and the
  `claude -p` hook heartbeat.
- `references/mcp.md` (changelog only): MCP task questions and the Esc "answer later" behavior.
- `skills/agent-creator-claudecode/references/frontmatter-reference.md` (changelog only): subagents
  with their own model and the `opusplan`/`haiku` model settings.
- Not covered: the 2.1.320–2.1.325 changes to Code Mode, mods, plugin `engines`, managed
  `extraKnownMarketplaces`, `pluginDigests` and gateway, cloud, Remote Control and VS Code surfaces,
  none of which `sources.json` covers; environment variables only the env-vars page documents.
- Evals: no new cases.

## 2026-11-08 — v2.6 (verified against Claude Code 2.1.319)

Basis: Claude Code 2.1.319 (published to npm 2026-11-06; `latest` and `next`, `stable` is 2.1.311),
the 2.1.317–2.1.319 changelog (read from the repository `CHANGELOG.md`), and the
`code.claude.com/docs` pages fetched 2026-11-08. The Claude Code binary was not run. Claims only
the changelog supports are labeled "changelog only".

- `references/permissions.md`: adds `permissions.denyInsteadOfPrompting` (changelog only, v2.1.319;
  absent from the settings reference and permissions docs). Documents auto mode behind an LLM
  gateway or with telemetry or feature flags off (changelog only, v2.1.319): calls the server-side
  check cannot review are asked about or denied, and `CLAUDE_CODE_AUTO_MODE_SERVER=0` (documented
  in the env-vars page) keeps the built-in classifier. Notes the fix for Bash `deny` and `ask`
  rules missing quoted-word commands, the explanation auto mode now gives when very large
  permission rules or `autoMode` settings make it refuse, and the `claude -p` exit 1 on such
  refusals (all changelog only, v2.1.319). Adds `denyInsteadOfPrompting` to the example block.
- `scripts/validate-settings.py` and `scripts/show-settings.py`: recognize
  `permissions.denyInsteadOfPrompting` (Boolean).
- `references/mcp.md`: adds MCP tasks and `CLAUDE_CODE_DISABLE_MCP_TASK_BACKGROUND` (MCP docs
  page; the docs page still requires feature-flag fetching, which the v2.1.319 changelog drops and
  replaces with `CLAUDE_CODE_DISABLE_MCP_TASKS=1`, recorded as changelog only), the stdio version-probe handling (v2.1.318) and the empty `AWS_BEARER_TOKEN_BEDROCK`
  handling (v2.1.317), both changelog only, and the v2.1.318 change that makes `deniedMcpServers`
  `serverUrl` entries also block Anthropic-provided servers and cloud connectors (changelog only).
- Checked and unchanged: `references/hooks.md` (no hook event or handler change in the window; the
  v2.1.317 `onFailure: "block"` option is for Agent SDK hook callbacks, not settings hooks) and
  `references/settings-schema.md`.
- Not covered: environment variables that only the env-vars page documents, for example
  `CLAUDE_CODE_DISABLE_FEATURE_FLAGS` (v2.1.319) and `CLAUDE_CODE_DISABLE_NESTED_SESSION_ID`
  (v2.1.317): that page is not in `sources.json`.
- Evals: no new cases.

## 2026-11-01 — v2.5 (verified against Claude Code 2.1.316)

Basis: Claude Code 2.1.316 (released 2026-10-31; npm `latest` and `next`, `stable` is 2.1.309),
the 2.1.303–2.1.316 changelog (read from the repository `CHANGELOG.md`; the GitHub releases API
was not reachable), and the `code.claude.com/docs` pages fetched 2026-11-01. The Claude Code
binary was not run. Claims only the changelog supports are labeled "changelog only".

- `references/mcp.md`: corrects tool search behind an `ANTHROPIC_BASE_URL` gateway. It is on by
  default from v2.1.304 (it was off unless `ENABLE_TOOL_SEARCH` was `true`, `auto` or `auto:N`),
  and from v2.1.305 a request rejected with a `400` or `422` of unknown cause is retried without
  it; the old text said Claude Code fell back to loading every tool upfront on a non-first-party
  host. Also documents that the `allowedMcpServers` allowlist checks a `managed-mcp.json` server
  only when it uses `${VAR}` expansion outside `env` (v2.1.305).
- `references/settings-schema.md`: adds `sandbox.allowNestedUserNamespaces` (v2.1.305; user or
  managed) and `sshHostCommands` (Desktop; the Edit tool accepts it from v2.1.307), both with
  the validator's key and scope tables. Changelog only: fast mode for Opus 4.8 is deprecated
  (v2.1.316), `DISABLE_COMPACT` in a settings file can only turn compaction off (v2.1.311), and
  an `autoMode.allow` list without `"$defaults"` keeps the built-in scheduled-task rule (v2.1.316).
- `references/permissions.md` and the scripts: adds `permissions.blockWritesOutsideWorkingDirectories`
  (changelog only, v2.1.314) to the reference, `validate-settings.py` and `show-settings.py`.
- `references/hooks.md`: adds the per-source skill hook limits (1,024 hooks, 16,384 matcher
  characters; v2.1.304, in the hooks docs). Changelog only: the `prompt`/`agent` hook cap is now
  24 per session plus 12 that waited past their timeout, with a sub-second `timeout` counting as 1
  second (v2.1.312), and `if` conditions such as `Monitor(tail *)` match Monitor commands like
  Bash (v2.1.314).
- Checked and unchanged: all 247 settings-reference index keys are now in the references and the
  validator (the two gaps, `sandbox.allowNestedUserNamespaces` and `sshHostCommands`, are added above).
- Not covered: environment variables that only the env-vars page documents
  (`CLAUDE_CODE_DISABLE_ULTRATHINK`, `CLAUDE_CODE_RETRY_WATCHDOG_USAGE_LIMIT_RECHECK_MS`,
  `CLAUDE_CODE_DISABLE_LOOPED_CROSS_CERT_DROP`, `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT`,
  `CLAUDE_CODE_MODEL_CATALOG`): that page is not in `sources.json`, so the claims stay
  unreferenced.
- Evals: no new cases.

## 2026-10-18 — v2.4 (verified against Claude Code 2.1.302)

Basis: Claude Code 2.1.302 (released 2026-10-16; npm `latest` and `next`, `stable` is
2.1.292), the 2.1.300–2.1.302 changelog, and the `code.claude.com/docs` pages fetched
2026-10-18. Claims only the changelog supports are labeled "changelog only" in the references.

- `references/permissions.md`: an MCP allow rule for a server whose name contains `__` or ends
  in `_` is now documented upstream, so it is no longer labeled changelog only (deny and ask
  rules still are); adds the auto mode classifier model (Sonnet 5 by default, with the fallbacks
  the permission-modes page lists); changelog only: `CLAUDE_CODE_AUTO_MODE_MODEL` (v2.1.302),
  server-side auto mode compacting a conversation too long for its safety check (v2.1.302), and
  `claude -p`/Agent SDK sessions now starting in `default` on third-party providers, with
  telemetry off, or on a fresh install (v2.1.302; the docs table still shows the earlier rule).
- `references/hooks.md`: the `prompt`/`agent` hook `model` default is now worded as the docs
  give it (the model used for background functionality). Changelog only: agent hooks honor
  `model` (v2.1.300), at most 12 prompt/agent hooks of one event run at once (v2.1.302),
  `updatedInput` from `PreToolUse`/`PermissionRequest` hooks is validated (v2.1.300), a
  `setMode` update in a `PermissionRequest` allow is ignored in Cowork cloud sessions
  (v2.1.300), and plugin `WorktreeCreate`/`WorktreeRemove` hooks run with `--worktree`
  (v2.1.300).
- `references/mcp.md`: adds the MCP docs page's rules for root-level `anyOf`/`oneOf`/`allOf`
  schemas, invalid input schemas, and tool names over 128 characters; changelog only: a tool
  whose schema the API still rejects is sent without parameters for the rest of the
  conversation (v2.1.300).
- `references/settings-schema.md`: `advisorModel` notes `CLAUDE_CODE_DISABLE_ADVISOR_TOOL` and
  that the changelog adds `/advisor` on Claude Platform on AWS (v2.1.300) where the settings
  reference still lists it as unavailable; `idleCompaction` notes the `/config` row (v2.1.302,
  changelog only).
- Checked and unchanged: all 245 rows of the settings reference index are in the references and
  the validator; every hook event in the hooks docs is covered; the Google Vertex AI page
  claims hold.
- Evals: new `mcp-server-name-with-double-underscore` eval; not yet run (the README results
  predate it).

## 2026-10-14 — v2.3 (verified against Claude Code 2.1.299)

Basis: Claude Code 2.1.299 (released 2026-10-14; npm `latest` and `next`, `stable` is
2.1.287), the 2.1.297–2.1.299 changelog (no 2.1.297 or 2.1.298 release exists on npm), and the
docs pages fetched with `scripts/update-references.py --all`.

- `references/settings-schema.md`: adds `idleCompaction` (v2.1.290+; the docs page documents
  it, the earlier references lacked it) with its conditions and the
  `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` threshold; adds a "Variables Claude Code ignores in
  `env`" section for project and local settings, which includes the new
  `CLAUDE_CODE_DISABLE_FILE_MENTIONS` (v2.1.299).
- `references/hooks.md`: `PreCompact`/`PostCompact` `auto` matcher also covers idle
  compaction; changelog-only v2.1.299 notes that Windows hooks with no `shell` fail closed
  when Git for Windows is missing, plan mode no longer runs a write a `PreToolUse` hook
  allowed, and `UserPromptSubmit` hooks run before a skill or custom command expands; a
  skill's own `UserPromptSubmit` frontmatter hook first runs on the following prompt.
- `references/permissions.md`: changelog-only note that an MCP allow rule `mcp__a` no longer
  reaches a server named `a__b` or `a_`, and that deny and ask rules now apply to servers
  whose normalized name contains `__`.
- `scripts/validate-settings.py`: `idleCompaction` is a known any-file key; warns on an `env`
  entry Claude Code drops: the always-ignored identity and `*_RM_*` variables in any file, and
  the project/local list in project and local settings (a value that turns telemetry off
  still applies, so it isn't flagged).
- Checked and unchanged: every row of the settings reference index other than
  `idleCompaction` is already in the references and validator.
- Evals: new `idle-compaction` eval; not yet run (the README results predate it).

## 2026-10-13 — v2.2 (verified against Claude Code 2.1.296)

Basis: Claude Code 2.1.296, still the npm `latest` and GitHub release; `stable` is 2.1.287.
No release has shipped since the v2.1 update, so this pass compared the live docs pages
and changelog against the references and validator and filled the gaps it found.

- `references/hooks.md`: adds the common hook input fields every event receives on stdin
  (`session_id`, `prompt_id`, `transcript_path`, `cwd`, `scratchpad_dir`, `permission_mode`,
  `effort`, `hook_event_name`, `agent_id`, `agent_type`) and `$CLAUDE_EFFORT`; the 8-continuation
  cap on `Stop`/`SubagentStop` hooks and `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`; the `SessionEnd`
  1.5 s budget, how a per-hook `timeout` raises it (up to 60 s), and
  `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`; `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` in the hook
  environment; and how `Notification` `permission_prompt` behaves under the Agent SDK
  `canUseTool` callback (`CLAUDE_CODE_DISABLE_PERMISSION_PROMPT_NOTIFY_HOOKS`).
- `references/settings-schema.md`: adds `worktree.location`, the Desktop SSH worktree folder
  (user scope only; ignored by `--worktree`, `EnterWorktree`, isolated subagents, and
  background sessions).
- `scripts/validate-settings.py`: validates `worktree.location` (absolute path or `~/`) and
  warns when it appears in project, local, or managed settings.
- Checked and unchanged: every settings key and scope label in the settings reference index,
  and all 33 hook events, match the references and validator.
- Evals: new eval for the stop-hook continuation cap; not yet run (the README results predate
  it).

## 2026-10-11 — v2.1 (verified against Claude Code 2.1.296)

Basis: Claude Code 2.1.296 (npm `latest`; `stable` is 2.1.287), docs pages fetched with
`scripts/update-references.py --all`, and the changelog for 2.1.282–2.1.296.

- `references/settings-schema.md`: adds `availableModelsMatch` and `deniedModels` (v2.1.283),
  `allowedProviders` (v2.1.285), `maxProseWidth` and `allowClaudeInChromeWithManagedMcp`
  (v2.1.282), `prependPlugins` / `appendPlugins`, `bashEditDiffEnabled`,
  `awaySummaryEnabled`, and the global-config keys `claudeInChromeDefaultEnabled`,
  `copyFullResponse`, `defaultToAgentsView`, `leftArrowOpensAgents`, and
  `prStatusFooterEnabled`. `forceLoginGatewayUrl` is now *User or managed*: v2.1.295 also
  reads it, and `forceLoginMethod: "gateway"`, from user settings on a machine with no managed
  settings.
- `references/hooks.md`: adds `onFailure: "block"` (v2.1.295) with the failures it covers and
  the events it doesn't, multi-line async JSON (v2.1.295), the full Elicitation
  accept/decline/cancel contract and the v2.1.284 `decision: "block"` fix, `CLAUDE_ENV_FILE`
  in PowerShell commands (v2.1.296), the v2.1.296 hook duration debug lines, and
  `updatedMCPToolOutput`.
- `references/permissions.md`: adds which permission mode a session starts in (`auto` for
  terminal and VS Code from v2.1.283; `-p`/SDK rules from v2.1.285) and the v2.1.292
  network-path read behavior.
- `references/mcp.md`: adds a tool loading, limits, and runtime section: `alwaysLoad: false`
  (v2.1.287), per-tool `anthropic/alwaysLoad`, `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH`,
  `/mcp reconnect all` (v2.1.284), `MCP_SDK_GENERATION`, and `MCP_PROTOCOL_NEGOTIATION`.
  Claims the docs pages don't yet carry (4,096-character default, 16,384-character search
  cut, 16 MiB WebSocket limit, `bareElicitationCapability`, reserved `widgets` name) are
  labeled as changelog-only.
- `scripts/validate-settings.py`: corrects `forceLoginGatewayUrl` scope (was managed-only);
  adds the new managed-only, user-or-managed, any-file, and global-config keys; validates
  hook `onFailure` (value, handler type, events where it has no effect), the
  `availableModelsMatch`, `allowedProviders`, and `maxProseWidth` values, and reports a
  wrong-typed value (a list or object where a string is expected) as an error instead of
  raising `TypeError`.
- `SKILL.md`: quick edits for the default mode and a fail-closed hook; the self-update
  procedure now records the Claude Code version checked.
- Evals: new eval for making a hook fail closed with `onFailure`; not yet run (the README
  results predate it).

## 2026-09-24 — v2.0 (upstream refresh)

- Sources: the full key reference moved upstream to `settings-reference.md`; it is now
  the primary source for `references/settings-schema.md`. `assets/sources.json` gains
  `additional_urls` (settings, managed settings, subagents, permission modes, skills,
  managed MCP).
- `references/settings-schema.md`: rewritten against all documented keys with per-key
  scope labels, a files-and-precedence section, and a deprecated/removed keys section.
  Adds `modelSettings`, `maxEffortLevel`, `promptCacheTtl`, `autoCompactWindow`,
  `enableWorkflows`, sandbox credential keys, and more. Corrects `effortLevel`,
  `ultracode`, and `voice.autoSubmit` behavior.
- `references/hooks.md`: adds `DirectoryAdded`, `PreModelSwitch`, `PostModelSwitch`,
  new matcher values, handler fields (`args`, `statusMessage`, `once`), and output
  fields; corrects `PermissionRequest` and `WorktreeRemove` blocking behavior.
- `references/permissions.md`: adds `Skill()` rules, tool-name globs, `manual` mode
  alias, and project/local restrictions on `auto` and `bypassPermissions`.
- `references/mcp.md`: local-scope servers live under `projects["<path>"].mcpServers`
  in `~/.claude.json`; adds `ws` transport, per-server `timeout`, `headersHelper`,
  `alwaysLoad`; marks SSE deprecated.
- Scripts: `validate-settings.py` checks keys by scope, all hook events and handler
  types, and deprecated keys; `show-settings.py` gains `--settings` and shows managed
  and local-scope MCP configuration.
- Evals: new eval for project-scope `bypassPermissions` being ignored.

## 2026-04-26 — v1.0 (initial release)

- `SKILL.md`: Full task-to-reference map covering all config areas; quick-edit snippets
  for common operations; helper scripts listed (`show-settings.py`, `validate-settings.py`).
- `references/settings-schema.md`: Complete `~/.claude/settings.json` schema covering
  Model & Performance, Auto Mode, UI & Display, Session & Behavior, Environment, Plugins,
  Subagents, Sandbox, and Misc/Enterprise sections. Documents `voice` object (replaces
  deprecated `voiceEnabled`), `effortLevel`, `alwaysThinkingEnabled`, `outputStyle`,
  `statusLine`, `teammateMode`, and all other current keys.
- `references/hooks.md`: Full hooks event table (23 events), matcher pattern rules,
  handler types (`command`, `http`), env vars available in hook context, and complete
  examples for PreToolUse/PostToolUse/Stop.
- `references/permissions.md`: `Bash()`, `Read()`, `Edit()`, `WebFetch()`, `mcp__*`,
  and `Agent()` rule syntax with glob semantics; all `defaultMode` values; common
  pattern library for dev workflows.
- `references/mcp.md`: MCP server config in `~/.claude/settings.json` mcpServers block;
  transport types; credential handling via `$VAR_NAME` env references.
