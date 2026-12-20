# Changelog

Changes to the `client-config-opencode` skill, newest first.

## 2026-12-20 — v2.14 (family standard: structure only; basis unchanged)

Basis unchanged: V2 2.6.6 and V1 1.19.6. No claim was re-verified.

- `SKILL.md`: added `license: MIT` and a `Basis:` line for each release line.
- `SKILL.md`: "Workflow" now comes after "Config file map". Removed a note that `{file:}`
  substitution in V2 agent `system` was verified on 2.0.27; earlier entries below record it.
- `references/v2/plugins.md`: removed its basis note, which matched the skill's.
- `README.md`: rewritten to the family outline (Overview, Scripts, Evaluation results, Official
  Documentation) with the standard version banner.

## 2026-12-20 — v2.13 (one manifest schema, fetch script and self-update procedure; basis unchanged)

Basis unchanged: V2 2.6.6 and V1 1.19.6. No reference file changed, and no claim was re-verified.

- `sources.json`: schema version 1, with release lines `v1` (GitHub releases) and `v2`
  (`CHANGELOG.md` at the tag). The `schema_urls` were already among the reference URLs.
- `scripts/update-references.py` is now the script the four client-config skills share: `fetch`,
  `release-notes`, `reconcile` and `report`. Fetching a source no longer counts as reviewing it,
  and a run with a failed URL keeps and records nothing. Python 3.10 or later.
- `scripts/update-references.py report --format pr-table` prints the "Sources checked" table of a
  weekly refresh PR.
- `SKILL.md`: the self-update procedure is the shared one, with the V1 and V2 split under
  "Client-specific checks".
- No source has a reconciled baseline yet, so the first refresh reads every source.
- `sources.json` drops `opencode.ai/v2/docs/sharing/`, which returns 404: session sharing was
  removed in 2.0.30, and the references already say so. Without this, every `fetch` failed.
- `sources.json` and the V2 references' links move from the deprecated `opencode.ai/v2/docs/` paths to
  `opencode.ai/docs/`, and the V1 references' sources move to `opencode.ai/v1/docs/`, since
  `opencode.ai/docs/` now serves V2. The index is `opencode.ai/docs/llms.txt`. The V1 `tui`,
  `keybinds` and `rules` pages redirect to V2 pages upstream.
- Reconciliation is recorded per reference mapping, so a new mapping or a changed `covers` is unreconciled;
  a release window is also checked against the published releases, so a gap in the notes fails.
- The `v1` release line is checked against npm's `opencode-ai` versions, as GitHub's release list can omit one.
- The `v2` release line is checked against `opencode.ai/changelog.json`, which the cloud routine can reach.

## 2026-12-20 — v2.12 (release-notes-only labels re-checked; basis unchanged)

Basis unchanged: V2 2.6.6 and V1 1.19.6. Every V2 claim that rested on release notes alone was
re-checked against the published V2 docs (opencode.ai/v2/docs, fetched 2026-12-20). The binaries were
not run.

- `references/v2/plugins.md`: promoted `ctx.permission.assert`, `ctx.session.list`, session
  instruction entries and the session `http.request` response hook, which the build docs now cover.
  `ctx.permission.assert` now records that a plain rejection ends the current step.
- `references/v2/mcp.md`: MCP elicitation forms are documented; the resilience changes stay labeled.
- Every remaining release-notes-only claim in `cli.md`, `config-schema.md`, `mcp.md`, `plugins.md`
  and `providers.md` now carries its version and the docs-check date.
- `sources.json`: removed the two `CHANGELOG.md` URLs, which are release notes, and their `covers` text.
  Release notes stay window input for the weekly refresh. The `/v2/docs/sharing/` page now returns 404.

## 2026-12-20 — v2.11 (verified against V2 2.6.6 and V1 1.19.6)

Baselines: V2 2.5.1 → 2.6.6 (tags `v2.6.0`, `v2.6.1`, and `v2.6.3`, 2026-12-17, `v2.6.4`, 2026-12-18, `v2.6.5`, 2026-12-19, and `v2.6.6`, 2026-12-20;
there is no `v2.6.2` tag); V1 1.19.6 is still the newest V1 tag. Sources are the tag diff `v2.5.1...v2.6.6` of the English V2 docs
source (`services/site/src/docs/content`: config, cli/config, cli/keybinds, providers, mcp-servers, plugins, policies, skills,
websearch, enterprise, build/plugins), the V2 config schema and flag source at `v2.6.6`, and the V2 `CHANGELOG.md` sections for 2.6.0 to
2.6.6. The binaries were **not** run.

