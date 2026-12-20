# settings.json Full Schema Reference

Schema URL: `https://json.schemastore.org/claude-code-settings.json`

Upstream: `https://code.claude.com/docs/en/settings-reference.md` (every key, with scope/type/default) and `https://code.claude.com/docs/en/settings.md` (files and precedence).

**Scope labels used below** (from the upstream "Scope" field): *Any file* = user, project, local, managed, `--settings`. *User or managed* = ignored in project/local settings (a repository can't set it for you). *Managed* = read only from managed sources. *Global config* = `~/.claude.json`, not `settings.json`.

## Table of Contents

- [Settings files and precedence](#settings-files-and-precedence)
- [Model & Performance](#model--performance)
- [Auto Mode](#auto-mode)
- [UI & Display](#ui--display)
- [Memory, Context & Session](#memory-context--session)
- [Environment & Integration](#environment--integration)
- [Plugins & Skills](#plugins--skills)
- [Subagents & Sessions](#subagents--sessions)
- [Sandbox](#sandbox)
- [Attribution & Git](#attribution--git)
- [Worktree settings](#worktree-settings)
- [Misc / Enterprise](#misc--enterprise)
- [Deprecated and removed keys](#deprecated-and-removed-keys)
- [Global config (~/.claude.json only)](#global-config-claudejson-only)

---

## Settings files and precedence

| Scope | File |
| --- | --- |
| User | `~/.claude/settings.json` (or `$CLAUDE_CONFIG_DIR/settings.json`) |
| Shared project | `.claude/settings.json` |
| Project local | `.claude/settings.local.json` (loaded from the git repo root; Claude Code adds it to global git excludes when it creates it) |
| Managed | `managed-settings.json` + optional `managed-settings.d/*.json` in the system dir, MDM (macOS `com.anthropic.claudecode` profile, Windows `HKLM\SOFTWARE\Policies\ClaudeCode`), or server-managed settings from the claude.ai console |

Managed system dirs: macOS `/Library/Application Support/ClaudeCode/`, Linux/WSL `/etc/claude-code/`, Windows `C:\Program Files\ClaudeCode\` (the legacy `C:\ProgramData\ClaudeCode\` path is not read).

**Precedence (highest first)**: managed → command-line args (incl. `--settings`) → local project → shared project → user. Environment variables are not a level; each env-var/key pair has its own rule (e.g. exported `ANTHROPIC_MODEL` beats `model` from any file).

**Lists merge** across files (e.g. `permissions.allow`), except: `fallbackModel` (highest file wins whole chain), `modelPicker` (whole value from highest of managed/`--settings`/user), managed `availableModels` (applied as-is), and `modelSettings` (resolved per model).

**Exceptions to managed precedence** (a stricter value from a lower scope wins): `disableClaudeAiConnectors: true`, `enableArtifact: false` / `disableArtifact: true`, `isolatePeerMachines: true`, project/local `remoteControlAtStartup: false`, a stricter project/local `crossSessionInbound`, `false` for `useAutoModeDuringPlan`/`syncClaudeAiSkills`/`syncClaudeAiPlugins` (not from `.claude/settings.json`), and the lowest `maxEffortLevel` from any scope.

**Within the managed tier** (default `managedSourcesBehavior: "first-wins"`): remote (server-managed / Claude apps gateway) → MDM (plist/HKLM) → managed files (`managed-settings.d/*.json` merged with `managed-settings.json`) → HKCU (Windows, only if nothing above delivers a policy key).

---

## Model & Performance

| Key | Description | Example |
| --- | --- | --- |
| `model` | Model every new session starts with (`--model` and `ANTHROPIC_MODEL` override it) | `"claude-sonnet-5"` |
| `effortLevel` | Default effort for models with no saved level: `"low"` \| `"medium"` \| `"high"` \| `"xhigh"`. Since v2.1.251 `/effort` saves per-model levels under `modelSettings` instead of writing this key; in user settings Opus 5.5 and later models ignore it | `"high"` |
| `modelSettings` | Per-model `effortLevel`, `maxEffortLevel` (v2.1.251+) and `autoCompactWindow` (v2.1.288+: `100000` or more, or `"auto"`; `/autocompact` saves here and, from v2.1.334, so does the `/config` Auto-compact window row; it outranks a top-level `autoCompactWindow` in the same file for that model) | `{"claude-sonnet-4-6": {"effortLevel": "high"}}` |
| `maxEffortLevel` | Cap effort: `"low"`\|`"medium"`\|`"high"`\|`"xhigh"`\|`"max"` (`"max"` = no cap). Lowest cap across scopes wins. A cap below `xhigh` disables ultracode (v2.1.267+) | `"medium"` |
| `ultracode` | Start sessions with ultracode on (runs at `xhigh`). Read from settings but never written by Claude Code; `/effort ultracode` is per-session | `true` |
| `alwaysThinkingEnabled` | Extended thinking by default (unset = on for supporting models) | `true` |
| `showThinkingSummaries` | Show thinking block summaries (default `false`) | `true` |
| `availableModels` | Restrict model picker options; managed list is applied as-is | `["sonnet", "haiku"]` |
| `enforceAvailableModels` | Extend `availableModels` to the Default option when the default isn't allowlisted (default `false`) | `true` |
| `availableModelsMatch` | *(Managed only)* `"prefix"` (default) or `"exact"`. With `"exact"`, a model-ID entry in `availableModels` permits only the version it names, so a newer release stays blocked until listed (v2.1.283+) | `"exact"` |
| `deniedModels` | *(Managed only)* Block models or aliases even when `availableModels` permits them; a family alias (`"opus"`) blocks the family, an ID without a minor version also blocks later minors (v2.1.283+) | `["claude-opus-5-5"]` |
| `modelOverrides` | Map Anthropic model IDs to provider IDs (Bedrock ARNs etc.) | `{"claude-opus-4-6": "arn:aws:bedrock:..."}` |
| `modelPicker` | *(User or managed)* Custom `/model` picker rows: `{options: [{model, label?, description?}], replaceBuiltInOptions?}` (v2.1.242+) | see upstream |
| `modelPricing` | *(Managed only)* Contracted rates for cost display: `{multiplier?, overrides?}` (v2.1.242+). Each `overrides` row takes `input`, `output`, `cacheRead`, `cacheWrite5m` and `cacheWrite1h`, 0 to 10000 USD per million tokens (the legacy `cacheWrite` fills whichever cache write rate isn't set; before v2.1.334 `cacheWrite` is required); Haiku 5.5 rows accept a `longPrompt` object (`abovePromptTokens: 100000` plus the five rates, v2.1.334+) | see upstream |
| `outputStyle` | Built-in or custom output style name | `"Explanatory"` |
| `agent` | Run main thread as named subagent | `"code-reviewer"` |
| `advisorModel` | Model for the advisor tool: `"fable"`\|`"opus"`\|`"sonnet"` or a full ID (unset = advisor off). The advisor is deprecated and turns off starting in January 2027; `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR=1` (shell, user or managed settings; ignored in project and local) keeps it after that. `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` turns the advisor off and this key can't turn it back on. The settings reference lists Amazon Bedrock and Claude Platform on AWS as providers where the advisor is unavailable; the v2.1.300 changelog adds `/advisor` on Claude Platform on AWS (changelog only; the docs page has not caught up) | `"opus"` |
| `fallbackModel` | Ordered fallback chain when primary is overloaded/unavailable; `"default"` expands to the default model. At most 3 distinct models kept; doesn't merge across files | `["claude-sonnet-5", "claude-haiku-4-5"]` |
| `switchModelsOnFlag` | Default `true`. Auto-switch to fallback when a safety classifier flags a request | `false` |
| `fastMode` | Turn on fast mode where available; `/fast` writes this. Changelog only (v2.1.316): fast mode for Opus 4.8 is deprecated as of 2026-10-30 and removed 2026-11-30; afterwards fast-mode requests on Opus 4.8 return an error and do not fall back to standard Opus 4.8 (migrate to Opus 5.5) | `true` |
| `fastModePerSessionOptIn` | Fast mode resets each session (default `false`) | `true` |
| `promptCacheTtl` | Prompt-cache lifetime for the main conversation: `"5m"` \| `"1h"` (v2.1.242+) | `"1h"` |
| `subagentPromptCacheTtl` | Same, for subagents, workflows, and background helpers (v2.1.242+) | `"5m"` |

---

## Auto Mode

```json
{
  "autoMode": {
    "environment": [
      "Organization: Acme Corp. Primary use: software development",
      "Source control: github.com/acme-corp",
      "Trusted internal domains: *.internal.acme.com"
    ],
    "allow": ["$defaults", "Deploying to staging is allowed: isolated from prod"],
    "soft_deny": ["$defaults", "Never run DB migrations outside migrations CLI"],
    "hard_deny": ["$defaults"],
    "classifyAllShell": false
  },
  "disableAutoMode": "disable",
  "useAutoModeDuringPlan": false
}
```

**Important**: `autoMode` holds `environment`, `allow`, `soft_deny`, and `hard_deny` arrays of prose rules. Leaving `"$defaults"` out of an array **replaces** the built-in rules for that array; including it keeps them at that position. When several readable files set the same array, entries are concatenated. Changelog only (v2.1.316): an `autoMode.allow` list without `"$defaults"` no longer removes the built-in rule on scheduled-task prompts. `autoMode` is *User or managed* (also `--settings`) — ignored in project/local settings.

- `autoMode.classifyAllShell` (default `false`): send every Bash/PowerShell command through the classifier; by default only allow rules that could run arbitrary code (`Bash(*)`, `Bash(python *)` etc.) are suspended in auto mode.
- `disableAutoMode: "disable"` — remove auto mode from the `Shift+Tab` cycle; also accepted as `permissions.disableAutoMode`.
- `useAutoModeDuringPlan` (default `true`, *User, local, or managed*): classifier reviews shell commands in plan mode.
- `skipAutoPermissionPrompt` (*User or managed*): does nothing in v2.1.353 and later (Claude Code still accepts the key). On v2.1.352 or earlier it skipped the one-time terminal notice shown after you or your organization turn on auto mode; the notice itself was removed (changelog, v2.1.353).

Inspect your config:

```bash
claude auto-mode defaults   # built-in rules
claude auto-mode config     # effective config (yours + defaults)
claude auto-mode critique   # AI review of your custom rules
```

---

## UI & Display

| Key | Description | Example |
| --- | --- | --- |
| `language` | Response language (not validated) | `"japanese"` |
| `theme` | `"auto"`\|`"dark"` (default)\|`"light"`\|`"dark-daltonized"`\|`"light-daltonized"`\|`"dark-ansi"`\|`"light-ansi"`\|`"custom:<slug>"`\|`"custom:<plugin-name>:<slug>"` | `"dark"` |
| `viewMode` | Starting transcript view: `"default"`\|`"verbose"`\|`"focus"` (focus needs fullscreen renderer) | `"focus"` |
| `tui` | Renderer: `"fullscreen"`\|`"default"` (unset = Claude Code picks) | `"fullscreen"` |
| `verbose` | Full tool output (default `false`) | `true` |
| `axScreenReader` | Screen-reader friendly flat output; forces classic renderer | `true` |
| `editorMode` | `"normal"` (default) \| `"vim"` | `"vim"` |
| `maxProseWidth` | Wrap response prose at this many columns (whole number, minimum `40`; tables and code blocks keep the full width) (v2.1.282+) | `80` |
| `awaySummaryEnabled` | One-line session recap when you return after a few minutes away (unset = on); `CLAUDE_CODE_ENABLE_AWAY_SUMMARY` overrides it per session | `false` |
| `vimInsertModeRemaps` | *(User or managed)* Two-key INSERT sequences → `"<Esc>"` | `{"jj": "<Esc>"}` |
| `prefersReducedMotion` | Reduce UI animations (default `false`) | `true` |
| `spinnerTipsEnabled` | Show tips in spinner (default `true`) | `false` |
| `spinnerTipsOverride` | `{tips, tipsFile, label, excludeDefault}`; objects/`tipsFile`/`label`/`excludeDefault` only honored from user/`--settings`/managed | `{"excludeDefault": true, "tips": ["Use tool X"]}` |
| `spinnerVerbs` | `{mode: "append"\|"replace", verbs: [...]}` | `{"mode": "append", "verbs": ["Pondering"]}` |
| `statusLine` | `{type: "command", command, padding?, refreshInterval? (seconds, min 1), hideVimModeIndicator?}` | `{"type": "command", "command": "~/.claude/statusline.sh"}` |
| `showClearContextOnPlanAccept` | Show clear-context option on plan accept (default `false`) | `true` |
| `showTurnDuration` | Turn duration after responses (default `true`) | `false` |
| `timeFormat` | `"auto"` (default)\|`"12-hour"`\|`"24-hour"`\|`"24-hour-utc"` or a strftime pattern (v2.1.257+) | `"24-hour"` |
| `timeZone` | IANA zone for displayed times; ignored with `"24-hour-utc"` (v2.1.257+) | `"Europe/Dublin"` |
| `terminalProgressBarEnabled` | Terminal progress bar (default `true`) | `false` |
| `terminalTitleFromRename` | Use `/rename` name as tab title (default `true`) | `false` |
| `autoScrollEnabled` | Follow new output in fullscreen (default `true`) | `false` |
| `wheelScrollAccelerationEnabled` | Accelerate mouse-wheel scroll in fullscreen (default `true`) | `false` |
| `syntaxHighlightingDisabled` | Disable syntax highlighting (default `false`) | `true` |
| `emojiCompletionEnabled` | `:shortcode:` emoji autocomplete (default `true`) | `false` |
| `promptSuggestionEnabled` | Grayed-out prompt suggestions (default `true`) | `false` |
| `spellcheck` | *(User or managed)* `{enabled, checker: "aspell"\|"hunspell"\|"ispell"\|"auto", language, color}` (v2.1.235+) | `{"enabled": true}` |
| `teammateMode` | Agent-team display: `"in-process"` (default)\|`"auto"`\|`"tmux"`\|`"iterm2"`. Changelog only (v2.1.325): an unrecognized value is now listed as a skipped entry by `claude -p`, the startup warning and `claude doctor`, and still not applied | `"auto"` |
| `respondToBashCommands` | Claude responds after an input-box `!` command (default `true`) | `false` |
| `askUserQuestionTimeout` | *(User or managed)* `"60s"`\|`"5m"`\|`"10m"`\|`"never"` (default) | `"5m"` |
| `dialogExpiry` | *(User or managed)* Deadline for dialogs forwarded to remote clients: `"60s"`\|`"5m"` (default)\|`"10m"`\|`"never"` | `"10m"` |
| `autoContinueAtUsageLimit` | *(User or managed)* Continue automatically after a claude.ai usage-limit reset (default `true`, v2.1.234+) | `false` |
| `footerLinksRegexes` | *(User or managed)* Footer badges: `[{type: "regex", pattern, url, label?}]` with `{name}` named-capture substitution | `[{"type": "regex", "pattern": "\\b(?<key>PROJ-\\d+)\\b", "url": "https://issues.example.com/browse/{key}", "label": "{key}"}]` |
| `companyAnnouncements` | Startup messages (cycled randomly) | `["Welcome! See docs.acme.com"]` |

---

## Memory, Context & Session

| Key | Description | Example |
| --- | --- | --- |
| `autoMemoryEnabled` | Auto memory read/write (default `true`) | `false` |
| `autoMemoryDirectory` | Absolute or `~/` path (default `~/.claude/projects/<project>/memory/`) | `"~/my-memory-dir"` |
| `autoCompactEnabled` | Auto-compact near context limit (default `true`) | `false` |
| `autoCompactWindow` | Tokens before auto-compact, `100000`–`1000000`, capped at model window | `400000` |
| `idleCompaction` | Compact a long conversation that sat idle, shortly before its prompt cache expires (default `true`; v2.1.290+). Applies only to interactive terminal sessions on the one-hour cache TTL with feature flags fetched, once the context reaches 200,000 tokens (`CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` raises or lowers it; values below `100000` are raised to `100000`) and about 54 minutes have passed since the last request. `autoCompactEnabled: false` and `DISABLE_AUTO_COMPACT` also turn it off. `false` also stops the automatic summary on resume (the `Resumed from a summary to save usage` notice; docs, 2026-12-20). `/config` has an "Idle compaction" row for the same toggle, and the notice shown after an idle compaction says how to turn it off (v2.1.302, changelog only) | `false` |
| `precomputeCompactionEnabled` | Summarize the conversation in the background before the context fills, so automatic compaction waits less. Unset = on for Pro, Max, Ultra and Team plans in interactive terminal, background and desktop local/SSH/WSL sessions where it is available (needs feature-flag fetching); each background summary counts toward usage. `false` writes the summary at compaction time (and, in the VS Code chat panel and desktop app, turns idle compaction off too). From v2.1.219 until v2.1.283 the default was `false` | `false` |
| `bashOutputMaxChars` | Inline Bash/PowerShell output limit, clamped `4000`–`128000` (default 30,000; v2.1.261+) | `60000` |
| `claudeMdExcludes` | Globs/absolute paths of CLAUDE.md files to skip (not managed memory) | `["**/vendor/**/CLAUDE.md"]` |
| `fileCheckpointingEnabled` | Snapshot files so `/rewind` can restore them (default `true`) | `false` |
| `plansDirectory` | Plan file dir, relative to project root (default `~/.claude/plans`) | `"./plans"` |
| `cleanupPeriodDays` | Delete session transcripts/app data older than N days (default `30`, min `1`) | `20` |
| `desktopSessionCleanupPeriodDays` | *(User or managed)* Age limit for Desktop/Cowork transcripts (default `0` = none; v2.1.248+) | `60` |
| `respectGitignore` | `@` file picker respects .gitignore (default `true`) | `false` |
| `includeGitInstructions` | Built-in git workflow in system prompt (default `true`) | `false` |
| `skillListingBudgetFraction` | Fraction of context for skill listing, `>0`–`1` (default `0.01`) | `0.02` |
| `skillListingMaxDescChars` | Per-skill description cap in listing (default `1536`) | `2048` |
| `skillOverrides` | Per-skill visibility `"on"`\|`"name-only"`\|`"user-invocable-only"`\|`"off"`; `/skills` writes it to `.claude/settings.local.json` | `{"deploy": "off"}` |
| `disableWorkflows` | Disable dynamic workflows (default `false`) | `true` |
| `enableWorkflows` | Personal on/off for dynamic workflows (unset = on, except Pro plan) | `true` |
| `workflowKeywordTriggerEnabled` | Typing `ultracode` triggers a workflow (default `true`) | `false` |
| `workflowSizeGuideline` | `"unrestricted"`\|`"small"`\|`"medium"`\|`"large"` (default `"medium"`, or `"small"` on Pro with v2.1.271+) | `"small"` |
| `autoUpdatesChannel` | `"latest"` (default) \| `"stable"` (~1 week old, skips major regressions) | `"stable"` |
| `minimumVersion` | Floor for auto-updates | `"2.1.100"` |
| `feedbackSurveyRate` | Survey probability `0`–`1` | `0` |
| `feedbackDrafts` | *(User or managed)* Removed on December 7, 2026 together with Claude-drafted feedback (the settings reference now says only that); before that `"notify"` (default)\|`"quiet"`\|`"off"` | — |

---

## Environment & Integration

```json
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "NODE_ENV": "development"
  }
}
```

| Key | Description | Example |
| --- | --- | --- |
| `env` | Env vars applied every session (string values). Changelog only (v2.1.311): `DISABLE_COMPACT` set in a settings file can only turn compaction off, not back on | `{"FOO": "bar"}` |
| `apiKeyHelper` | Shell command that outputs the auth value | `"/bin/gen_key.sh"` |
| `customHeadersHelper` | *(User or managed; v2.1.341+)* Command (absolute path or shell command line) that prints a JSON object of string headers, for a gateway needing a short-lived token in an extra header. Added to model requests (also ones not sent to your gateway) and, from managed settings or MDM, to Claude apps gateway requests such as sign-in; MCP, WebFetch, marketplace and telemetry requests don't carry them, and requests carrying them don't follow redirects. Reruns when the headers are older than 5 minutes (`CLAUDE_CODE_CUSTOM_HEADERS_HELPER_TTL_MS` changes it), when a JWT in them expires within 30 s, or on `401`/`403` (one resend if the headers changed). It fails on a nonzero exit, after 30 s, or if it sets `Authorization`, `Host`, `x-api-key`, `If-*` or `anthropic-*`: a stale rerun keeps the previous headers, a first run or JWT/401/403 rerun sends none and `/status` shows the error. Ignored in sessions whose provider comes from Claude Desktop configuration or the Enterprise Admin Console, and outside managed settings when managed settings set `ANTHROPIC_CUSTOM_HEADERS` | `"/usr/local/bin/gateway-headers.sh"` |
| `awsAuthRefresh` | Command that refreshes AWS credentials | `"aws sso login --profile myprofile"` |
| `awsCredentialExport` | Command that outputs AWS credentials JSON | `"/bin/gen_aws.sh"` |
| `gcpAuthRefresh` | Command that refreshes GCP ADC | `"gcloud auth application-default login"` |
| `otelHeadersHelper` | Script for dynamic OpenTelemetry headers | `"/bin/gen_otel.sh"` |
| `forceLoginMethod` | `"claudeai"` \| `"console"` \| `"gateway"`. `"gateway"` is honored only from the sources `forceLoginGatewayUrl` is read from and is treated as unset elsewhere (user settings count from v2.1.295 on a machine with no managed settings) | `"claudeai"` |
| `forceLoginOrgUUID` | UUID string or array; only managed sources enforce it | `"uuid-here"` |
| `allowedAdminConsoleOrgUUIDs` | *(Managed only; v2.1.336+)* UUID string or array of Enterprise Admin Console organizations whose settings a managed machine accepts at sign-in; sign-in to any other Admin Console organization is refused. Unlike `forceLoginOrgUUID`/`forceLoginMethod`, which block `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` and `apiKeyHelper`, it still allows them, so use it (and drop those two) when developers use such credentials; it doesn't limit claude.ai or Console logins (from v2.1.337 also list each claude.ai or Console organization whose server-managed settings should apply in full). Set it in the MDM policy if there is one, otherwise a managed settings file; ignored in HKCU, server-managed settings, `policyHelper` output, and a source that also sets `forceLoginOrgUUID`. `/status` shows `Partly applied sources` when a managed source's settings apply alongside the organization's (v2.1.336+). Changelog only (v2.1.333–v2.1.337): the organization's hooks and status line apply too, and sign-in keeps the machine's managed allow rules and default mode | `["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"]` |
| `forceLoginGatewayUrl` | *(User or managed)* Pre-fill the `/login` Cloud gateway URL. Read from an on-machine managed source (`managed-settings.json`, plist, HKLM, policy helper); v2.1.295+ also reads it from user settings on a machine with none. Ignored in HKCU and server-managed settings | `"https://claude-gateway.example.com"` |
| `desktopMcpServersListScope` | *(Managed only; Claude Desktop v6.28899.2+)* Where the desktop app checks MCP servers people add to it against managed `allowedMcpServers`/`deniedMcpServers`: `"code"` (both lists, local Code tab; the default when unset), `"all"` (also Chat and Cowork for `claude_desktop_config.json` servers, not desktop extensions; SSH sessions too from Desktop v7.37095.0), `"off"` (denylist only, local Code tab). Set it with the same value in each source that holds your lists, not in a Claude apps gateway policy; set `"off"` in server-managed settings or an MDM/OS-level policy, or in a standalone managed settings file only on a device with no MDM/OS policy and no Claude Code value in the HKCU registry; elsewhere, or with `managedSourcesBehavior: "merge"` in any managed source, Desktop can read it as `"all"` | `"all"` |
| `inferenceIdpOidc` | *(Managed only; v2.1.347+)* Company sign-in to your LLM gateway through your identity provider, with `ANTHROPIC_BASE_URL` (https) in managed `env`: `{clientId (required), issuer (required unless both authorizationUrl and tokenUrl are set), authorizationUrl?, tokenUrl?, bearerTokenType?: "id_token" (default) \| "access_token", scopes? (required for access_token; default openid profile email offline_access), appendOfflineAccess?, resource?, redirectHost?: "127.0.0.1" (default) \| "localhost", redirectPort?}`. Read only from `managed-settings.json`, the macOS plist or HKLM, not HKCU, server-managed settings or policy-helper output. The gateway receives only that sign-in's token, never the developer's own API key, auth token, `apiKeyHelper` output or claude.ai login | `{"clientId": "…", "issuer": "https://login.microsoftonline.com/<tenant>/v2.0"}` |
| `allowNestedModelAccessUnderForceLogin` | *(Managed only)* On a self-hosted runner host whose managed settings set `forceLoginOrgUUID` or `forceLoginMethod`, let `claude -p` in runner sessions use `--nested-model-access`. Set it on runner hosts only: any program on the machine can pose as the runner, so `forceLoginOrgUUID`/`forceLoginMethod` are then no security boundary. Ignored in server-managed settings and HKCU | `true` |
| `allowMobileSimulatorToolsOutsideSandbox` | *(Managed only)* With managed `sandbox.enabled: true` the Claude Desktop (v5.1231.0+) iOS Simulator tools are off; only the Boolean `true` turns them back on (the string `"true"` is ignored) | `true` |
| `gatewayInternalNetworks` | *(Managed only, on-machine)* Up to four public IPv4 CIDRs where `/login` accepts a gateway (v2.1.268+) | `["203.0.113.0/24"]` |
| `allowedProviders` | *(Managed only)* Providers a machine may reach Claude through, from `"anthropic"`, `"bedrock"`, `"vertex"`, `"foundry"`, `"anthropicAws"`, `"mantle"`, `"customEndpoint"`, `"gateway"`. Unlisted providers are refused; an empty list refuses all (v2.1.285+) | `["anthropic", "bedrock"]` |
| `fileSuggestion` | Custom `@` autocomplete: `{type: "command", command}` | `{"type": "command", "command": "~/.claude/suggest.sh"}` |
| `defaultShell` | `"bash"` (default) \| `"powershell"` | `"powershell"` |
| `voice` | `{enabled, mode: "hold"\|"tap", autoSubmit}`; `mode` defaults to `"hold"`; `autoSubmit` applies in hold mode only. `/voice` writes it | `{"enabled": true, "mode": "tap"}` |
| `skipWebFetchPreflight` | Skip the WebFetch domain safety check | `true` |
| `bashEditDiffEnabled` | *(User or managed)* `true` records which files a Bash command changed in every permission mode; a `true` in project/local settings doesn't count. Unset = recorded only in auto and `bypassPermissions` modes. `CLAUDE_CODE_BASH_EDIT_DIFF` overrides per session (v2.1.269+) | `true` |
| `sshConfigs` | *(User or managed)* Desktop SSH connections `{id, name, sshHost, sshPort?, sshIdentityFile?}` | `[{"id": "dev-vm", "name": "Dev VM", "sshHost": "user@dev.example.com"}]` |
| `sshHostCommands` | *(User or managed; Desktop only, v2.1.307+ for the Edit tool)* SSH connections whose host a command prints: `[{id, name, command, sshIdentityFile?, startDirectory?}]`; Desktop runs `command` without a shell on your computer when you create a connection or replace its host. Ignored in server-managed settings. Before v2.1.307 the Edit tool refused to add it (`Unrecognized field`); use a text editor there | `[{"id": "devbox", "name": "Dev box", "command": "acme-dev create"}]` |
| `prUrlTemplate` | PR badge URL with `{host}`, `{owner}`, `{repo}`, `{number}`, `{url}` | `"https://reviews.example.com/{owner}/{repo}/pull/{number}"` |
| `processWrapper` | *(User or managed)* Launcher prefix for background processes | `"/opt/corp/launcher --profile claude"` |
| `disableClaudeAiConnectors` | Disable claude.ai MCP connectors (see `references/mcp.md`) | `true` |
| `disableDirectMcpSkills` | *(Managed only)* Turn skills from non-connector MCP servers off (`true`) or on for Team/Enterprise (`false`); v2.1.331+. `false` also allows them on a cloud provider (Bedrock, Claude Platform on AWS, Agent Platform, Claude Models on Google Cloud, Foundry) from v2.1.347, not in `claude -p`; unset they are off there. On January 21, 2027 they turn on by default for Team and Enterprise `/login` sign-ins (not with HIPAA, zero data retention or customer-managed keys); set `true` before then to keep them off. See `references/mcp.md` | `false` |
| `remote.defaultEnvironmentId` | Default cloud environment (`env_...` or `ccpool_...`) | `"env_0123abcd"` |
| `remoteControlAtStartup` | Auto-connect Remote Control at session start | `false` |
| `disableRemoteControl` | Disable Remote Control entirely (default `false`) | `true` |
| `agentPushNotifEnabled` | Proactive push notifications via Remote Control (default `false`) | `true` |
| `inputNeededNotifEnabled` | Push when a prompt/question needs input (default `false`) | `true` |
| `preferredNotifChannel` | `"auto"` (default)\|`"terminal_bell"`\|`"iterm2"`\|`"iterm2_with_bell"`\|`"kitty"`\|`"ghostty"`\|`"notifications_disabled"` | `"terminal_bell"` |

### Variables Claude Code ignores in `env`

Project and local settings can't set variables a checked-out repository shouldn't control. Claude Code drops each one (a value that turns telemetry off, such as `none` for an exporter selector or `0` for `OTEL_LOG_USER_PROMPTS`, still applies) and logs a warning visible with `claude --debug`; `/status` and `claude doctor` list the names it ignored. Set these in your shell, user settings, or managed settings instead:

- Where Claude Code writes its files: `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_TMPDIR`, and OS directory variables (`HOME`, `TMPDIR`, `TMP`, `TEMP`, the `XDG_*` family).
- Windows variables that pick programs or machine-wide configuration (`SystemRoot`, `ComSpec`, `ProgramData`, `LOCALAPPDATA`, `PATHEXT`, `PSModulePath`, the `ProgramFiles` family).
- Session-content export: `OTEL_LOG_RAW_API_BODIES`, `OTEL_LOG_MANAGED_SETTINGS`, `ENABLE_BETA_TRACING_DETAILED`, `BETA_TRACING_ENDPOINT`.
- OpenTelemetry exporter variables that turn telemetry on, choose where it goes, or choose what it captures (`CLAUDE_CODE_ENABLE_TELEMETRY`, the `OTEL_*_EXPORTER` selectors, `OTEL_LOG_USER_PROMPTS` and the other content variables, `OTEL_EXPORTER_OTLP_*` endpoint/header/protocol/certificate variables, `OTEL_EXPORTER_PROMETHEUS_HOST`/`_PORT`). Needs v2.1.282+.
- Startup and sync: `CLAUDE_CODE_PROCESS_WRAPPER`, `CLAUDE_CODE_SYNC_SKILLS`, `CLAUDE_CODE_SYNC_PLUGINS`, `CLAUDE_CODE_PLUGIN_CACHE_DIR`, `CLAUDE_CODE_PLUGIN_SEED_DIR`.
- Unanswered-dialog timers (`CLAUDE_CODE_USER_DIALOG_TIMEOUT_MS`, `CLAUDE_AFK_TIMEOUT_MS`, `CLAUDE_AFK_COUNTDOWN_MS`), `CLAUDE_CODE_DISABLE_ATTACHMENTS`, and `CLAUDE_CODE_DISABLE_FILE_MENTIONS` (stops `@` mention expansion; the variable is new in v2.1.299). The timers and `CLAUDE_CODE_DISABLE_ATTACHMENTS` became ignored in project and local settings in v2.1.290.
- Sign-in: `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_OAUTH_REFRESH_TOKEN`, `CLAUDE_CODE_OAUTH_SCOPES`.
- Screen reader mode: `CLAUDE_AX_SCREEN_READER` and every other `CLAUDE_AX_*` variable.
- `OTEL_RESOURCE_INCLUDE_HOST` (adds the machine's name and ID to telemetry).
- Per the env-vars page: `CLAUDE_CODE_ENABLE_DEPRECATED_ADVISOR`, `CLAUDE_CODE_EXPERIMENTAL_MCP_EVENTS`, `CLAUDE_CODE_DISABLE_EARLY_KEY_GUARD`, `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION`, `CLAUDE_CODE_MCP_TOOL_DISCOVERY`.
- `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE` is read from the shell, user settings, or a `--settings` file only. A `0` in managed settings keeps Code Mode off; a managed `1` does not turn it on.

Variables ignored from every settings file (launch environment only): identity variables such as `CLAUDE_CODE_REMOTE` and `CLAUDE_CODE_ACCOUNT_UUID`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_CODE_PROJECT_DIR_NAME`, `CLAUDE_CODE_RESTRICTED`, `CLAUDE_CODE_DISABLE_POWERSHELL_CMD_RM_DENY`, `CLAUDE_CODE_DISABLE_DANGEROUS_RM_TIMEOUT`, `CLAUDE_CODE_DISABLE_SUBSTITUTION_RM_PROMPT`, and `CLAUDE_CODE_DISABLE_INLINE_SHELL_RM_PROMPT`, `CLAUDE_CODE_STRICT_INLINE_SHELL_RM_PROMPT`, `CLAUDE_CODE_DISABLE_MOUNTED_DRIVE_RM_PROMPT`, `CLAUDE_CODE_DISABLE_ULTRAREVIEW_TRUST_CHECK`, `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR`, `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS`, `CLAUDE_CODE_ATTRIBUTION_PROJECT` (use the `attributionProject` key instead), `CLAUDE_CODE_WARN_DISK_FREE_GIB`, `CLAUDE_CODE_WARN_MEMORY_FREE_GIB`, and `CLAUDE_CODE_DISABLE_ADMIN_ENV_UNION` (no longer named on the 2026-12-20 docs pages; kept from an earlier refresh, not re-verified).

Source: the `env` section of the settings reference.

---

## Plugins & Skills

Plugins extend Claude Code with skills, agents, hooks, and MCP servers. Manage via `/plugin`.

```json
{
  "enabledPlugins": {
    "formatter@acme-tools": true,
    "experimental@personal": false
  },
  "extraKnownMarketplaces": {
    "acme-tools": {
      "source": { "source": "github", "repo": "acme-corp/claude-plugins" },
      "autoUpdate": true
    }
  }
}
```

| Key | Description | Example |
| --- | --- | --- |
| `enabledPlugins` | `"plugin@marketplace": bool` (unset = plugin's `defaultEnabled`) | `{"formatter@acme-tools": true}` |
| `extraKnownMarketplaces` | Marketplace name → `{source, autoUpdate?}` (changelog only, v2.1.331: on or after 2026-11-30, marketplaces in managed `extraKnownMarketplaces` will auto-update by default; set `"autoUpdate": false` on an entry to opt out); repo entries honored only after workspace trust | see above |
| `pluginConfigs` | *(User or managed)* Non-sensitive `userConfig` answers, keyed by plugin ID; Claude Code writes it | — |
| `prependPlugins` | *(User or managed)* Managed plugins whose mods run before every user-installed mod, in listed order. Read from managed settings, or from user settings only on a machine with no managed settings for a user not on Team/Enterprise; ignored in project, local, and `--settings` | `["sec-default@builtin"]` |
| `appendPlugins` | *(User or managed)* Same scoping as `prependPlugins`; the listed plugins' mods run after every user-installed mod. An id in both lists is prepended | `["audit-mods@acme-tools"]` |
| `syncClaudeAiSkills` | *(User, local, managed)* `false` stops syncing claude.ai skills to `~/.claude/skills/synced/` (`true` = unset). From v2.1.341, setting only `DISABLE_TELEMETRY` or `DO_NOT_TRACK` (which turn feature-flag fetching off) still allows syncing. Outside a plugin, a skill or command named `anthropic-skills` or starting `anthropic-skills:` doesn't load: the name is reserved for synced skills | `false` |
| `syncClaudeAiPlugins` | *(User, local, managed)* `false` stops syncing claude.ai plugins to `~/.claude/plugins/synced/` (v2.1.273+) | `false` |
| `disableBundledSkills` | Hide bundled skills/workflows from the model | `true` |
| `disableSkillShellExecution` | Disable inline `!` shell in skills | `true` |
| `pluginTrustMessage` | *(Managed only)* Extra text on plugin trust dialog | `"Vetted by IT"` |
| `allowedChannelPlugins` | *(Managed only)* Channel plugin allowlist: `{marketplace, plugin}` or `"plugin@marketplace"` | `["telegram@claude-plugins-official"]` |
| `channelsEnabled` | *(Managed only)* Allow channels on Team/Enterprise | `true` |
| `strictKnownMarketplaces` | *(Managed only)* Marketplace source allowlist; `[]` = full lockdown (incl. official) | `[{"source": "github", "repo": "acme/plugins"}]` |
| `blockedMarketplaces` | *(Managed only)* Marketplace source denylist | `[{"source": "github", "repo": "untrusted/plugins"}]` |
| `pluginSuggestionMarketplaces` | *(Managed only)* Marketplaces allowed to surface plugin suggestions | `["acme-corp-plugins"]` |
| `strictPluginOnlyCustomization` | *(Managed only)* `true` or subset of `["skills", "agents", "hooks", "mcp"]` — only plugins/managed may supply those | `["skills", "hooks"]` |
| `disableCommandPluginSources` | *(Managed only)* Block `command` plugin sources and marketplace `headersHelper` commands (unset follows `allowManagedHooksOnly`) | `true` |
| `disableSideloadFlags` | *(Managed only)* Reject `--plugin-dir`, `--plugin-url`, `--agents`, `--mcp-config` | `true` |

---

## Subagents & Sessions

Subagent Markdown files define specialized assistants. Locations by priority (highest first):

| Location | Scope |
| --- | --- |
| Managed settings | Organization-wide |
| `--agents` CLI flag (JSON) | Current session |
| `.claude/agents/` | Current project |
| `~/.claude/agents/` | All your projects |
| Plugin `agents/` directory | Where plugin is enabled |

See `https://code.claude.com/docs/en/sub-agents.md` for the file format.

| Key | Description | Example |
| --- | --- | --- |
| `disableAgentView` | Turn off background agents/agent view | `true` |
| `crossSessionInbound` | Messages from your other sessions: `"accept"`\|`"hold"`\|`"refuse"` (v2.1.224+) | `"hold"` |
| `isolatePeerMachines` | Require approval before `SendMessage` reaches sessions on other machines; `true` from any scope wins | `true` |

---

## Sandbox

> [!NOTE]
> OS-level isolation for Bash, PowerShell, and Monitor commands and their children. macOS, Linux, WSL2 only.

```json
{
  "sandbox": {
    "enabled": true,
    "autoAllowBashIfSandboxed": true,
    "failIfUnavailable": false,
    "excludedCommands": ["docker *"],
    "allowUnsandboxedCommands": true,
    "filesystem": {
      "allowWrite": ["/tmp/build", "~/.kube"],
      "denyWrite": ["/etc", "/usr/local/bin"],
      "denyRead": ["~/.aws/credentials"],
      "allowRead": ["."]
    },
    "network": {
      "allowedDomains": ["github.com", "*.npmjs.org"],
      "deniedDomains": ["sensitive.internal.com"],
      "allowUnixSockets": ["/var/run/docker.sock"],
      "allowAllUnixSockets": false,
      "allowLocalBinding": true,
      "httpProxyPort": 8080,
      "socksProxyPort": 8081
    }
  }
}
```

**Defaults**: `enabled` `false`, `autoAllowBashIfSandboxed` `false`, `allowUnsandboxedCommands` `true`, `failIfUnavailable` `false`. `autoAllowBashIfSandboxed` defaulted to `true` before v2.1.324 (settings-reference docs; the changelog has no 2.1.324 heading and lists the change under 2.1.325, so the exact version is a source conflict). In auto mode it approves nothing (v2.1.345+; with `permissions.blockReadsOutsideWorkingDirectories` also on, it can change whether you or the classifier review blocked reads), so a bare `Bash` ask rule applies to every Bash command there; remove the rule or narrow it (`Bash(git push *)`) to let the classifier decide. Outside plan mode and auto mode, with it `true` sandboxed commands can skip a bare `Bash` ask rule. With it `false`, sandboxed commands follow the regular permission flow; to keep them running without prompts set `sandbox.enabled` and `sandbox.autoAllowBashIfSandboxed` to `true`, and in managed settings put the key in the highest-ranking managed source. Changelog only (v2.1.353): Claude Code asks for approval when a gateway's managed settings turn on `sandbox.autoAllowBashIfSandboxed`; `claude doctor` warns about Windows-style sandbox paths in your own settings on macOS and Linux and about a managed `sandbox.enabled: false` that turns off your own sandbox setting; a managed `sandbox` value that isn't an object, such as `false`, no longer turns the sandbox on on macOS (regression in v2.1.352). Changelog only (v2.1.352): `sandbox.network.allowLocalPorts` lets sandboxed commands on macOS connect to specific localhost ports (not in the settings-reference docs); sandboxed sessions on macOS and Linux run shell startup files in an empty folder, so project-only aliases and functions don't load (set `env` in settings); `allowRead` and `allowWrite` paths ending in a space open only that exact name. Changelog only (v2.1.325): Claude Code on the web, cloud scheduled tasks and Cowork cloud sessions start despite `sandbox.failIfUnavailable`, since the hosted container has no command sandbox.

Changelog only: v2.1.345 added managed `sandbox.allowManagedExcludedCommandsOnly` (only admins can exclude commands from the sandbox), made the sandbox keep Claude Code's own program read-only, and (Linux, breaking) made it start the system's `bwrap` and `socat` even if others come first on `PATH` (managed `bwrapPath`/`socatPath` pick others). v2.1.340 added managed `lockedEffortLevel` (admins lock the organization's effort level). The settings-reference docs list neither key.

**Path prefixes**: `/` = absolute, `~/` = home-relative, `./` or no prefix = project/user-relative.

**Additional sandbox keys:**

| Key | Description | Example |
| --- | --- | --- |
| `network.allowMachLookup` | *(macOS)* XPC/Mach service names; trailing `*` prefix match, `"*"` = all | `["com.apple.coresimulator.*"]` |
| `network.allowManagedDomainsOnly` | *(Managed only)* Only managed `allowedDomains` apply | `true` |
| `network.strictAllowlist` | *(User or managed)* Deny (not prompt) sandboxed commands outside the allowlist | `true` |
| `network.tlsTerminate` | *(User or managed)* Terminate TLS in the proxy; `{}` or `{caCertPath, caKeyPath}`. Needed for `mask` credentials | `{}` |
| `filesystem.allowManagedReadPathsOnly` | *(Managed only)* Only managed `filesystem.allowRead` applies | `true` |
| `filesystem.disabled` | *(User or managed)* Skip filesystem isolation, keep network isolation | `true` |
| `ignoreViolations` | Command-substring → violation substrings to silence (still blocked, just not reported) | `{"*": ["/etc/hosts"]}` |
| `ripgrep` | *(User or managed)* Custom `rg` for the sandbox: `{command, args?}` | `{"command": "/opt/bin/rg"}` |
| `credentials.files` | `[{path, mode: "deny"\|"mask", ...}]`; `mask` entries dropped from project/local files | `[{"path": "~/.aws/credentials", "mode": "deny"}]` |
| `credentials.envVars` | `[{name, mode: "deny"\|"mask", ...}]`; `mask` needs `network.tlsTerminate` | `[{"name": "GITHUB_TOKEN", "mode": "deny"}]` |
| `credentials.allowPlaintextInject` | *(User or managed)* Allow `mask` substitution over plain HTTP (default `false`) | `true` |
| `credentials.awsPairs` | *(User or managed)* Pair non-standard AWS var names for SigV4 re-signing: `{accessKeyIdVar, secretAccessKeyVar, sessionTokenVar?}` (v2.1.224+) | — |
| `credentials.sigv4` | *(User or managed)* `{streaming, presigned, sigv4a}` each `"deny"` (default) \| `"passthrough"` (v2.1.224+) | `{"streaming": "passthrough"}` |
| `allowAppleEvents` | *(macOS, user or managed)* Allow Apple Events (`open`/`osascript`). **Removes code-execution isolation** | `true` |
| `allowNestedUserNamespaces` | *(Linux/WSL2, user or managed, v2.1.305+)* Let sandboxed commands create user namespaces (Chromium/Electron's own sandbox, nested bubblewrap, `unshare`). `true` turns off a security boundary: code from a sandboxed command can end up outside the sandbox, so no sandbox restriction should be relied on. For rootless Podman/Buildah use `excludedCommands` instead. A `true` is ignored in project settings and when `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`; default `false` | `true` |
| `enableWeakerNestedSandbox` | *(Linux/WSL2)* Weaker sandbox for unprivileged Docker. **Reduces security** | `true` |
| `enableWeakerNetworkIsolation` | *(macOS)* Allow system TLS trust service. **Reduces security** | `true` |
| `allowNewRepositories` | *(macOS, user or managed; v2.1.346+)* Let sandboxed commands clone or create a Git repository in a new folder up to two levels inside the working directory (`lib`, `vendor/lib`; a dot-prefixed path such as `.build/lib` stays blocked). Weakens the sandbox. Default `false`; without it a sandboxed `git clone` into a new folder can fail with `Operation not permitted` | `true` |
| `credentials.preset` | *(User or managed; v2.1.341+)* `"standard"` (default) hides common credential locations such as `~/.ssh` and `~/.aws` from sandboxed commands (`filesystem.allowRead` can reopen one); `"none"` leaves them readable, including Claude Code's sign-in token files. Some Claude Desktop sessions leave them readable even with `"standard"`. With managed `"standard"`, only managed settings can set `filesystem.disabled`; with `filesystem.allowManagedReadPathsOnly` on, `"none"` counts only from managed settings | `"none"` |
| `bwrapPath` / `socatPath` | *(Managed only, Linux/WSL2)* Absolute path to `bwrap`/`socat` | `"/opt/admin/bwrap"` |

---

## Attribution & Git

```json
{
  "attribution": {
    "commit": "Co-Authored-By: Claude <noreply@anthropic.com>",
    "pr": "",
    "sessionUrl": false
  },
  "includeGitInstructions": true
}
```

- `attribution.commit` — default `Co-Authored-By: <active model name> <noreply@anthropic.com>`; `""` hides it.
- `attribution.pr` — default `🤖 Generated with [Claude Code](https://claude.com/claude-code)`; `""` hides it.
- `attribution.sessionUrl` — default `true`; add the claude.ai session link (cloud/Remote Control sessions).
- `"attribution": false` hides all attribution — requires v2.1.281+; earlier versions reject it **and skip the whole settings file**.

---

## Worktree settings

```json
{
  "worktree": {
    "baseRef": "fresh",
    "symlinkDirectories": ["node_modules", ".cache"],
    "sparsePaths": ["packages/my-app", "shared/utils"],
    "bgIsolation": "worktree"
  }
}
```

| Key | Description | Example |
| --- | --- | --- |
| `worktree.baseRef` | `"fresh"` (default, `origin/<default-branch>`) or `"head"` (local `HEAD`, includes unpushed commits) | `"head"` |
| `worktree.symlinkDirectories` | Dirs (repo-relative) symlinked into each worktree | `["node_modules"]` |
| `worktree.sparsePaths` | Sparse-checkout dirs (unset = whole tree) | `["packages/my-app"]` |
| `worktree.bgIsolation` | Background sessions: `"worktree"` (default) or `"none"` | `"none"` |
| `worktree.location` | Folder on a remote machine where Claude Desktop SSH sessions create worktrees, instead of `<project-root>/.claude/worktrees/`. Absolute path or `~/…`; **user scope only**, in `~/.claude/settings.json` on the remote machine. Only the desktop app reads it (`--worktree`, `EnterWorktree`, isolated subagents, and background sessions ignore it; needs Claude Desktop v1.44121.0+). A **Worktree folder** set on the SSH connection in Desktop takes precedence | `"~/worktrees"` |

---

## Misc / Enterprise

| Key | Description | Example |
| --- | --- | --- |
| `disableDeepLinkRegistration` | `"disable"` prevents `claude-cli://` handler registration | `"disable"` |
| `allowedHttpHookUrls` | Allowlist for HTTP hook URLs (merges across files) | `["https://hooks.example.com/*"]` |
| `httpHookAllowedEnvVars` | Env vars HTTP hooks may interpolate into headers | `["MY_TOKEN"]` |
| `allowManagedHooksOnly` | *(Managed only)* Only managed + force-enabled plugin hooks run; also narrows `statusLine`/`fileSuggestion` | `true` |
| `allowManagedPermissionRulesOnly` | *(Managed only)* Only managed permission rules apply | `true` |
| `forceRemoteSettingsRefresh` | *(Managed only)* Block startup until remote managed settings are fetched | `true` |
| `wslInheritsWindowsSettings` | *(Managed only, Windows source)* WSL reads the Windows policy chain | `true` |
| `managedSourcesBehavior` | *(Managed only)* `"first-wins"` (default) or `"merge"` across admin sources | `"merge"` |
| `parentSettingsBehavior` | *(Managed only)* `"first-wins"` (default) or `"merge"` for embedder-supplied managed settings | `"merge"` |
| `policyHelper` | *(Managed only; plist/HKLM/managed file)* `{path, timeoutMs (default 10000, min 1000), refreshIntervalMs (0 or ≥60000)}` | `{"path": "/usr/local/bin/claude-policy"}` |
| `requiredMinimumVersion` / `requiredMaximumVersion` | *(Managed only)* Hard version floor/ceiling; invalid value ignored | `"2.1.150"` |
| `claudeMd` | *(Managed only)* Org-managed CLAUDE.md text | `"Always run make lint before committing."` |
| `enableArtifact` | `false` turns the Artifact tool off from any file; nothing turns it back on | `false` |
| `disableBrowserExternalNavigation` | *(Managed only)* Block external browsing in desktop Browser pane | `true` |
| `browserExternalPageTools` | *(Managed only)* `"disabled"` stops tools on external pages | `"disabled"` |
| `disableMobileSimulatorTools` | *(Managed only)* Block iOS Simulator pane tools | `true` |
| `disableDesktopLocalSessions` | *(Managed only)* Turn off on-device Desktop Code sessions | `true` |
| `sshHostAllowlist` | *(Managed only, Desktop only)* SSH host patterns; `[]` disables SSH sessions | `["*.example.com"]` |
| `allowClaudeInChromeWithManagedMcp` | *(Managed only, on-machine)* `true` lets the built-in Claude in Chrome server run alongside a deployed `managed-mcp.json`, which otherwise blocks it in terminal sessions (v2.1.282+). Ignored in server-managed settings, HKCU, user, and project settings | `true` |
| `allowAllClaudeAiMcps` / `managedMcpServers` | *(Managed only)* See `references/mcp.md` | — |

---

## Deprecated and removed keys

| Key | Status | Use instead |
| --- | --- | --- |
| `voiceEnabled` | Deprecated since v2.1.92, still read | `voice.enabled` |
| `includeCoAuthoredBy` | Deprecated since v2.0.62; ignored once `attribution.commit`/`pr` is set | `attribution` |
| `disableArtifact` | Deprecated; `true` still = `enableArtifact: false`, `false` ignored | `enableArtifact` |
| `keybindingFlavor` | Deprecated since v2.1.261, no effect (still accepted) | — |
| `taskOutputMaxChars` | Removed in v2.1.277 with the `TaskOutput` tool | — |
| `permissionExplainerEnabled` | *(Global config)* Removed in v2.1.257 | — |
| `teammateDefaultModel` | *(Global config)* Removed in v2.1.234 | — |

---

## Global config (~/.claude.json only)

These go in `~/.claude.json`, NOT in `settings.json`. `~/.claude.json` also holds sign-in state, MCP servers (user/local scope), and per-project trust.

> [!NOTE]
> `theme`, `verbose`, `showTurnDuration`, `terminalProgressBarEnabled`, `teammateMode`, `agentPushNotifEnabled`, `inputNeededNotifEnabled`, `preferredNotifChannel`, `remoteControlAtStartup`, and `respectGitignore` are `settings.json` keys; Claude Code still reads a value left in `~/.claude.json` by older versions when no settings file sets it.

| Key | Description | Example |
| --- | --- | --- |
| `autoConnectIde` | Auto-connect to running IDE from external terminal (default `false`) | `true` |
| `autoInstallIdeExtension` | Auto-install IDE extension (default `true`) | `false` |
| `copyOnSelect` | Copy mouse selections in fullscreen/agent view (default `true`) | `false` |
| `diffTool` | `"auto"` (default, IDE diff viewer) or `"terminal"` | `"terminal"` |
| `externalEditorContext` | Prepend Claude's last response as comments in `Ctrl+G` editor (default `false`) | `true` |
| `claudeInChromeDefaultEnabled` | Start every interactive CLI session with Chrome integration on, without `--chrome` (also applies to VS Code extension sessions from v2.1.287). `--chrome` / `--no-chrome` override per session; `/chrome` → **Enabled by default** writes it | `true` |
| `copyFullResponse` | `/copy` copies the full response without showing the picker (default `false`) | `true` |
| `defaultToAgentsView` | `claude` with no arguments opens agent view instead of a new conversation (default `false`) | `true` |
| `leftArrowOpensAgents` | `←` on an empty prompt backgrounds the session and opens agent view (default `true`) | `false` |
| `prStatusFooterEnabled` | Footer badge for the current branch's open pull/merge request (default `true`) | `false` |
| `showNotificationPreviews` | Whether desktop notifications from your terminal preview the conversation (session name and the start of Claude's reply or question); `false` shows a generic message. Rolling out gradually, `/config` shows **Show previews in local notifications** once it reaches you; default `true`; v2.1.348+ | `false` |

---

## Complete annotated example

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "autoUpdatesChannel": "latest",
  "model": "claude-sonnet-5",
  "effortLevel": "high",
  "language": "english",
  "permissions": {
    "defaultMode": "default",
    "allow": [
      "Bash(npm run *)",
      "Bash(git status)",
      "Bash(git diff *)",
      "Bash(git log *)",
      "WebSearch"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./secrets/**)"
    ]
  },
  "hooks": {
    "Stop": [
      {
        "hooks": [{
          "type": "command",
          "command": "echo 'Claude finished' | wall 2>/dev/null || true",
          "async": true
        }]
      }
    ]
  },
  "env": {
    "NODE_ENV": "development"
  }
}
```
