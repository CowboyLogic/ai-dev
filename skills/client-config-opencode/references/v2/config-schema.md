# V2 Config Schema Reference

Native OpenCode V2 shape for `opencode.json(c)`. Sources: <https://opencode.ai/v2/docs/config/>,
<https://opencode.ai/v2/docs/migrate-v1/>, and the per-topic V2 pages linked below.

> [!IMPORTANT]
> The V2 docs tell you to use `"$schema": "https://opencode.ai/config.json"`, but that schema currently
> describes only the **V1** shape and sets `additionalProperties: false`. Editors that validate against it
> will flag native V2 keys (`permissions`, `agents`, `providers`, `commands`, `plugins`, `snapshots`, `media`,
> `update`, `warming`, `websearch`, `worktree`). OpenCode V2 itself accepts them. No separate V2 config schema
> URL was found (`https://opencode.ai/v2/config.json` returns 404). Keep the `$schema` line as documented and
> expect editor warnings on V2 keys.

## Table of Contents

- [Locations and precedence](#locations-and-precedence)
- [Top-level fields](#top-level-fields)
- [Fields V2 ignores](#fields-v2-ignores)
- [Commands](#commands)
- [Skills](#skills)
- [Formatters](#formatters)
- [Compaction](#compaction)
- [Media (image limits)](#media-image-limits)
- [Web search](#web-search)
- [Warming](#warming)
- [References](#references)
- [Worktrees](#worktrees)
- [Instructions](#instructions)
- [Experimental](#experimental)
- [Environment and service settings](#environment-and-service-settings)
- [Annotated example](#annotated-example)

---

## Locations and precedence

| Scope | Path |
|-------|------|
| System (managed, machine-wide) | macOS `/Library/Application Support/opencode`, Linux `/etc/opencode`, Windows `%ProgramData%\opencode` (resolved from the machine, `ProgramData` on the system drive, since 2.5.0, not from the launch environment) (`opencode.json(c)` plus `agents/`, `commands/`, `skills/`, `plugins/`) |
| macOS managed preferences (MDM) | `/Library/Managed Preferences/<user>/ai.opencode.managed.plist`, then `/Library/Managed Preferences/ai.opencode.managed.plist` (domain `ai.opencode.managed`; the user-specific profile replaces the machine-wide one) |
| Windows Group Policy / Intune | `Config` string value (the same JSON as `opencode.json`) of the `HKLM\SOFTWARE\Policies\opencode` registry key; administrators only; outranks `%ProgramData%\opencode` (2.6.0 release notes and 2.6.x docs; the binary was not run) |
| Global | `~/.config/opencode/opencode.json` or `opencode.jsonc` |
| Project (direct) | `<dir>/opencode.json(c)` |
| Project (`.opencode`) | `<dir>/.opencode/opencode.json(c)` |
| CLI client (not this file) | `~/.config/opencode/cli.json` — see [cli.md](cli.md) |

JSON and JSONC are both supported; JSONC allows comments and trailing commas.

OpenCode searches from the current directory **up to the filesystem root**. It merges direct
`opencode.json(c)` files from the farthest directory to the closest, **then** merges `.opencode/opencode.json(c)`
files in the same order. Every discovered `.opencode` config therefore overrides every direct config.
Use one form throughout a directory tree unless you need that behavior.

The system directory and macOS managed preferences have the **highest** precedence, so users and projects cannot
override the settings they set (managed preferences and, on Windows, the registry key override the system directory). Overriding a setting cannot stop
a user from adding providers, MCP servers, agents, or plugins; enforce those restrictions with
[`policies`](permissions.md#policies). This is the 2.0.29 docs behavior: the 2.0.28 release notes say the system
directory loaded at the *lowest* precedence, and the 2.0.29 notes give centrally managed configuration precedence
over local and user configuration. Behavior on 2.0.28 or earlier differs.

Settings merge; non-conflicting keys are preserved. Exceptions to "closest wins":

- `permissions` arrays **append** (lower-priority files first, agent rules last) — see [permissions.md](permissions.md).
- `plugins` arrays apply from lowest to highest precedence rather than replacing each other.
- `skills` arrays from every discovered config are combined.
- `policies` reverse precedence: broader config (Console, managed, system, global) wins over project config.
- A connected OpenCode Console workspace can set `model`, `default_agent`, `compaction`, `tool_output`, `media`, `warming`, and `agents`; they apply automatically, with remote `allow` and `request` rules stripped, and your user and project config still override them (release notes only: 2.6.0; not in the docs as of 2026-12-20).
- An MCP server with the same name in a higher-precedence file **replaces** the whole server object.
- `update` is read from the global config only; project-level values are ignored.

---

## Top-level fields

| Key | Type | Notes | Reference |
|-----|------|-------|-----------|
| `$schema` | string | `"https://opencode.ai/config.json"` (see note above) | — |
| `shell` | string | Shell for the terminal and shell tools | — |
| `model` | string or object | `provider/model`; root default does **not** retain a `#variant` | [providers.md](providers.md) |
| `default_agent` | string | Must exist, be visible, and be primary-capable; else falls back to `build`, then first visible primary agent | [agents.md](agents.md) |
| `update` | `"disable"` \| `"notify"` \| `"auto"` | Default `"notify"`. Global config only. `auto` does not restart a running server | — |
| `share` | `"manual"` \| `"auto"` \| `"disabled"` | Accepted by the schema, but the session-sharing backend and `/share` command were removed in 2.0.30 and the 2.2.5 docs drop the field | — |
| `identities` | object | Named company sign-ins (OpenID Connect: `issuer`, `client_id`, optional `client_secret`, `scope`, `token` `access` or `id`, `callback_port`, `redirect_uri`) or token commands (`command` array that prints a token or JSON with `token` and `expires_at`), which a provider or remote MCP server names in its `identity` to send the token as a bearer token. On by default since 2.6.0 (the `identities` flag is gone); documented on the enterprise page's "Company sign-in" (2.6.x). `/connect` and `/mcps` then offer only that identity's sign-in, one sign-in covers every provider and server that names it, and `{identity:<id>}` in a provider's or model's `headers` sends the token in another header instead. A `command` identity runs a program on the OpenCode machine without a shell; its token is kept until `expires_at`, or 5 minutes without one | — |
| `automations` | boolean | Default `true` since 2.4.0; `false` turns automations off. Automations run a prompt, a Code Mode script, or a fixed shell command (a shell action asks for approval once, when created) once, on an interval, on a cron schedule, or when a connected MCP server pushes an event; manage them with `/automation` or the `automation` tools. A failed run no longer pauses an automation (2.4.2). Release notes and schema only; the docs pages do not cover it | — |
| `timezone` | string | IANA time zone for automations and schedules (for example `America/Los_Angeles`); defaults to the server's zone. In the 2.2.5 config schema, not in the docs pages | — |
| `username` | string | Accepted but not displayed in conversations | — |
| `permissions` | array of `{action, resource, effect}` | Ordered, last match wins | [permissions.md](permissions.md) |
| `agents` | object | Agent definitions keyed by ID | [agents.md](agents.md) |
| `commands` | object | Slash commands keyed by name | [Commands](#commands) |
| `providers` | object | Providers and model overrides | [providers.md](providers.md) |
| `mcp` | object | `mcp.servers.<name>` plus `mcp.timeout` defaults | [mcp.md](mcp.md) |
| `plugins` | array | Package strings or `{package, options}` | [plugins.md](plugins.md) |
| `skills` | array of strings | Extra skill directories or HTTP catalog URLs | [Skills](#skills) |
| `snapshots` | boolean | Default `true` | — |
| `watcher` | object | `{ "ignore": ["dist/**"] }` | — |
| `formatter` | boolean or object | Disabled unless set | [Formatters](#formatters) |
| `media` | object | `media.image` resize limits | [Media](#media-image-limits) |
| `tool_output` | object | `max_lines`, `max_bytes` retained from a tool result (docs example: `2000`, `51200`) | — |
| `websearch` | object or `false` | `{ "provider": "exa" \| "firecrawl" \| "parallel" \| "tavily" \| "tinyfish" \| "claude-agent" \| "perplexity" \| "random" }` | [Web search](#web-search) |
| `compaction` | object | `auto`, `keep.tokens`, `buffer` (token count or percentage) | [Compaction](#compaction) |
| `warming` | boolean or object | Disabled by default | [Warming](#warming) |
| `references` | object | Named local dirs or Git repos | [References](#references) |
| `worktree` | object | `{ "directory": "../worktrees" }` | [Worktrees](#worktrees) |
| `instructions` | array | Files, globs, and HTTP(S) URLs loaded after `AGENTS.md` (2.0.30+) | [Instructions](#instructions) |
| `policies` | array | Ordered `{ action, resource, effect }` statements; actions `provider.use`, `tool.use`, `integration.connect`, `integration.use`, `mcp.use`, `skill.use`, `plugin.use`, `websearch.use`, `experimental.server.pair` (2.2.3+ for the four before `websearch.use`, 2.2.6+ for `websearch.use`, 2.4.6 for `experimental.server.pair`; `experimental.policies` is deprecated but still merges in) | [permissions.md](permissions.md#policies) |
| `experimental` | object | See [Experimental](#experimental) | [Experimental](#experimental) |

Fields that keep the V1 shape and need no migration: `shell`, `model`, `default_agent`, `watcher`, `formatter`,
`instructions`, `enterprise`, `tool_output`.

`lsp` is accepted and preserved, but V2 does **not** run language servers, expose LSP tools, or produce LSP
diagnostics. Point agents at lint/typecheck commands instead.

### Snapshots

```jsonc
{ "snapshots": false }
```

Snapshots require a Git repository and cover the session's active directory (tracked files plus non-ignored
untracked files up to 2 MiB each). Disabling them does not delete stored snapshots. `/undo` (`<leader>u`) stages a
rollback; `/redo` (`<leader>r`) cancels it.

---

## Fields V2 ignores

V2 accepts these V1 values, ignores them, and logs a warning:

| V1 field | V2 replacement |
|----------|----------------|
| `logLevel` | `OPENCODE_LOG_LEVEL` env var when starting OpenCode |
| `server` | V2 service settings (`opencode service set ...`) and `serve` flags |
| Top-level `subagent_depth` | `experimental.subagent_depth` |
| `compaction.tail_turns`, `compaction.prune` | `compaction.keep.tokens` |
| Agent `name` inside JSON config | Use the map key |
| An `enabled`-only MCP entry without `type` | Full V2 server entry |
| `experimental.batch_tool`, `openTelemetry`, `primary_tools`, `continue_loop_on_deny` | None |
| Provider `id`, `whitelist`, `blacklist` | `disabled: true` on models; policies for providers |
| Model `release_date`, `attachment`, `reasoning`, `temperature`, `experimental`, non-`deprecated` `status`, boolean `interleaved` | `capabilities`, `compatibility`, `disabled` |

V1 fields that V2 **normalizes silently** (still work, but have native V2 equivalents):
`enabled_providers` / `disabled_providers` (become `provider.use` policies), `experimental.policies` (merges into `policies`), `autoupdate` (becomes `update`),
`small_model` (becomes `agents.title.model`), `autoshare` (becomes `share`). See [migration.md](migration.md).

---

## Commands

Define under `commands` (plural) or as Markdown files. Each JSON command requires `template`.

```jsonc
{
  "commands": {
    "audit": {
      "template": "Audit $ARGUMENTS.",
      "description": "Audit a package",
      "agent": "general",
      "model": "anthropic/claude-sonnet-4-5#high",
      "subagent": true,
    },
  },
}
```

| Field | Required | Behavior |
|-------|----------|----------|
| `template` | JSON only | Prompt template (Markdown files use the body instead — never put `template` in frontmatter) |
| `description` | No | Shown in command lists |
| `agent` | No | Agent selected when the command runs (switches the current session to it) |
| `model` | No | `provider/model` or `provider/model#variant`; overrides every other model |
| `subagent` | No | `true` = background child session; `false` = current session; omitted = child only if the agent is `mode: subagent` |
| `subtask` | No | Deprecated alias for `subagent`; `subagent` wins if both are set |

Markdown locations: `~/.config/opencode/commands/<name>.md` and `.opencode/commands/<name>.md` (legacy `command/`
still discovered). Nested paths become names with `/` (`.opencode/commands/team/review.md` → `/team/review`).
Project sources override global; nearer project sources override ancestors; a custom command can replace a built-in.

Template syntax:

| Syntax | Behavior |
|--------|----------|
| `$ARGUMENTS` | Full argument string as entered |
| `$1`, `$2`, … | Positional args; quotes group words; the highest-numbered placeholder consumes the rest |
| (no placeholder) | Non-empty arguments are appended after a blank line |
| `` !`cmd` `` | Shell output inserted before submit (placeholders expand first — don't put untrusted args in shell blocks) |
| `@path` | **Not expanded** in stored templates in V2; attach files through the composer instead |

---

## Skills

```jsonc
{ "skills": ["./team-skills", "~/shared/opencode-skills", "/opt/company-skills", "https://example.com/opencode/skills/"] }
```

- Relative paths resolve from the **working directory**, not the config file.
- URLs are HTTP catalogs: `<base>/index.json` listing `{ "name", "version", "files" }`.
- Automatic discovery (no config needed): `~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills`,
  and project `.opencode/skills`, `.claude/skills`, `.agents/skills` from cwd up to the filesystem root (2.4.5 docs; earlier docs
  said the project root).
- A source holds root-level `*.md` files or `SKILL.md` files nested in grouping directories
  (`skills/git-release/SKILL.md`, `skills/teams/release/SKILL.md`). A directory containing `SKILL.md` is one skill and
  is not searched for more; hidden files and directories and `node_modules` are skipped; search stops six directories
  below the source root (2.2.5 docs). The **path** determines the skill ID (`git-release/SKILL.md` → `git-release`);
  frontmatter `name` is a display label only. In an HTTP catalog each downloaded skill directory becomes a source root
  named after the entry, so `git-release.md` and a root-level `SKILL.md` both get the ID `git-release`.
- `OPENCODE_DISABLE_CLAUDE_CODE` and `OPENCODE_DISABLE_CLAUDE_CODE_SKILLS` are honored when discovering `.claude`
  skills (release notes only: 2.0.30; the skills page does not mention them as of 2026-12-20). `OPENCODE_DISABLE_CLAUDE_CODE` also disables the `CLAUDE.md` fallback (see
  [Instructions](#instructions)).
- Frontmatter: `name`, `description` (required for the model to see it), `metadata.opencode/autoinvoke` (`false`
  hides the skill from the model's list), and `disable-model-invocation` (`true` has the same effect; if both are
  set, `opencode/autoinvoke` wins). The skill stays registered and can still be loaded explicitly by ID, or in a
  prompt as `@skill-id`. The `slash` and `metadata.opencode/slash` fields are no longer in the 2.0.29 docs.
- Precedence (low → high): built-ins, `.claude/skills`, `.agents/skills`, `~/.config/opencode/skills`, project
  `.opencode/skills`, explicit `skills` entries.
- MCP skills (2.6.0, on by default; the `mcp_skills` flag is gone): connected MCP servers that offer skills through the
  `io.modelcontextprotocol/skills` extension add them as `<server>:<skill>` (for example `team:deploy`). They load without a prompt, nothing is
  read from the server until a skill or one of its files is used, and every file is checked against the size and digest the
  server listed. To ask before each new version loads, add `{ "action": "skill", "resource": "*@sha256:*", "effect": "ask" }`
  after any broader `skill` allow: an MCP skill is checked as both its ID and `<id>@sha256:<hash>`, and **Allow always** saves that
  exact version for the project. Local and catalog skills have no version, so that rule does not match them. Rules under
  `agents.<id>.permissions` run after every top-level rule, including managed ones, so to block MCP skills use a managed policy
  `{ "action": "skill.use", "resource": "*:*", "effect": "deny" }` (`team:*` blocks one server's skills).
- Gate loading with the `skill` permission action (resource = skill ID).

---

## Formatters

Disabled unless a config file sets `formatter`. `true` enables every built-in whose requirements are met and resets
inherited formatter settings to the built-ins. An object also enables the built-ins; an empty object `{}`
**preserves** inherited formatter settings rather than resetting them. `false` disables all, including formatting
that a lower-priority config file enabled.

```jsonc
{
  "formatter": {
    "prettier": { "disabled": true },
    "deno-markdown": { "command": ["deno", "fmt", "$FILE"], "extensions": [".md"] },
  },
}
```

| Field | Type | Behavior |
|-------|------|----------|
| `disabled` | boolean | Removes the named formatter |
| `command` | string[] | Argument array (not a shell string); `$FILE` becomes the absolute file path; runs from the project directory |
| `environment` | object | Extra env vars |
| `extensions` | string[] | Final extension match, case-sensitive, leading dot required |

A custom formatter needs both `command` and `extensions`. When several match, OpenCode tries them in order
(built-ins first, then custom in object order) and stops after the first success.

Built-ins: `gofmt`, `mix`, `oxfmt`, `prettier`, `biome`, `zig`, `clang-format`, `ktlint`, `ruff`, `air`, `uv`,
`rubocop`, `standardrb`, `htmlbeautifier`, `dart`, `ocamlformat`, `terraform`, `latexindent`, `gleam`, `shfmt`,
`nixfmt`, `rustfmt`, `pint`, `ormolu`, `cljfmt`, `dfmt`.

---

## Compaction

```jsonc
{ "compaction": { "auto": true, "keep": { "tokens": 15000 } } }
```

| Field | Default | Behavior |
|-------|---------|----------|
| `auto` | `true` | Compact automatically near the context limit, and recover once when a provider rejects a request as too long; manual compaction always works |
| `keep.tokens` | `15000` | Approximate recent conversation kept beside the summary |
| `buffer` | `"15%"`, at least 16k (2.2.5 docs) | Share of the model's context window kept free; automatic compaction starts once the conversation reaches the rest |

`keep.tokens` accepts a non-negative integer. `buffer` (2.2.5) accepts a percentage string from `"1%"` to `"99%"`,
decimals included, or a token count. `"20%"` compacts at 80% full, which is about 102k tokens on a 128k window and
800k on a 1M window. A token count at least as large as the model's window is ignored and the default applies.
The 2.0.16 docs gave `buffer` a fixed default of `20000` and the 2.0.29 docs said 10% of the limit; the 2.2.5 docs say
`"15%"` with a 16k floor, so set it explicitly if you depend on a specific value.

The compaction window is the model's `limit.input` capped at its `limit.context`; a model with only one of the two uses that
one, and a model with neither has no automatic compaction (OpenCode compacts once when the provider rejects a request as
too long). Limit overrides replace one field at a time, so when the catalog sets both, raising only `limit.context` leaves the
window at the catalog's input limit: set `limit.input` too (2.4.5 docs).

Summaries cover the entire current conversation and keep the most recent `keep.tokens` beside the summary; sending the
full conversation lets the summary request reuse the normal request's prompt cache where the provider supports it
(2.1.0 notes, 2.2.5 docs). Set `agents.compaction.model` to write summaries with a different model than the session's.
`compaction.background` (default `true` since 2.3.2) prepares a summary in the background as a session nears its
threshold, so automatic compaction does not pause the session; summaries that are never used still cost tokens. It was
`experimental.background_compaction` (opt-in) from 2.1.4 to 2.3.0 and is no longer an experimental flag. The docs start
it 60k tokens before the threshold (on small windows, at most halfway between the first response after the last
compaction and the threshold) and let the session wait for an unfinished summary. It falls back to a normal summary if
the conversation since the held summary grew past about 40% of the threshold or the start of the conversation changed
(the 2.2.6 docs also listed a model or instructions change; the 2.3.2 docs do not). It is not used for native
compaction, and after a model switch or a break longer than the prompt cache lifetime it starts from the next response.
Set `compaction.background: false` to write the summary only when compaction is due.

Native provider compaction is opt-in per provider or model:
`providers.<id>.settings.compaction.type` = `"native"` or `"summary"` (model setting overrides provider). Native
compaction supports OpenAI Responses models, and its encrypted checkpoint only works with the same provider, model,
and endpoint. Compaction uses the session's model unless `agents.compaction.model` is set.

Request compaction on demand with `opencode api post /api/session/<session-id>/compact --data '{}'`.

---

## Media (image limits)

```jsonc
{ "media": { "image": { "auto_resize": true, "max_width": 2000, "max_height": 2000, "max_base64_bytes": 5242880 } } }
```

Applies to prompt attachments and images returned by `read`. `auto_resize: false` rejects oversized images.
Prompt attachments support UTF-8 text, directories, PNG, JPEG, GIF, WebP (PDF and other binaries are not sent to
the model); 20 MiB per item.

---

## Web search

```jsonc
{ "websearch": { "provider": "tavily" } }   // "exa" | "firecrawl" | "parallel" | "perplexity" | "tavily" | "tinyfish" | "claude-agent" | "random"
{ "websearch": false }                      // remove the tool
```

`claude-agent` (2.4.0 docs) runs Claude Code's WebSearch through a connected Claude Agent provider, so searches count toward the Claude
plan and need no search API key; every model can use it. It is never picked automatically, a Claude model (Haiku) runs each
search, and it uses the Claude Agent provider's connection settings and the account your chats used last.

Credentials: `/connect` or `EXA_API_KEY`, `FIRECRAWL_API_KEY`, `PARALLEL_API_KEY`, `PERPLEXITY_API_KEY`, `TAVILY_API_KEY`, and
`TINYFISH_API_KEY` (optional for TinyFish). `perplexity` (2.6.0 docs) is listed only while a Perplexity API key is connected through
`/connect` or `PERPLEXITY_API_KEY`; a key saved only under Perplexity Agent is not used; `random` can pick it and each successful search
bills to that key.
`random` retries a search with another available provider on a rate limit (HTTP 429, the provider waits for its `Retry-After`
or 60 seconds), a used-up quota or plan limit, or an error reported by the provider's search service (those two wait 15
minutes); a session keeps its provider until it fails over (2.4.5 docs; through 2.4.2 only HTTP 429 was documented).

---

## Warming

Keeps provider prompt caches warm with periodic transient requests. Off by default; costs real tokens.

```jsonc
{ "warming": true }   // warm just before each model's cache expires (2.3.0 docs), for up to 30 minutes
{ "warming": { "prompt": "Do not perform any work. Reply with exactly: OK", "interval": "5 minutes", "duration": "1 hour" } }
```

`interval` and `duration` are duration strings that must resolve to finite values greater than zero. Since 2.3.0 the
default `interval` is `"auto"` (it was `"4 minutes"` through 2.2.6): OpenCode warms at 90% of the model's `cache.ttl`
(a `"5m"` cache is warmed every 4.5 minutes), or every 4 minutes for a model with no `cache.ttl`. The default
`duration` is 30 minutes.

- An explicit `interval` as long as or longer than `duration` is rejected with a warning. An `"auto"` interval that long
  (for example a `"1h"` cache with the 30-minute default) is not warmed, because the cache outlives the window;
  OpenCode logs this once per session. Raise `duration` to warm it.
- Warming applies to top-level sessions only; subagent sessions are not warmed. Each interval counts from when the latest
  request or warming request was sent, not from when its response finished. A compaction resets both timers.
- No warming request is sent while a model request or compaction is running. If one is still running when the interval
  comes due, warming waits for it and then sends, unless that request's cache has already expired.
- A warming request that reads less from the cache than it writes (a miss) stops warming for that session until its next
  normal request. Providers that do not report cache usage never count as a miss.

```jsonc
{
  "warming": { "duration": "2 hours" },
  "providers": { "anthropic": { "settings": { "cache": { "ttl": "1h" } } } }
}
```

A provider or model overrides the top-level `warming` at `providers.<id>.settings.cache.warming` or
`providers.<id>.models.<model>.settings.cache.warming` (boolean, or `{ interval, duration }`; a model setting beats the
provider setting; fields left out come from the top-level `warming`, then the defaults; an invalid value logs a warning
and falls back to the top-level `warming`). It is a `cache` setting, not a `warming` field on the provider or model; a
key written elsewhere is ignored. The 2.3.0 docs show this form; the 2.2.6 docs did not (schema source only then).
`settings.cache.ttl` requests a cache lifetime; see [Providers](providers.md#cache-lifetime).

---

## References

```jsonc
{
  "references": {
    "docs": { "path": "../product-docs", "description": "Use for product behavior and terminology" },
    "effect": { "repository": "Effect-TS/effect", "branch": "main" },
    "shared": "~/work/shared",
  },
}
```

| Field | Local | Git | Notes |
|-------|-------|-----|-------|
| `path` | Required | — | Relative to the config file; absolute and `~/` allowed |
| `repository` | — | Required | `owner/repo`, Git URL, host/path, or SCP-style; no `file:` repos |
| `branch` | — | Optional | Defaults to the remote default branch |
| `description` | Optional | Optional | Only described references are advertised to agents |
| `hidden` | Optional | Optional | Hide from interactive selectors only |

Git checkouts live under `~/.local/share/opencode/repos/<host>/<path>` and refresh at most every 24 hours.
References grant no extra permissions — `external_directory` rules still apply. The V1 singular `reference` key is
deprecated; use `references`.

---

## Worktrees

```jsonc
{ "worktree": { "directory": "../worktrees" } }
```

Relative paths resolve against the project's canonical checkout; `~/` resolves to home. Without it, worktrees go
under the server data directory at `worktree/<first-six-project-ID-characters>`.

---

## Instructions

V2 loads `AGENTS.md` files (with the `CLAUDE.md` fallback below): `~/.config/opencode/AGENTS.md` plus every `AGENTS.md` from the workspace up to
home (stops at the project root for workspaces outside home). Nested `AGENTS.md` files load as the agent reads
those areas. Since 2.3.2, a directory without an `AGENTS.md` falls back to its `CLAUDE.md`, and without a global
`~/.config/opencode/AGENTS.md` V2 reads `~/.claude/CLAUDE.md`; a directory's `AGENTS.md` always wins over its
`CLAUDE.md`, so a symlink between the two loads once. Through 2.3.0 V2 did not read `CLAUDE.md` at all. Set
`OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` to skip every `CLAUDE.md`, or `OPENCODE_DISABLE_CLAUDE_CODE=1` to skip every
`CLAUDE.md` and the `.claude` skills; the server reads both when it starts, so for the background service persist them
with `opencode service set env` and run `opencode service restart` (2.3.2 docs and source).

The `instructions` array (2.0.30+; earlier releases accepted it without loading it) adds files, globs, or HTTP(S) URLs
that load **after** the discovered `AGENTS.md` files, in listed order; entries from every config document combine:

| Entry | Resolution |
|-------|------------|
| Relative path or glob | Searched in each directory from the workspace up to the project root |
| `~/` path | Resolved from the home directory |
| Absolute path | Used as written; the file name may be a glob |
| `http://` or `https://` | Fetched when config loads, with a five-second timeout |

Local files update like `AGENTS.md` when they change; new files matching a glob load on the next config change. Missing
files are skipped, and an unreachable URL is skipped or keeps its last fetched content.
`OPENCODE_DISABLE_PROJECT_CONFIG=1` skips project `AGENTS.md` discovery and resolves relative entries against the global
config directory.

---

## Environment and service settings

V2 runs a shared background server per user. Environment variables for model requests must reach **that server
process**:

```bash
opencode service set env ANTHROPIC_API_KEY sk-ant-...   # persist for the background service (restarts it)
opencode service unset env ANTHROPIC_API_KEY
opencode --standalone                                   # private server that uses the current shell env
```

To make private servers the default instead of starting the shared one, run `opencode service set disabled true`
(this stops the running service; undo with `opencode service unset disabled`). `--server` still reaches an explicit
server, `opencode service start` still starts the shared service, and `opencode pair` needs the shared service, so
it is unavailable while it is disabled.

Remote access: `opencode pair --remote` pairs through an OpenTunnel address and turns remote access on if it is off.
That exposes the server to the internet, so the first time it asks you to accept; without an interactive terminal it
fails unless you also pass `--yes`. Once accepted, later runs skip the prompt, even after
`opencode service set remote false`. The remote URL is a random subdomain that persists across restarts; turning
remote access off and on again issues a new one (release notes only: 2.0.26; not in the docs as of 2026-12-20). Both flags are in the V2 CLI docs (unchanged through 2.0.29)
and were in the 2.0.27 `opencode pair --help`.

| Variable | Purpose |
|----------|---------|
| `OPENCODE_LOG_LEVEL` | Log level (replaces V1 `logLevel`) |
| `OPENCODE_DB` | Override the SQLite database path |
| `OPENCODE_CLI_CONFIG_CONTENT` | Inline JSON merged over `cli.json` |
| `OPENCODE_DISABLE_PROJECT_CONFIG` | Skip project `AGENTS.md` discovery |
| `OPENCODE_PASSWORD` | Server HTTP Basic password (`OPENCODE_SERVER_PASSWORD` still works; `OPENCODE_SERVER_USERNAME` is no longer supported and the username is always `opencode`) |
| `OPENCODE_CLAUDE_PATH` | Override the Claude executable used by the Claude Agent provider |
| `HTTP_PROXY` / `HTTPS_PROXY` / `NO_PROXY` | Proxy. Since 2.4.5 the CLI adds `127.0.0.1`, `localhost`, and `::1` to `NO_PROXY` and `no_proxy` on startup; earlier docs required you to list them. Managed service variables apply to the server process only, so the CLI shell needs its own proxy variables |
| `NODE_EXTRA_CA_CERTS` | Extra CA bundle (PEM). Also the fix when antivirus "HTTPS scanning" or a corporate SSL-inspection proxy replaces server certificates and requests fail with `self signed certificate in certificate chain` (2.3.0 docs); the alternative is to exclude `opencode.ai`, `*.opencode.ai` and your provider's API host from scanning |

> [!NOTE]
> The V2 docs do not mention `OPENCODE_CONFIG`, `OPENCODE_CONFIG_CONTENT`, `OPENCODE_CONFIG_DIR`, or remote
> `.well-known/opencode` config. Treat those as V1-documented only; verify with `opencode debug config` before
> relying on them in V2. System-directory and macOS managed-preference settings are documented in V2 from 2.0.29
> (see [Locations and precedence](#locations-and-precedence)).

The shared server listens on localhost only. Its default port is 49374 on macOS, Linux, and WSL and 28894 on Windows
(2.1.3 notes and the 2.2.5 web docs; Windows reserves ports from 49152 up). `opencode service status` prints the current
address. `opencode debug heap-dump [--directory <dir>]` writes a heap snapshot of the running server (2.1.4).

Useful diagnostics: `opencode debug config` (list configuration sources), `opencode debug paths`,
`opencode reload` (reload configuration without restarting the server), `opencode service status`.

Variable substitution: the 2.2.5 config docs document both forms inside JSON strings. `{env:NAME}` is replaced with
the variable's value (empty string when unset). `{file:path}` is replaced with the file's contents; the path is
relative to the config file's directory, absolute, or starts with `~/`; a missing file becomes an empty string. Earlier
V2 docs showed only `{env:}`; `{file:}` was verified working on the 2.0.27 binary for an agent `system` value. The
2.2.5 binary was not run.

---

## Experimental

All keys live under `experimental` and may change or disappear in any release. Verified against the 2.6.6 config
schema (`packages/schema/src/config/experimental.ts` and `flag.ts`) and release notes. In 2.6.6 twenty-nine keys (`todo`,
`media_blob`, `session_asset`, `artifacts`, `console_watches`, `model_promotions`, `model_speeds`, `full_codemode`,
`codemode_wait`, `subagent_join`, `codemode_repl`, `codemode_shell_timeout`, `codemode_agents`, `machines`, `home_memory`,
`project_overlay`, `opencode_api`, `idle_compaction`, `compaction_jobs`, `sqlite_fts`, `portkey`, `bifrost`, `identity_status`,
`browser_stream_tunnel`, `rich_media`, `mcp_apps`, `no_project`, `sidebar_multi_select`, `env_secrets`) come from one
feature-flag registry (`flag.ts`): each is on in local and dev builds and off in releases, with two kinds of exception.
`todo`, `codemode_wait`, `env_secrets`, `model_speeds`, and `idle_compaction` are opt-in only: `all` and `all_flags` skip them and
they are off in every build until named. `opencode_api` is local-only: it stays off outside local and dev builds whatever the
environment or config say. `full_codemode`, `mcp_apps`, `env_secrets`, `sidebar_multi_select`, and `no_project` are reported to
clients at `GET /api/experimental/flag`. Between 2.5.1 and 2.6.6 `mcp_skills`, `litellm`, and `identities` left the registry
(MCP server skills, LiteLLM, Kong AI Gateway, and company sign-in shipped on by default in 2.6.0; a config that still sets
them is harmless but does nothing), and `session_asset`, `codemode_wait`, `subagent_join`, `codemode_shell_timeout`,
`idle_compaction`, `portkey`, `bifrost`, `identity_status`, `no_project`, and `sidebar_multi_select` joined. `model_speeds` is
still in the 2.6.6 registry (opt-in only) although the 2.4.6 release notes say the flag, `/speed`, and `/fast` were removed;
recorded as a conflict. Between 2.4.5 and 2.5.1 `google_ai_plan` left the registry (Google AI Ultra sign-in is documented as a
shipped provider since 2.6.0). Between 2.4.2 and 2.4.5 `recommended_api` left
the registry (each model's recommended API from models.dev is the default; release notes only: 2.4.4; not in the docs as of 2026-12-20), `opencode_api` stopped
being opt-in only (its calls are checked as the equivalent `opencode api` shell command). Between 2.3.2 and 2.4.2
`automations` (now the top-level `automations` setting, default on), `mcp_events` (shipped), and `video_generate` (now an
object setting below) left the registry, `schedules` stopped being an alias, and `full_codemode` stopped being opt-in
only. The resolver (`packages/core/src/flag/resolve.ts`) checks, in order,
`OPENCODE_FLAGS` (`key`, `-key`, then `all`), then `experimental.<key>`, then `experimental.all_flags: true`, then the
build default. An explicit `experimental.<key>` setting beats `experimental.all_flags`, but `OPENCODE_FLAGS=all` beats
config: to opt one flag out of an environment-wide `all`, use `OPENCODE_FLAGS=all,-media_blob`. `all_flags: false` falls
through and is not a kill switch. `part_rows` is a separate `experimental.ts` field, not a registry flag. `codemode_vm`
and `portable_shell_scanner` are deprecated and ignored. Read from the schema, core source, and release notes; the flag
behavior was not run. `shell_timeout_background` (2.3.0 release notes) is absent from the 2.3.2 to 2.6.6 schema,
registry, and code, and the 2.4.2 automations schema says a shell command past its timeout "never moves to the
background"; treat the flag as removed.

| Key | Type / default | Effect |
|-----|----------------|--------|
| `todo` | boolean, `false` | Gives agents the `todowrite` tool (2.1.0; todos are off by default in V2). Opt-in only since 2.4.2 |
| `subagent_depth` | integer, `2` | How deeply subagents can start their own subagents. The default rose from `1` to `2` in 2.6.0, so a subagent can start its own subagents but those cannot start more; the built-in `general` subagent can start subagents up to the limit, `explore` cannot (2.6.0 release notes and docs) |
| `session_tools` | boolean | Deprecated and ignored since 2.6.0: `opencode.session.create` and `opencode.session.prompt` are always available in local sessions |
| `codemode_vm` | boolean | Deprecated and ignored since 2.3.0; Code Mode always runs on the VM |
| `part_rows` | boolean, `true` | Writes each assistant part as its own `session_part` row instead of rewriting the whole message on every event. On by default since 2.4.0; `false` restores whole-message writes |
| `console_watches` | boolean, `false` | Watches Slack threads, GitHub pull requests, issues, commits and Actions runs, and the workspace's MCP servers' events through OpenCode Console, and wakes sessions when they change (schema description only) |
| `all_flags` | boolean | Turns the registry flags on regardless of build channel, except opt-in-only flags, like `OPENCODE_FLAGS=all` but below explicit `experimental.<key>` settings (2.2.6) |
| `image_generate` | boolean or `{ model }` | Default model for `generate_image` (called `experimental_image_generate` through 2.3.2) as `providerID/modelID[#variant]`; the tool appears while a connected provider has an image model |
| `video_generate` | boolean or `{ model, duration }` | Default model for `generate_video` as `providerID/modelID[#variant]`, and `duration` (positive integer seconds, 2.6.0) as the default clip length, sent only when that model is used and the agent sets no length; the tool appears while a connected provider has a video model, runs in the background, survives a restart, and saves the files into the workspace (2.4.0 release notes and schema; the docs do not cover it) |
| `location_idle_timeout` | duration string or `false`, `"60 minutes"` | How long a project location can be idle before its services unload; running sessions and background jobs keep it loaded; project config can override global |
| `machine_relays` | array of URLs or `false` | Iroh relay server URLs (`http://` or `https://`) for machine connections; omit for n0's public relays, `false` or `[]` for direct UDP only; takes effect on server restart (2.5.0 schema description only) |
| `artifacts` | boolean, `false` | Opt-in `artifact_create`/`artifact_read`/`artifact_update`/`artifact_delete` with a local static-file provider (2.2.4). Release-notes and schema only |
| `media_blob` | boolean, `false` | Stores new session media once in a deduplicated blob table (2.2.0); stored blobs such as generated videos are deleted a week after they were written (2.4.0). Schema and release notes only; not in the docs as of 2026-12-20 |
| `model_promotions` | boolean, `false` | Sends a model's promotion from models.dev (free, or a share off its price until a day) so the model picker can show the offer (2.5.0 schema description only) |
| `model_speeds` | boolean, `false` | Offers a model's service tiers (`fast`, `flex`, …) as remembered speeds of one model, with a speed selector and `/speed` and `/fast` commands, instead of one picker entry per tier such as `gpt-5.5-fast` (2.4.1 release notes and schema; the TUI keybinds `speed.list` and `speed.cycle` are in the 2.4.2 docs); opt-in only in 2.5.1, and the 2.4.6 release notes say it was removed, which the 2.5.1 schema contradicts) |
| `full_codemode` | boolean, `false` | Enables the full Code Mode work in progress, including `tools.opencode.session.interrupt` (release notes only: 2.4.0; not in the docs as of 2026-12-20). No longer opt-in only |
| `codemode_agents` | boolean, `false` | Lets Code Mode scripts start subagents with `agent()` and make single model calls with `llm()`, each optionally returning a value checked against a JSON Schema (2.4.3 release notes and 2.4.5 schema description only) |
| `codemode_repl` | boolean, `false` | Keeps Code Mode top-level declarations alive across `execute` calls within a session, persisted to SQLite with lazy unloading of cold bindings; requires `full_codemode` (2.5.1 schema description only) |
| `machines` | boolean, `false` | Lets a tool path name a machine, as in `gpu:/work/train.py` (2.4.2 schema description only) |
| `home_memory` | boolean, `false` | Gives sessions a shared global `memory/`, `docs/`, and `scripts/` workspace the agent can use freely, tidied by a daily maintenance session that reads recent conversations across projects (2.4.5 schema description only; 2.4.2 limited it to sessions in the home folder) |
| `project_overlay` | boolean, `false` | Loads a personal config directory per project from `~/.config/opencode/project/<project-id>/`, read like an extra `.opencode` directory that ranks above the repository's own (2.4.2 schema description only) |
| `opencode_api` | boolean | Lets Code Mode scripts call the OpenCode HTTP API in-process as `fetch("opencode:///api/...")`, with calls checked as the equivalent `opencode api` shell command (2.4.5 schema; 2.4.2 said no permission checks and opt-in only). Local and dev builds only |
| `compaction_jobs` | boolean, `false` | Lists a session's subagents and running background jobs in its compaction checkpoints (2.4.2 schema description only) |
| `sqlite_fts` | boolean, `false` | Builds an SQLite full-text index of session titles and messages and enables the `opencode.session.search` and `opencode.session.read` tools (2.4.2 schema description only) |
| `rich_media` | boolean, `false` | TUI: shows videos inline, in a fullscreen viewer and in picture-in-picture, and attaches videos to prompts (2.5.0 schema description only) |
| `mcp_apps` | boolean, `false` | Desktop: shows MCP Apps (`io.modelcontextprotocol/ui`), the interactive view a server attaches to a tool, in a sandboxed frame that can call that server's tools with the session's permissions (2.5.0 schema description only) |
| `env_secrets` | boolean | Stores write-only environment secrets, injects them into shell commands, and scrubs them from tool output; opt-in only (2.5.0 schema description only) |
| `session_asset` | boolean, `false` | Lists the images, videos, audio, and documents a session shows at `GET /api/experimental/session/:sessionID/asset` from a server-side index (2.6.0 schema description only) |
| `codemode_wait` | boolean, `false` | Offers the `wait` tool for background jobs; requires full Code Mode and explicit opt-in on every channel; opt-in only (2.6.0 schema description only) |
| `subagent_join` | boolean, `false` | Lets subagent work join before it reports: mark a shell persistent to keep it running after its session reports, and stop offering the `wait` tool (2.6.0 schema description only) |
| `codemode_shell_timeout` | boolean, `false` | Gives the Code Mode shell tool a `timeout` (default 10 minutes, max 2 hours) that stops the command and returns its output so far with `timedOut: true` (2.6.0 schema description only) |
| `idle_compaction` | boolean, `false` | Prepares a summary for idle sessions with at least 200k input tokens before the prompt cache expires and uses it on a cold resume; opt-in only, off in every build by default (2.6.0 schema description only) |
| `portkey` | boolean, `false` | Offers Portkey in `/connect` and loads the models a Portkey API key can use from its Model Catalog; see [providers.md](providers.md#portkey-and-bifrost-gateways) (2.6.0 docs; experimental) |
| `bifrost` | boolean, `false` | Offers Bifrost in `/connect` and loads the models a virtual key can use from the gateway; see [providers.md](providers.md#portkey-and-bifrost-gateways) (2.6.0 docs; experimental) |
| `identity_status` | boolean, `false` | Reports a provider that signs in through an OpenID Connect identity as needing a sign-in while nobody is signed in to it, so `/connect` and the desktop app ask for one (2.6.0 schema description only) |
| `no_project` | boolean, `false` | Desktop: starts sessions without choosing a project, each in its own persistent working directory (2.6.0 schema description only) |
| `sidebar_multi_select` | boolean, `false` | Desktop and web sidebar: select several sessions or tabs with shift-click and cmd/ctrl-click and act on them together (2.6.0 schema description only) |
| `browser_stream_tunnel` | boolean, `false` | Streams remote desktop browser TCP traffic over one prewarmed WebSocket per browser attachment instead of per-chunk RPC (2.4.5 schema description only) |
| `policies` | array | Deprecated; use top-level `policies` |
| `portable_shell_scanner` | boolean | Deprecated; the scanner is always on |

`OPENCODE_DISABLE_FREE_MODELS=1` (or `true`) on the server process hides zero-input-price `opencode` and `opencode-go`
models from catalogs and defaults (2.1.2); selecting one then fails with `Model unavailable`. For the shared background
server use `opencode service set env OPENCODE_DISABLE_FREE_MODELS 1`.

---

## Annotated example

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "model": "anthropic/claude-sonnet-4-5",
  "default_agent": "build",
  "update": "notify",
  "snapshots": true,
  "formatter": true,

  "permissions": [
    { "action": "shell", "resource": "*", "effect": "ask" },
    { "action": "shell", "resource": "git status *", "effect": "allow" },
    { "action": "shell", "resource": "git push *", "effect": "deny" },
  ],

  "agents": {
    "title": { "model": "anthropic/claude-haiku-4-5" },
    "reviewer": {
      "description": "Review changes without editing files",
      "mode": "subagent",
      "system": "Focus on correctness, security, and missing tests.",
      "permissions": [{ "action": "edit", "resource": "*", "effect": "deny" }],
    },
  },

  "mcp": {
    "servers": {
      "context7": { "type": "remote", "url": "https://mcp.context7.com/mcp" },
    },
  },

  "commands": {
    "review": { "description": "Review the current changes", "template": "Review the current diff for correctness and missing tests." },
  },

  "skills": ["./team-skills"],
  "plugins": ["opencode-example-plugin"],

  "policies": [{ "action": "provider.use", "resource": "openai", "effect": "deny" }],
}
```