- `references/v2/config-schema.md`: the feature-flag registry is now 29 keys. `mcp_skills`, `litellm`, and `identities` left it (shipped
  on by default in 2.6.0); `session_asset`, `codemode_wait`, `subagent_join`, `codemode_shell_timeout`, `idle_compaction`, `portkey`,
  `bifrost`, `identity_status`, `no_project`, and `sidebar_multi_select` joined. Opt-in only now: `todo`, `codemode_wait`, `env_secrets`,
  `model_speeds`, `idle_compaction`. `subagent_depth` defaults to `2` (was `1`); `session_tools` is deprecated; `video_generate` takes a
  `duration`; the Windows `HKLM\SOFTWARE\Policies\opencode` registry key is the highest managed-config source; the Perplexity web
  search provider; MCP server skills (`<server>:<skill>`, the `*@sha256:*` ask rule, and a `skill.use` `*:*` deny); Console workspace config
  now sets `model`, `default_agent`, `compaction`, `tool_output`, `media`, `warming`, and `agents`; the `identities` row now points at the
  documented company sign-in.
- `references/v2/providers.md`: Vertex `location` defaults to `global`; ChatGPT and OpenAI API context caps rewritten (272,000 and 500,000;
  provider-price caps elsewhere; Claude 432,000); Kong AI Gateway, Portkey, Bifrost, gateway model `discovery`, and Google AI Ultra sign-in;
  Azure and Vertex may name an `identity`; LiteLLM is no longer experimental.
- `references/v2/mcp.md`: the 2-second tool wait that `startup` does not extend; `identity` needs no flag.
- `references/v2/permissions.md`: the Windows registry in the policy precedence table. `references/v2/agents.md`: subagent depth two.
  `references/v2/plugins.md`: GUI plugins move to a `plugin.toml` manifest and load from project config after approval.
  `references/v2/cli.md`: `/highlights` is only in builds that embed highlights; command palette `ctrl+shift+p`/`super+k` and
  `super+alt+[`/`]` user-message bindings; `experimental.terminal-results`.
- `sources.json`: pins and `covers` text moved to `v2.6.6`; the enterprise docs page added to the providers entry.
- Built-in `general` subagent: the 2.6.6 source no longer denies `subagent` for it (it still denies questions), while the 2.6.6 agents docs
  page still says it cannot launch subagents; the references follow the source and record the conflict. The Claude context cap is its own
  plugin, `opencode.provider.claude-context-caps`, to list with `-` beside the documented OpenAI one.
- Source conflicts recorded, not resolved: `model_speeds` (2.4.6 notes say removed, the 2.6.6 registry still lists it);
  `shell_timeout_background` (still absent from the schema); the Windows registry, Entra, `gcloud`, and Workforce Identity Federation
  paths rest on docs the vendor says it has not tested.
- Not changed: the Rune-based Desktop and Web rewrite, GUI plugin authoring (Psychoscript), the browser engine, image, video and speech
  generation details beyond `video_generate.duration`, realtime voice providers, Code Mode engine changes, automations `timeout`,
  OpenCode Go notices, SDK and plugin-host API changes, installer CPU floor, Nix, and the Export Logs and performance-trace desktop
  features, none of which have a configuration or agent-authoring surface here.

## 2026-12-13 — v2.10 (verified against V2 2.5.1 and V1 1.19.6)

Baselines: V2 2.4.5 → 2.5.1 (tags `v2.4.6`, 2026-12-08, `v2.5.0` and `v2.5.1`, 2026-12-09); V1 1.19.6 is still the newest
V1 tag. Sources are the tag diff `v2.4.5...v2.5.1` of the English V2 docs source (`services/site/src/docs/content`: 7
pages bear on these skills), the V2 config schema and flag source at `v2.5.1`, and the V2 `CHANGELOG.md` sections for
2.4.6 to 2.5.1. The binaries were **not** run.

- **Correction to v2.9:** the `agents.title.model` top-level row added in v2.9 came from `Config.Patch`, the config-patch
  API, not the config file schema, so it is removed. `small_model` still maps to `agents.title.model` (migration docs).
- `references/v2/mcp.md`: `pool` now defaults to `true` for remote servers (2.5.0 docs; `false` gives each directory its own,
  and a local server still needs `pool: true`); a server `identity` field.
- `references/v2/config-schema.md`: registry now has 22 keys (`model_promotions`, `codemode_repl`, `litellm`, `identities`,
  `rich_media`, `mcp_apps`, `env_secrets` added; `google_ai_plan` removed); `env_secrets` and `model_speeds` are opt-in only;
  top-level `identities` and `experimental.machine_relays` (schema descriptions only); `experimental.server.pair` policy
  action; Windows managed config path resolution. Source conflict recorded: the 2.4.6 release notes say `model_speeds`,
  `/speed`, and `/fast` were removed, but the 2.5.1 schema still lists the flag.
- `references/v2/permissions.md`: the stricter `plugin.use` rule (exact Git and URL sources for allow rules, no wildcards; a deny also matches the source as written) and the
  `experimental.server.pair` remote-access policy.
- `references/v2/providers.md`: LiteLLM provider (experimental), provider `identity`, Copilot model list for
  `COPILOT_GITHUB_TOKEN` and Auto tier variants (release notes only).
- `references/v2/cli.md`: the `model_speeds` conflict is noted on the speed keybinds.
- `sources.json`: pins and `covers` text moved to `v2.5.1`.
- Not changed: enterprise `/.well-known/opencode` manifest and `remote_config`, MCP Apps and `rich_media` behavior beyond the
  flag rows, ACP, Code Mode engine and `classify` tool, Gemini audio and video reading, media and payload recovery, usage
  windows for OpenCode Go, Desktop, TUI, SDK, and install-script changes, none of which have a configuration or
  agent-authoring surface here.

## 2026-12-06 — v2.9 (verified against V2 2.4.5 and V1 1.19.6)

Baselines: V2 2.4.2 → 2.4.5 (tags `v2.4.3`, 2026-11-29, `v2.4.4`, 2026-12-02, and `v2.4.5`, 2026-12-04); V1 1.19.6 is
still the newest V1 tag. Sources are the tag diff `v2.4.2...v2.4.5` of the English V2 docs source
(`services/site/src/docs/content`, about 20 pages bear on these skills), the V2 config schema and flag source at `v2.4.5`
(`packages/schema/src/config.ts`, `config/{flag,model,policy}.ts`, `model-compatibility.ts`, `model.ts`), and the V2
`CHANGELOG.md` sections for 2.4.3 to 2.4.5. The binaries were **not** run.

- `references/v2/config-schema.md`: the experimental registry changed again (`codemode_agents`, `google_ai_plan`,
  `browser_stream_tunnel` added; `recommended_api` removed and on by default; `opencode_api` no longer opt-in only and
  now permission-checked; `home_memory` is global; `todo` is the only opt-in-only flag; `google_ai_plan` joins `opencode_api`
  as local-only). The compaction window is the model's `limit.input` capped at `limit.context`. `agents.title.model`. Skills
  are discovered up to the filesystem root. The CLI now adds loopback addresses to `NO_PROXY` itself. `random` web search
  now fails over on quota and provider errors, not only HTTP 429.
- `references/v2/mcp.md`: the `protocol` table now says `auto` is the default (the 2.4.2 refresh left the old table
  row), 5xx probe fallback, DCR port reuse, `callback_port` and `scope` refresh behavior, and dropped-server reconnects.
- `references/v2/providers.md`: Anthropic Messages `requireSignature` and `supportsSystemUpdates`, the full model `type`
  list, and the 10-minute header timeout for Gemini and DeepSeek.
- `references/v2/permissions.md`: MCP action names keep hyphens, and the `experimental.tool.auto` and
  `experimental.permission.save` policy actions (release notes and schema comments).
- `references/v2/agents.md`, `references/v2/migration.md`: Markdown agent `name` frontmatter, filesystem-root discovery,
  `cli.json` migration details (`kv.json`, `tui.json` ignored once `cli.json` exists).
- `references/v2/plugins.md`: `ctx.catalog` removed in favor of `ctx.provider` and `ctx.model`, `session.http.request`
  `event.response`, `context.tool.call`.
- `references/v2/cli.md`: `session.find` keybind.
- `sources.json`: pins moved to `v2.4.5`, and the `v2.4.5` `config/policy.ts` (permissions) and `config/model.ts`,
  `model-compatibility.ts`, and `model.ts` (providers) sources this refresh used are now pinned; `covers` text re-dated.
- `references/v2/mcp.md`: the `protocol` field row now cites the 2.4.5 schema.
- `agent-creator-opencode` `SKILL.md` Step 1: notes that V2 `name` frontmatter overrides the path-derived agent ID.
- Not changed: Desktop, TUI, SDK, ACP, enterprise, OpenTelemetry export, Docker and Console changes, the GPT-6.2 prompt
  work, bundled ripgrep, Code Mode catalog and `@input` parsing, new themes, and `opencode://` link confirmations, which
  have no configuration or agent-authoring surface here.

## 2026-11-29 — v2.8 (verified against V2 2.4.2 and V1 1.19.6)

Baselines: V2 2.3.2 → 2.4.2 (tags `v2.4.0` and `v2.4.1`, 2026-11-23, and `v2.4.2`, 2026-11-25); V1 1.19.6 is the newest V1
tag and is unchanged. Sources are the tag diff `v2.3.2...v2.4.2` of the V2 docs source (`services/site/src/docs/content`,
about 10 pages bear on these skills), the V2 config schema and flag source at `v2.4.2`
(`packages/schema/src/config/{experimental,flag}.ts`, `packages/core/src/flag/resolve.ts`, and
`packages/schema/src/{config,mcp,automation}.ts`), and the V2 `CHANGELOG.md` sections for 2.4.0 to 2.4.2. The binaries were **not** run.

- `references/v2/config-schema.md`: top-level `automations` (default on) with the 2.4.0 automation behavior (release notes
  and schema only); the experimental registry is rebuilt (`recommended_api`, `model_speeds`, `machines`, `home_memory`,
  `project_overlay`, `opencode_api`, `mcp_skills`, `compaction_jobs`, `sqlite_fts` added; `automations`, `mcp_events`, and
  `video_generate` left the registry; `schedules` is no longer an alias; `todo` and `opencode_api` are opt-in only,
  `opencode_api` is local-only, `full_codemode` is no longer opt-in only), `part_rows` defaults to `true`,
  `video_generate` and `image_generate` are `{ model }` settings (`generate_video`, `generate_image`), and the `claude-agent`
  web search provider. `shell_timeout_background` stays recorded as removed.
- `references/v2/mcp.md`: `protocol` now defaults to `auto` (it was `legacy`).
- `references/v2/providers.md`: Claude Agent `settings.configDir` (account switching and rotation), a provider `timeout`
  now covers every request type, and GitHub Copilot no longer reads `GITHUB_TOKEN` (use `COPILOT_GITHUB_TOKEN`).
- `references/v2/plugins.md`: version-following plugins (`@latest`, ranges, Git branches, `semver:`) update themselves.
- `references/v2/cli.md`: the `opencode` theme is now the new theme, `opencode-classic` is the previous one, and the
  `speed.list` and `speed.cycle` keybinds.
- `references/v2/permissions.md`: `generate_image` replaces `experimental_image_generate`, a `webfetch` "always allow"
  covers one site, and the shell-scanner wording (a scanner error only when a `shell` deny rule applies).
- `sources.json`: schema and flag source pins moved to `v2.4.2` (the resolver is now `flag/resolve.ts`), and the
  `v2.4.2` `packages/schema/src/mcp.ts`, `automation.ts` and `CHANGELOG.md` sources added so the MCP `protocol`,
  automation and release-note claims can be re-fetched (the live `dev` changelog stays listed for later refreshes).
- `references/v2/mcp.md`, `references/v2/plugins.md`: source headers re-dated to the 2.4.2 basis.
- Not changed: the runtime `Agent.Info` `instructions` field (in the core schema, not in the agent config schema or docs,
  so it is not an authoring field here), the Code Mode session tool path rename (`tools.opencode.session.rename`), Effect
  plugin automation APIs, enterprise policy examples, MCP Events details, plugin GUI docs, Desktop, TUI, SDK, and
  Console changes, and the GPT-6.2 system prompt (no configuration surface).

## 2026-11-22 — v2.7 (verified against V2 2.3.2 and V1 1.19.6)

Baselines: V2 2.3.0 → 2.3.2 (tags `v2.3.1`/`v2.3.2`, the latter 2026-11-18; `CHANGELOG.md` has a 2.3.2 section only); V1
1.19.5 → 1.19.6 (tagged 2026-11-17). Sources are the tag diff `v2.3.0...v2.3.2` of the V2 docs source
(`services/site/src/docs/content`, 4 pages bear on these skills: `compaction`, `config`, `instructions`, `migrate-v1`),
the V2 config schema and flag source at `v2.3.2` (`packages/schema/src/config/{experimental,flag,compaction}.ts`), the
core commits behind the changes, and the V2 `CHANGELOG.md`. V1 changes come from the `v1.19.5...v1.19.6` commit log.
Neither binary was run, so binary-dependent claims keep their earlier basis.

- `references/v2/config-schema.md`: background compaction is now `compaction.background`, on by default, and no longer an
  experimental flag; the fallback and skip rules changed (a model or instructions change no longer forces a normal
  summary). V2 now falls back to `CLAUDE.md` where a directory has no `AGENTS.md` and to `~/.claude/CLAUDE.md` without a
  global `AGENTS.md`, reversing the earlier "not discovered" statement; `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT` and
  `OPENCODE_DISABLE_CLAUDE_CODE` both skip every `CLAUDE.md`. The experimental registry is now `todo`, `media_blob`,
  `automations`, `artifacts`, `video_generate`, `console_watches`, `mcp_events`, and `full_codemode`; `schedules` is a
  deprecated alias of `automations`; `full_codemode` is opt-in only and skipped by `all` and `all_flags`; the resolver
  also reads aliases. `shell_timeout_background` is absent from the 2.3.2 schema, registry, and code while the 2.3.2
  release notes still list it under 2.3.0, so it is recorded as a conflict, not resolved.
- `references/v2/migration.md`, `SKILL.md`: `CLAUDE.md` fallback and per-directory picking (an `AGENTS.md` at the root no
  longer hides a nested `CLAUDE.md`, unlike V1), and the compaction default.
- `references/v2/providers.md`: the model `type` field also accepts `video` (2.3.2 schema).
- `sources.json`: schema source pins moved to `v2.3.2` and `compaction.ts` is now pinned.
- Not changed: Console model and pricing pages, desktop, SDK, plugin-authoring and site changes, the GPT-6.2 system prompt
  caching fix (release notes only, no configuration surface), V1 1.19.6 (CI, a desktop upgrade offer, and a cap on images
  re-sent from history, with no config or agent-authoring surface), the video generation API itself and `mcp_events`
  details beyond the flag rows.

## 2026-11-15 — v2.6 (verified against V2 2.3.0 and V1 1.19.5)

Baselines: V2 2.2.6 → 2.3.0 (tags `v2.2.7`, 2026-11-10, and `v2.3.0`, 2026-11-13); V1 1.19.5 is the newest V1 tag and is
unchanged. Sources are the tag-to-tag diff `v2.2.6...v2.3.0` of the V2 docs source (`services/site/src/docs/content`,
16 pages changed, of which 9 bear on these skills), the V2 config schema and flag resolver source at `v2.3.0`, the V2
`CHANGELOG.md` sections for 2.2.7 and 2.3.0, and the published `cli.json` schema. The 2.3.0 binary was **not** run, so
binary-dependent claims keep their earlier basis.

- `references/v2/config-schema.md`: warming now defaults to `interval: "auto"` (it was `"4 minutes"`), with the new
  rules (explicit interval at or above `duration` is rejected, an `"auto"` one that long is skipped, subagent sessions are
  not warmed, intervals count from send time, no overlap with running requests, a cache miss stops warming) and the
  `settings.cache.warming` override now shown in the docs; the experimental flag registry grew from five to eight keys
  (`shell_timeout_background`, `console_watches`, `mcp_events`, the last two on schema descriptions and release notes
  alone), `codemode_vm` is deprecated and ignored because Code Mode always runs on the VM (which resolves the conflict
  recorded in v2.5), and the flag resolver logic is unchanged; antivirus HTTPS-scanning fix via `NODE_EXTRA_CA_CERTS`.
- `references/v2/providers.md`: new Cache lifetime (`settings.cache.ttl`) and Client certificates (`settings.tls`, mutual
  TLS) sections, and `capabilities.freeform` (`text`, `regex`, `lark`).
- `references/v2/permissions.md`, `references/v2/mcp.md`: denying `execute` now lists the tools Code Mode would reach as
  direct tools (and keeps an MCP server's instructions without the Code Mode line) instead of removing them.
- `references/v2/plugins.md`: the `-opencode.fork-notice` plugin switch for the fork notice added in 2.3.0.
- `references/v2/cli.md`: `session.verbosity` now defaults to `low` (release notes only).
- `sources.json`: schema source pins moved to `v2.3.0`, and the flag resolver source (`packages/core/src/flag.ts`) is now
  pinned so a refresh stages it.
- Not changed: subagents always running in the background is recorded in `agent-creator-opencode` (agents reference)
  because this skill has no subagent-launch coverage; Desktop, SDK, site, Console, ACP, and shell-output changes; the
  Copilot Auto model pick and other release-note-only behavior changes with no configuration surface; V1 references.

## 2026-11-08 — v2.5 (verified against V2 2.2.6 and V1 1.19.5)

Baselines: V2 2.2.5 → 2.2.6 (tag `v2.2.6`, 2026-11-06); V1 1.19.5 is the newest V1 tag and is unchanged. Sources are the
tag-to-tag diff `v2.2.5...v2.2.6` of the V2 docs source (now `services/site/src/docs/content`; it moved from
`services/www` in this release, with 14 content pages changed besides the Console, SDK, and GUI-plugin build pages), the
V2 config schema source at `v2.2.6`, and the V2 `CHANGELOG.md` entry for 2.2.6. The 2.2.6 binary was **not** run, so
binary-dependent claims keep their earlier basis.

- `references/v2/mcp.md`: new `pool` option and a Shared connections section (docs and schema); pasting the browser
  redirect URL into the sign-in prompt when OpenCode runs on another machine (docs; release notes say the same).
- `references/v2/permissions.md`: new `websearch.use` policy action with provider-ID resources (docs, schema, release
  notes). The tools page dropped its sentence that the `opencode` Code Mode namespace utilities request no built-in
  permission action, so the worktree-permission note now says it rests on the 2.2.5 page and is unverified for 2.2.6.
- `references/v2/config-schema.md`: warming `interval: "auto"` (90% of `cache.ttl`), the `interval` shorter than
  `duration` rule, and the provider and model `settings.cache.warming` override (schema and release notes only); the five registry feature flags
  now resolve through `OPENCODE_FLAGS`, `experimental.<key>`, and `all_flags` (with the new `all_flags` key), and the new
  `codemode_vm` and `part_rows` keys are separate fields;
  background compaction details (starts 60k tokens before the threshold, waits for an unfinished summary, falls back past
  about 40% of the threshold); `websearch.use` in the `policies` row.
- `references/v2/cli.md`: `session.submit_scroll` (`bottom` or `keep`, also present in the published `cli.json`) and
  the `dialog.integration.copy` keybind (docs).
- `references/v2/plugins.md`: GUI plugins can add themes, code block rendering and actions, and native settings and menu
  components (release notes and the changed GUI build page; not exercised); verification basis 2.2.6.
- `sources.json`: schema source pins moved to `v2.2.6`, `config/flag.ts` added, `covers` text updated.
- Not changed: Desktop, site, Console, and SDK changes; `opencode run --archived` and `--worktree` (CLI flags, not
  configuration surface); other `run` and ACP fixes; Azure Messages support for Foundry Claude models (release notes
  only, no configuration surface to verify); V1 references (no newer V1 tag).

## 2026-11-01 — v2.4 (verified against V2 2.2.5 and V1 1.19.5)

Baselines: V2 2.0.29 → 2.2.5 (2.0.30, 2.0.31, 2.0.32, 2.1.0 to 2.1.4, 2.2.0 to 2.2.5; tags through `v2.2.5`, 2026-10-30);
V1 1.19.0 → 1.19.5 (tag `v1.19.5`, 2026-10-28). Sources are the tag-to-tag diff `v2.0.29...v2.2.5` of the V2 docs
source (`services/www/src/docs/content`, 63 pages changed), the V2 config schema source at `v2.2.5`, the V2
`CHANGELOG.md`, and the `v1.19.0...v1.19.5` diff and commit log (the V1 GitHub release notes were not reachable from
this run, so V1 claims rest on commits). Neither binary was run, so binary-dependent claims keep their 2.0.27 basis.

- `references/v2/permissions.md`: `external_directory` is allowed by default (the `ask` rule was removed from the base
  policy; V1 asked); `explore` and `build` defaults updated; the shell scanner is always on and
  `experimental.portable_shell_scanner` is deprecated; `execute` deny semantics; new actions
  `opencode_list_mcp_resources`, `opencode_read_mcp_resource`, `experimental_image_generate`. Policies: new
  `integration.connect`, `mcp.use`, `skill.use`, `plugin.use`; `integration.use` now covers integrations only (breaking
  change in 2.2.3, with the migration warning); policy precedence puts managed preferences and the system file above the
  Console workspace.
- `references/v2/config-schema.md`: `compaction.buffer` percentages and the new `"15%"` default; summaries cover the
  whole conversation; `agents.compaction.model`; `instructions` now loads (2.0.30); documented `{env:}`/`{file:}`
  substitution; new Experimental section (`todo`, `subagent_depth`, `background_compaction`, `image_generate`,
  `location_idle_timeout`, `schedules`, `artifacts`, `media_blob`); top-level `timezone`; skill discovery rules;
  `share` no longer functional; `OPENCODE_PASSWORD`, `OPENCODE_CLAUDE_PATH`, `OPENCODE_DISABLE_FREE_MODELS`; default
  server ports.
- `references/v2/mcp.md`: client registration order (pre-registered, CIMD, DCR), updated OAuth field semantics,
  resources and their permission actions, server instructions, input requests (elicitation), `mcp auth` without a name,
  `--env` and `--header` flags, global timeouts apply to config-file servers.
- `references/v2/providers.md`: ChatGPT sign-in context caps and the `openai-context-caps` plugin, the Claude Agent
  provider, model `type`, `releaseDate`, and `capabilities.reasoning`, compatibility `streamUsage` and `mediaInput`; the
  streamed-chunk timeout conflict between the 2.0.29 docs (five minutes) and the 2.2.5 docs (fifteen) is recorded.
- `references/v2/plugins.md`: configured local paths must be directories; desktop (GUI) plugins; OpenTUI 0.8; new
  session, instruction-entry, idle, and artifact plugin APIs (release notes only); 2.1.0 provider replay data renamed to
  `native`.
- `references/v2/agents.md`, `references/v2/migration.md`: agent files are read as one format; agent `request.body` is
  not sent so V1 `temperature`/`top_p`/`options` need a model variant; server authentication variables; `external_directory`
  and todo defaults.
- `references/v2/cli.md`: unknown `cli.json` settings and keybind IDs are now ignored (not rejected); `diff.toggle_fullscreen`
  and `location.reload` keybinds.
- V1 references (source and commits only): session sharing was discontinued in 1.19.1; `reasoning_options` on provider
  models in 1.19.3.
- `SKILL.md`, `sources.json`: instructions row, policy example, `{file:}` note, new source pages (Claude Agent, plugin
  server and GUI pages), `covers` text.
- Not changed: Desktop, GUI-plugin build details, SDK package, and TUI behavior; CLI command flags that are not config
  surface (`opencode run --session`, `stats --project`, `uninstall`); and V1 changes with no config surface (1.19.2
  keeps updates on 1.x; CI and Bun 1.4.4 changes).

## 2026-10-14 — v2.3 (verified against V2 2.0.29 and V1 1.19.0)

Baselines: V2 2.0.27 → 2.0.29 (108 commits; 11 docs pages changed); V1 1.19.0 is unchanged. Sources are
the tag-to-tag diff `v2.0.27...v2.0.29` of the V2 docs source and the config schema/core source, the V2
`CHANGELOG.md` (2.0.28 at the 2.0.29 tag, 2.0.29 on `dev`), and the published `cli.json` schema. The
2.0.29 binary was **not** run, so binary-dependent claims keep their 2.0.27 basis.

- `references/v2/permissions.md`: policies live under top-level `policies` (2.0.29); `experimental.policies`
  still works and merges in. The `permission` policy action in earlier versions of this skill is not a valid
  value in the 2.0.27 or 2.0.29 schema; the actions are `provider.use`, `tool.use`, and `integration.use`.
  Documented `integration.use` (`mcp:`, `skill:`, `plugin:` resources) and the full policy precedence
  table (Console, macOS managed preferences, system directory, global, project).
- `references/v2/config-schema.md`: system configuration directory (macOS, Linux, Windows) and macOS managed
  preferences with highest precedence; the "MDM managed settings are V1-only" note no longer applies to those
  two. Added the top-level `policies` row. Re-baselined unchanged docs claims to 2.0.29.
- `references/v2/providers.md`: new Compatibility section (provider-level `compatibility`, the full field list
  from the schema, `cacheFormat` for Claude models behind OpenAI-compatible proxies); new Request encoding
  section (`settings.encoding`); streamed-chunk timeout default is 15 minutes since 2.0.28 (the docs page still
  says five).
- `references/v2/cli.md`: top-level `highlights` boolean in `cli.json` (release highlights dialog, `/highlights`).
- `references/v2/plugins.md`: `ctx.credential.activate` and `ctx.permission.assert`.
- `references/v2/migration.md`: `enabled_providers` / `disabled_providers` map to `policies`; V1
  `options.setCacheKey` maps to `compatibility.supportsPromptCacheKey`; the V2 CLI source defines no
  `upgrade --major` option.
- `SKILL.md`: system/managed row in the file map and the `policies` quick edit.
- `sources.json`: `covers` text for the permissions, config, and providers references.
- Not changed: V1 references (no V1 release since 1.19.0), `references/v2/agents.md`, and `references/v2/mcp.md`
  (their docs pages are identical between 2.0.27 and 2.0.29).

## 2026-10-12 — v2.2 (verified against V2 2.0.27 and V1 1.19.0)

Baselines: V2 2.0.26 → 2.0.27; V1 1.19.0 is unchanged (no V1 release since 2026-10-11). V2 now
publishes release notes in the repository's `CHANGELOG.md`, so this update uses them together with a
tag-to-tag diff of the V2 docs source, the published `cli.json` schema, and the 2.0.27 binary. The
notes for 2.0.26 first appeared in that file after the 2.0.26 tag.

- `references/v2/permissions.md`: the tools page lists Code Mode worktree utilities
  (`worktree_create`, `worktree_list`, `worktree_remove`); `worktree_remove` requests `edit` with the
  worktree directory as its resource, and the other two request no built-in permission action.
- `references/v2/cli.md`: `session.verbosity` (`low` | `medium` | `high`) is in the published
  `cli.json` schema but not on the V2 settings page; `FORCE_HYPERLINK=1` forces OSC 8 hyperlinks when
  terminal detection does not enable them (2.0.26 release notes).
- `references/v2/providers.md`: `/connect` → Vertex offers Google Cloud credentials (gcloud auth or
  environment) since 2.0.26; ADC honors `CLOUDSDK_CONFIG` since 2.0.27.
- `references/v2/config-schema.md`: `opencode pair --remote` asks for confirmation the first time it
  enables remote access, and `--yes` accepts for non-interactive use; the remote URL is a persistent
  random subdomain and a new one is issued when remote access is turned off and on again.
- `references/v2/plugins.md`: Effect plugins declare `effect` as a `peerDependency`, now
  `^4.0.0` in the docs (was `>=4.0.0-rc.112`).
- Re-verified on 2.0.27: `{file:...}` substitution in agent `system` (`opencode debug config`),
  `opencode auth export` and `auth import` appear in `auth --help` but not in the V2 docs, `opencode
  upgrade --help` has no `--major`, and `permission.mode`, `plugins.install`, and
  `dialog.plugins.install` are still absent from the published `cli.json` schema.
- `sources.json`: added the V2 CLI `commands` and `web` pages, the Effect plugin page, and the V2
  `CHANGELOG.md`.
- Not changed: the V1 references, and the V2 agents and MCP references (their docs pages are identical
  between 2.0.26 and 2.0.27).

## 2026-10-11 — v2.1 (verified against V2 2.0.26 and V1 1.19.0)

Baselines: V2 2.0.16 → 2.0.26 and V1 1.18.29 → 1.19.0. V2 publishes no release notes, so V2
changes come from a tag-to-tag diff of the V2 docs source, the published `cli.json` schema, and the
2.0.26 binary. V1 changes come from the 1.19.0 release notes and a tag-to-tag diff of the V1 docs.

- V1 `references/config-schema.md`: `autoupdate` now only checks and notifies; updates are never
  installed automatically (`/update` or `opencode upgrade` installs). The published JSON schema
  description still says `true` auto-updates, and the note says so.
- `references/v2/cli.md`: `diffs.source` accepts `turn`; `prompt.queue` is `<leader>return` and
  `input.newline` also accepts `alt+return`; added `queued_prompt.undo`, `theme.switch`, and
  `terminal.toggle`; the `permission.mode`, `plugins.install`, and `dialog.plugins.install` keybind IDs
  are no longer in the docs or schema.
- `references/v2/config-schema.md`: compaction `buffer` defaults to 10% of the limit (the 2.0.16
  docs said `20000`); skill frontmatter gains `disable-model-invocation` and drops `slash` and
  `metadata.opencode/slash` from the docs; formatter `{}` preserves inherited settings while `true`
  resets them; `tinyfish` web search provider; `opencode service set disabled true`.
- `references/v2/providers.md`: provider-wide `headerTimeout`, `chunkTimeout`, and `timeout`
  (defaults and retry behavior); Azure deployment discovery and `resourceName` precedence;
  `opencode auth export` and `auth import` (in `--help`, not in the docs).
- `references/v2/migration.md`: V1 `autoupdate: true` maps to `update: "auto"`, which is more
  aggressive than V1 1.19.0; compaction `reserved` carries over only when set explicitly.
- `references/v2/plugins.md`: the V1 object entrypoint is supported in `1.18.29` and newer.
- `references/v2/migration.md`: noted that the V1 1.19.0 docs list `opencode upgrade --major`, which
  upgrades to OpenCode 2 and removes OpenCode 1.
- `{file:...}` substitution in agent `system` re-verified on 2.0.26 with `opencode debug config`.
- `sources.json`: added the V2 CLI index page, which documents the background service.

## 2026-09-24 — v2.0 (OpenCode V2 support)

- `SKILL.md`: rewritten with a format-selection step (read first; no file → V2; V1-shaped
  file stays V1), a V1/V2 detection signals table, and side-by-side file and task maps.
- New `references/v2/`: `config-schema.md`, `permissions.md` (ordered `permissions` rules),
  `agents.md`, `mcp.md` (`mcp.servers`, snake_case OAuth, split timeouts), `providers.md`,
  `cli.md` (`cli.json` and a `tui.json` → `cli.json` key map), `plugins.md` (new
  `Plugin.define` API), and `migration.md`.
- V1 references refreshed and labelled V1. Corrections: `server` settings nest under a
  `server` object; Anthropic Pro/Max login is no longer supported; formatters and LSP are
  off unless configured and use a `$FILE` placeholder; the `task` permission governs
  subagent launches; keybinds are disabled with `"none"` or `false`.
- `sources.json`: V2 doc URLs, the `v2/cli.json` schema, and additional V1 pages.
- `scripts/show-config.py`: JSONC parsing, `.opencode/opencode.json(c)` and `cli.json`
  support, and V1/V2/mixed format detection.
- `evals/evals.json`: existing cases pinned to V1; three V2 cases added (MCP OAuth,
  reviewer agent permissions, `cli.json` keybinds).

## 2026-04-26 — v1.0 (initial release)

- `SKILL.md`: Full task-to-reference map; common quick-edit snippets; `tool_output` quick
  edit added; deprecation callout for `autoshare` → `share`, `maxSteps` → `steps`,
  `tools` → `permission`.
- `references/providers.md`: Added GitLab Duo, Helicone, llama.cpp (distinct from LM Studio),
  and OpenRouter sections. Added comprehensive model fields reference table (family, status,
  modalities, reasoning, variants, timeout, interleaved). Added `whitelist`/`blacklist` model
  filtering section. Added `enterpriseUrl` provider option.
- `references/tui.md`: Added `leader` key documentation. Added `app_exit` action. Expanded
  keybind tables to cover all actions: input editing (`input_*`), terminal controls
  (`terminal_suspend`, `title_toggle`, `tips_toggle`), model/agent (`model_provider_list`,
  `variant_cycle`, `model_reverse`, `agent_reverse`), and UI (`plugin_manager`,
  `display_thinking`, `tool_details`). Added `plugin` and `plugin_enabled` fields to TUI
  options table. Added `[!TIP]` callout for Shift+Enter terminal configuration.
- `references/config-schema.md`: Added `enterprise` field to core fields table. Noted
  `autoshare` and `layout` as deprecated. Added `lsp` section with full field reference.
  Added `tool_output` section (max_lines, max_bytes). Updated `compaction` with `tail_turns`
  and `preserve_recent_tokens` fields. Expanded commands section with full template syntax
  table (`$ARGUMENTS`, `$1`/`$2`, shell injection with `` !`cmd` ``, `@file` includes).
  Expanded built-in formatters list (25 formatters including `oxfmt`, `uv`, `zig`, `gleam`,
  `ktlint`, `nixfmt`, and others).
- `references/agents.md`: Added `compaction`, `title`, and `summary` system agents to
  built-in agents table. Added `task` permission example with glob patterns and explanation.
- `evals/evals.json`: Created 4 eval cases covering MCP remote OAuth, GitLab Duo provider,
  custom read-only agent, and keybind configuration.
