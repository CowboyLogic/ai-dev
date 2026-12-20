# Hooks Reference

Upstream: `https://code.claude.com/docs/en/hooks.md`.

## Structure in settings.json

```json
{
  "hooks": {
    "EventName": [
      {
        "matcher": "MatcherValue",
        "hooks": [
          {
            "type": "command",
            "command": "path/to/script.sh",
            "timeout": 60
          }
        ]
      }
    ]
  },
  "disableAllHooks": false,
  "allowedHttpHookUrls": ["https://hooks.example.com/*"],
  "httpHookAllowedEnvVars": ["MY_TOKEN"]
}
```

**Hook locations**: `~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`, managed settings, plugin `hooks/hooks.json`, skill frontmatter (rest of the session once invoked), and subagent frontmatter (while that subagent runs). Hook entries **merge** across levels; an identical handler defined in several settings files runs once. All matching hooks run in parallel. Settings-file hooks also fire for tool calls inside subagents (input carries `agent_id`/`agent_type`).

Hooks can also be defined in **skill or agent YAML frontmatter**:

```yaml
---
name: secure-operations
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/security-check.sh"
---
```

A `UserPromptSubmit` hook in a skill's own frontmatter first runs on the prompt *after* the one that invokes the skill (changelog only, v2.1.299). From v2.1.304 the skills of one source (a project, your personal skills folder, or one plugin) can register at most 1,024 hooks and 16,384 matcher characters per session, a matcher with several hooks counting once per hook; search `claude --debug` output for `registers none of its hooks` to find the skill that went over.

---

## Hook events (lifecycle order)

| Event | When it fires | Matcher values | Can block? |
| ------- | --------------- | ---------------- | ------------ |
| `SessionStart` | Session begins/resumes | `startup`, `resume`, `clear`, `compact`, `fork` | No |
| `Setup` | Only with `--init-only`, or `--init`/`--maintenance` + `-p` (NOT normal startup) | `init`, `maintenance` | No |
| `InstructionsLoaded` | CLAUDE.md/.claude/rules loaded (changelog only, v2.1.346: also when Claude reads an `AGENTS.md` directly) | `session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact` | No |
| `UserPromptSubmit` | Before Claude processes user input; input adds `attachments` (v2.1.348+) | none | Yes |
| `UserPromptExpansion` | Before a slash command expands into a prompt | command name | Yes |
| `PreSkillShellCommand` | Before a skill's injected shell command (`` !`cmd` `` or a ` ```! ` block) runs; `PreToolUse` does not fire for these (v2.1.332+) | tool that runs it: `Bash`, `PowerShell` | Yes (block only) |
| `MessageDisplay` | While an assistant message streams to screen (display-only, transcript/Claude keep original text) | none | No |
| `PreToolUse` | Before tool execution | Tool name: `Bash`, `Edit`, `Write`, `Read`, `Glob`, `Grep`, `Agent`, `WebFetch`, `WebSearch`, `AskUserQuestion`, `ExitPlanMode`, MCP tools | Yes |
| `PermissionRequest` | When a tool call needs a permission decision | Tool name | Yes, via `decision.behavior` only (exit 2 is NOT honored) |
| `PostToolUse` | After tool succeeds | Tool name | No (feedback only) |
| `PostToolUseFailure` | After tool fails | Tool name | No (feedback only) |
| `PostToolBatch` | After a batch of tool calls, before next model call | none | Yes (stop loop) |
| `PermissionDenied` | Auto mode denied a tool call | Tool name | No (can signal retry) |
| `Notification` | Notification sent | `permission_prompt`, `idle_prompt` (terminal or background sessions), `auth_success`, `elicitation_dialog`, `elicitation_url_dialog`, `elicitation_complete`, `elicitation_response`, `agent_needs_input`, `agent_completed`, `quota_auto_resume_fired`, `quota_auto_resume_stale`, `quota_auto_resume_disabled` | No |
| `SubagentStart` | Subagent spawned | Agent type name | No |
| `SubagentStop` | Subagent finished | Agent type name | Yes |
| `TeammateIdle` | Agent-team teammate about to go idle | none | Yes |
| `TaskCreated` | Task created via TaskCreate | none | Yes (rolls back creation) |
| `TaskCompleted` | Task marked complete | none | Yes |
| `Stop` | Claude finishes responding | none | Yes |
| `Interrupt` | An interrupt (such as `Esc`) ends the main conversation's turn (v2.1.335+) | interrupt source: `user`, `session`, `system` | No (output and exit code ignored, except `terminalSequence`) |
| `StopFailure` | Turn ends due to API error | `rate_limit`, `overloaded`, `authentication_failed`, `oauth_org_not_allowed`, `account_on_hold`, `billing_error`, `invalid_request`, `model_not_found`, `server_error`, `max_output_tokens`, `cloud_credential_error` (v2.1.267+), `unknown` | No |
| `PreCompact` | Before context compaction | `manual` (`/compact`), `auto` (reaching the auto-compact window, and idle compaction) | Yes |
| `PostCompact` | After compaction | `manual` (`/compact`), `auto` (reaching the auto-compact window, and idle compaction) | No |
| `PreModelSwitch` | Before a user/client-requested model switch (`/model`, picker, `/config`, fast mode, SDK `set_model`); not for automatic fallback (v2.1.251+) | Canonical target model name (`claude-opus-5`, `.*opus.*`) | Yes |
| `PostModelSwitch` | After the session's model changes, including automatic changes | Canonical target model name | No |
| `ConfigChange` | Config file changed during session (`skills`: a Markdown file in your user or project `.claude/skills/`, `.claude/commands/` or `.claude/agents/` changes) | `user_settings`, `project_settings`, `local_settings`, `policy_settings`, `skills` | Yes (except `policy_settings`) |
| `CwdChanged` | Working directory changed (e.g. after `cd`) | none | No |
| `DirectoryAdded` | Working dir added mid-session via `/add-dir` or SDK `register_repo_root` (not `--add-dir` at startup); runs in background | `slash_command`, `register_repo_root` | No |
| `FileChanged` | Watched file changed on disk | Literal filename(s): `.envrc\|.env` | No |
| `WorktreeCreate` | Worktree being created (hook must return the path) | none | Yes (any non-zero aborts) |
| `WorktreeRemove` | Worktree being removed | none | Yes (non-zero fails removal if the dir still exists) |
| `SessionEnd` | Session terminates | `clear`, `resume`, `logout`, `prompt_input_exit`, `other` (`bypass_permissions_disabled` removed in v2.1.234) | No |
| `Elicitation` | MCP server requests user input (form or URL dialog) | MCP server name | Yes |
| `ElicitationResult` | After user responds to an elicitation | MCP server name | Yes (can override response) |

`Notification` `permission_prompt` fires once you haven't typed for about six seconds. In sessions that send permission requests to the Agent SDK's `canUseTool` callback (Claude Desktop and the VS Code extension host Claude Code this way) it fires about six seconds after the request whether or not you type, does not fire if a `PermissionRequest` hook or you answer sooner, and `CLAUDE_CODE_DISABLE_PERMISSION_PROMPT_NOTIFY_HOOKS=1` turns it off there. Before v2.1.233 it did not fire in those sessions.

**`Interrupt`** (v2.1.335+; documented from the 2026-12-13 refresh): runs when an interrupt ends Claude's turn in the main conversation. Input adds `source` (`user`: a person, or an unattributed request such as an Agent SDK `interrupt()`; `session`: Claude in another session; `system`: a hook, plugin, permission check or service, such as a `PermissionRequest` hook that sets `interrupt` to `true`), `reason` (`stop`, `permission_denied`, `rewind`, `other`) and optional `via` (`terminal`, `client`). Set `matcher` to a `source` value to filter. Output and exit code are ignored apart from `terminalSequence`; `async` and `asyncRewake` are ignored. The hook doesn't run while Claude Code is exiting or when `Ctrl+Enter` sends queued messages. Example:

```json
{ "hooks": { "Interrupt": [ { "matcher": "user", "hooks": [
  { "type": "command", "command": "jq -c '{source, reason}' >> ~/claude-interrupts.log" } ] } ] } }
```

**`UserPromptSubmit` input** (v2.1.348+): an `attachments` array lists images and documents sent with the prompt, each with `type` (`image` or `document`), optional `media_type` and a saved image's `file_path`; files referenced by path, such as with `@`, aren't listed. In the VS Code extension `prompt` can include the open file's path or selected text before a typed command, so a check on the start of the prompt can miss it.

**Plan sidebar** (v2.1.346+): when `/plan` opens a sidebar, Claude carries out the plan without calling `ExitPlanMode`, and a hook in a settings file or plugin `hooks/hooks.json` whose `matcher` contains `ExitPlanMode` at session start makes `/plan` enter plan mode instead.

**`PermissionRequest` handlers**: `command`, `http`, `mcp_tool` and `prompt` hooks; an `agent` hook is skipped.

**`${CLAUDE_PROJECT_DIR}` after `/cd`** (v2.1.345+): it stays the directory the session started in, except that command hooks defined only in the new directory's settings get that directory.

**Hook approvals in auto mode** (v2.1.345+): an `"allow"` from a `PreToolUse` or `PermissionRequest` hook defined in a skill, command or subagent is ignored in auto mode; such hooks can still deny, and `allow` with `updatedInput` still works for `AskUserQuestion` and `ExitPlanMode`. Move a trusted hook to a settings file to lift the limit (it then runs on matching calls whether or not its skill, command or subagent is active, and an allowed call can skip the classifier).

**`http` hooks and the sandbox**: with the Bash sandbox on, add the hook URL's host to `sandbox.network.allowedDomains`.

**Hooks that add a secret** (permission-modes docs): from February 16, 2027 an action may not run in auto mode if a hook adds a secret to it, such as in a flag, header or URL; put the secret in a variable at the start of a Bash command instead (`GH_TOKEN=<token> gh pr list`), or use another permission mode.

Changelog only: v2.1.353 lets `SubagentStop` hooks block a subagent that reports through `SubagentHandback` (up to `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` times; `last_assistant_message` holds the report) and changed `mcp_tool` hooks to block the guarded action in some cases when their server's connection or session is lost (set `"onFailure": "continue"` to let it go ahead); v2.1.348 prints a stderr warning when `claude -p` continues although a managed hook couldn't run, timed out or returned invalid JSON; v2.1.349 and v2.1.352 changed `PostToolUse` hooks to see an empty success for a command that moves to the background after a sleep, so `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` avoids it but turns off all background tasks.

---

## Matcher patterns

| Pattern | Behavior |
| --------- | ---------- |
| `"*"`, `""`, or omitted | Match all |
| Letters/digits/`_`/`-`/spaces/`,`/`\|` | Exact string or list, separated by `\|` or `,`: `Edit\|Write`, `Edit, Write` |
| Contains other chars | JavaScript regex (unanchored): `^Notebook`, `mcp__memory__.*` |

Hyphenated exact names (e.g. `code-reviewer`) require v2.1.195+ — earlier versions fall through to the regex path (a hyphenated name then also matches as a substring, e.g. `senior-code-reviewer`). `FileChanged` and `StopFailure` use a narrower exact-match set (letters/digits/`_`/`|` only, no hyphen/space/comma) — only `|` separates alternatives there.

`UserPromptSubmit`, `PostToolBatch`, `Stop`, `TeammateIdle`, `TaskCreated`, `TaskCompleted`, `WorktreeCreate`, `WorktreeRemove`, `MessageDisplay`, and `CwdChanged` do not support matchers and fire on every occurrence; a `matcher` on them is silently ignored.

**MCP tool matchers need `.*`**: `mcp__memory` is an exact string and matches no tool — write `mcp__memory__.*`. Plugin-bundled servers use `mcp__plugin_<plugin-name>_<server-name>__<tool>`. Regex matchers are unanchored (`Edit.*` also matches `NotebookEdit`; use `^Edit$`).

---

## Hook handler types

**Common fields** (all handler types): `type` (required), `if`, `timeout` (seconds; defaults 600 for `command`/`http`/`mcp_tool`, 30 for `prompt`, 60 for `agent`; lowered to 30 on `UserPromptSubmit`/`Interrupt`/`PreModelSwitch`/`PostModelSwitch` and 10 on `MessageDisplay`; `SessionEnd` hooks share a 1.5 s budget, see [SessionEnd time budget](#sessionend-time-budget)), `statusMessage` (custom spinner text), `once` (remove after first successful run — honored only in skill frontmatter).

The `if` field provides a second-level filter **without spawning the process unless it matches**:

```json
{
  "type": "command",
  "if": "Bash(rm *)",
  "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-rm.sh"
}
```

The `if` field holds exactly one permission rule (no `&&`/`||`/lists) and is only evaluated on tool events (`PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest`, `PermissionDenied`, `PreSkillShellCommand`). On other events a handler with `if` never runs. Changelog only (v2.1.314): an `if` such as `Monitor(tail *)` matches the Monitor tool's shell commands the way `Bash(tail *)` matches Bash's.

### `command` (most common)

```json
{
  "type": "command",
  "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/script.sh",
  "if": "Bash(git *)",
  "async": false,
  "asyncRewake": false,
  "shell": "bash",
  "onFailure": "continue",
  "timeout": 600
}
```

- `async: true` — run in background, don't block
- `asyncRewake: true` — run in background, wake Claude on exit code 2
- `shell` — `"bash"` (default; `"powershell"` on Windows without Git Bash) or `"powershell"`; ignored when `args` is set
- `args` — **exec form**: when present, `command` is spawned directly as an executable with `args` as argv (no shell, no quoting issues). Omit `args` for shell form (pipes, `&&`, globs)
- `onFailure` — `"continue"` or `"block"`. Unset behaves like `"continue"` on most events, with exceptions; see [Block the action when a hook fails](#block-the-action-when-a-hook-fails) (v2.1.295+ for `command` and `http`; v2.1.328+ for `mcp_tool`)

```json
{ "type": "command", "command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/format.js", "--fix"] }
```

**Env vars available in scripts:**

- `$CLAUDE_PROJECT_DIR` — project root
- `${CLAUDE_PLUGIN_ROOT}` — plugin install dir
- `${CLAUDE_PLUGIN_DATA}` — plugin data dir
- `$CLAUDE_ENV_FILE` — only for `SessionStart`, `Setup`, `CwdChanged`, `FileChanged`; append `export` lines to persist env vars into later Bash commands. PowerShell commands receive the variables too from v2.1.296, but PowerShell never runs the file: Claude Code copies the assignments across only when every line is a blank line, a `#` comment, or a plain `export NAME=value` / `declare -x NAME=value` / `NAME=value` with a simple quoted-or-unquoted value
- `$CLAUDE_CODE_REMOTE` — `"true"` in remote web environments
- `$CLAUDE_EFFORT` — the effort level in effect (same value as the `effort.level` input field)

A hook process inherits Claude Code's environment, minus the `OTEL_*` exporter variables, `CLAUDE_CODE_OAUTH_TOKEN` (which some official Anthropic plugins' hooks can get as `ANTHROPIC_AUTH_TOKEN`), and, for most hooks, the variables `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` strips when it is set; a HIPAA-configured session also removes Anthropic credentials. A script reads `CLAUDE_PROJECT_DIR` in either command form; a plugin's hook scripts can also read `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`.

### `http`

```json
{
  "type": "http",
  "url": "http://localhost:8080/hooks/pre-tool-use",
  "headers": { "Authorization": "Bearer $MY_TOKEN" },
  "allowedEnvVars": ["MY_TOKEN"],
  "onFailure": "block",
  "timeout": 30
}
```

`onFailure` is optional; unset, an HTTP failure is non-blocking. An HTTP failure is a connection error, a non-2xx status, or a 2xx body that is neither empty nor a JSON object.

### `mcp_tool` (call a tool on a connected MCP server)

```json
{
  "type": "mcp_tool",
  "server": "my_server",
  "tool": "security_scan",
  "input": { "file_path": "${tool_input.file_path}" },
  "timeout": 30
}
```

- `server` — name of an already-connected MCP server (plugin servers: `plugin:<plugin-name>:<server-name>`); never triggers OAuth/connection. Skipped on `Setup` and on the launch-time `SessionStart`
- `tool` — name of the tool to call
- `input` — arguments; string values support `${path}` substitution from hook JSON input
- A failure (server not connected, or the tool returns `isError: true`) is non-blocking on most events, so the action goes ahead; set `"onFailure": "block"` (v2.1.328+) to block it. Changelog only (v2.1.353): with `onFailure` unset, a lost server connection or session can block the guarded action in some cases, so set `"onFailure": "continue"` on a hook whose action must go ahead. See [Block the action when a hook fails](#block-the-action-when-a-hook-fails)

### `prompt` (uses a fast model to decide)

```json
{
  "type": "prompt",
  "prompt": "Should this be allowed?\n\n$ARGUMENTS",
  "timeout": 30
}
```

Optional `model` (defaults to the model Claude Code uses for background functionality). `$ARGUMENTS` is replaced by the hook input JSON; escape a literal `$` as `\$`. Model must return `{ "ok": true }` to allow or `{ "ok": false, "reason": "..." }` to block, optionally with `"impossible": true` (on `Stop`/`SubagentStop` this lets the turn end instead of feeding the reason back). On `PreToolUse`, `ok: false` denies and ends the turn unless the handler sets `continueOnBlock: true`.

### `agent` (spawns a subagent verifier — experimental)

```json
{
  "type": "agent",
  "prompt": "Verify all tests pass before stopping. $ARGUMENTS",
  "timeout": 120
}
```

Same response schema as `prompt`. Agent can use Read, Grep, Glob to inspect the codebase.

Changelog only: from v2.1.300 an agent hook honors its `model` (an alias such as `haiku` resolves, a subagent's own model no longer overrides it, and an unavailable model falls back to the caller's model instead of allowing the action). From v2.1.330 a `prompt` hook's `model` field also accepts an alias such as `haiku` or `sonnet`. From v2.1.329 `Stop` and `SubagentStop` hooks list a Monitor's script as `monitor`, not `shell`, in `background_tasks`. From v2.1.302 at most 12 `prompt` or `agent` hooks of one event run at a time; the rest wait their turn. From v2.1.312 the cap is at most 24 at a time per session, subagents included, plus at most 12 that have waited longer than their event's timeout, and a `timeout` under 1 second counts as 1 second.

---

## Hook input (stdin JSON)

Command hooks receive one JSON object on stdin; `http` hooks receive the same object as the POST body. Every event gets these common fields, plus the event-specific fields documented per event upstream (`tool_name`, `tool_input`, `tool_use_id` on tool events, `reason` on `SessionEnd`, `last_assistant_message` on `Stop`, and so on):

| Field | Meaning |
| ----- | ------- |
| `session_id` | Current session identifier |
| `prompt_id` | UUID of the user prompt being processed; matches the `prompt.id` attribute on OpenTelemetry events. Absent until the first user input |
| `transcript_path` | Path to the conversation JSON. Written asynchronously, so it can lag the current turn; on `Stop`/`SubagentStop` read `last_assistant_message` instead |
| `cwd` | Working directory when the hook is invoked |
| `scratchpad_dir` | The session's scratchpad directory (v2.1.257+); absent when the session has none |
| `permission_mode` | `default`, `plan`, `acceptEdits`, `auto`, `dontAsk`, or `bypassPermissions`. Manual mode arrives as `default`, never `manual`. Not every event receives it |
| `effort` | Object with `level` (`low`/`medium`/`high`/`xhigh`/`max`); present on events within a tool-use context when the model supports effort |
| `hook_event_name` | Name of the event that fired |
| `agent_id`, `agent_type` | Which subagent, teammate, or `--agent` session the hook fired in. `agent_id` appears for subagents and in-process teammates; `agent_type` is also set for `--agent` sessions |

Per the hooks docs only `SessionStart` hooks can receive a `model` field, and not always (changelog only, v2.1.345: tool, permission and `Stop` hooks also receive `model` and `context_window.context_window_size`; the hooks docs page does not list them, so check for the field before reading it). `PreModelSwitch`/`PostModelSwitch` receive `from_model` and `to_model`. There is no `$CLAUDE_MODEL` environment variable (the hooks docs stated this through 2026-12-13 and no longer mention it).

**Bash file changes:** when a Bash command changes files in a Git repository, a `PostToolUse` hook gets `tool_response.bashEditDiff` (v2.1.269+; public beta, best effort, shape may change; use it to find what to review, not to enforce policy). Recording is on in every permission mode only with `bashEditDiffEnabled`; otherwise just in auto and `bypassPermissions` modes. Fields: `changedFiles` (absolute paths, at most 200), `createdFiles` and `deletedFiles` (subsets of `changedFiles` Claude Code can tell were created or deleted; absent when empty; v2.1.335+), `files` (diffs of up to 5 files, with `created` or `deleted` set), `moreFiles` (count with no diff) and `unavailable`.

Command hooks on macOS and Linux run in their own session with no controlling terminal, so they can't open `/dev/tty`; return `systemMessage` or `terminalSequence` JSON instead.

---

## Exit codes for command hooks

| Code | Meaning |
| ------ | --------- |
| `0` | Success — process JSON from stdout |
| `2` | Blocking error — block action, stderr becomes error message (not honored for `PermissionRequest`) |
| `1`, `3+` | Non-blocking — continue, show stderr in transcript |

> [!WARNING]
> Only exit code 2 blocks. Exit code 1 is non-blocking (unlike typical Unix convention). Exceptions: `WorktreeCreate` — any non-zero aborts creation; `WorktreeRemove` — any non-zero fails removal if the directory still exists.

Stdout is parsed as JSON on every exit code when it starts with `{` and ends with `}`. For most events plain stdout only goes to the debug log; for `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart`, and `PostModelSwitch` plain stdout is added as context for Claude.

### Block the action when a hook fails

Requires v2.1.295+ (v2.1.328+ for `mcp_tool` hooks). By default a hook that can't start, times out, or exits with a code other than 0 or 2 is a **non-blocking** error — the action goes ahead, so a policy hook with a mistyped path lets everything through. Unset is not always the same as `"continue"`: on Windows without Git Bash, a shell-form `PreToolUse`, `PermissionRequest` or `PreSkillShellCommand` command hook that fails can block (hooks docs), and, changelog only (v2.1.353), an `mcp_tool` hook can block the action it guards in some cases when its server's connection or session is lost; neither source says which cases. Set `"onFailure": "continue"` on a hook whose action must go ahead when it fails. Set `"onFailure": "block"` on a `command`, `http` or `mcp_tool` hook to make a failure do what exit code 2 does on that event (on `PermissionRequest` it denies the request).

```json
{
  "type": "command",
  "command": "node",
  "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/check-command.js"],
  "onFailure": "block"
}
```

A failure is: the hook can't start; exit code other than 0 or 2 (even if it printed JSON that allows the action — exit 0 to return a JSON decision); an HTTP connection failure or non-2xx status; an `mcp_tool` hook whose server isn't connected or whose tool returns an error; a timeout; or JSON output that can't be parsed or fails schema validation. Plain-text stdout from a command hook is not a failure.

`onFailure` has no effect on `Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle` hooks (exit 2 there sends Claude back to work, and Claude can't repair a hook that won't run) or on background command hooks (`async`/`asyncRewake`). A timed-out `command`, `http`, or `mcp_tool` hook on `PreToolUse` does **not** block the call. Set `onFailure: "block"` on a `command`, `http` or `mcp_tool` hook (`mcp_tool` from v2.1.328) to make a timeout block. Changelog only (v2.1.329): in Code Mode a `PreToolUse` hook that errors no longer refuses a script's tool call, as outside Code Mode; set `"onFailure": "block"` on a command, HTTP or MCP tool hook that must refuse.

**Changelog only (v2.1.299), three fail-closed changes:**

- On Windows, a `PreToolUse` or `PermissionRequest` hook that sets no `shell` used to fail open when Git for Windows isn't installed; a guard that fails now blocks the call.
- Plan mode no longer runs a write (an MCP tool's, a file's, a shell command's) that a `PreToolUse` hook allowed.
- `UserPromptSubmit` hooks now run before a skill or custom slash command expands, so a hook that blocks the prompt also stops the command's embedded shell commands.

### Stop hooks that keep blocking

`Stop` and `SubagentStop` hooks receive `stop_hook_active: true` when Claude is already continuing because of a stop hook; check it, or the hook can block on a condition that never resolves. Claude Code also caps this loop: after stop hooks continue the turn 8 times in a row it overrides the next block and ends the turn. The count resets each time Claude calls a tool. `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes the cap (default 8; `0` disables it).

### SessionEnd time budget

`SessionEnd` hooks get a 1.5 s default timeout on exit, `/clear`, and interactive `/resume`. Two ways to raise it: set `timeout` on the hook (the overall budget rises to the highest per-hook `timeout` in your settings files, up to 60 s; plugin-provided hooks don't raise it, and a hook without its own `timeout` keeps the default), or set `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`, which also becomes the timeout of each hook with no `timeout` of its own. Before v2.1.268 the variable raised only the overall budget.

---

## JSON output from hooks

Return JSON on stdout (exit 0) for structured control. Key fields:

| Field | Effect |
| ------- | -------- |
| `continue: false` | Stop Claude entirely (any event). `stopReason` shown to the user and stays in the conversation. Takes precedence over event-specific decisions |
| `decision: "block"` | Block the action (used by `PostToolUse`, `Stop`, `UserPromptSubmit`, `UserPromptExpansion`, `PostToolUseFailure`, `PostToolBatch`, `SubagentStop`, `ConfigChange`, `PreCompact`, `TaskCreated`, `PreModelSwitch`). `TeammateIdle`/`TaskCompleted` block via exit 2 or `continue: false` |
| `reason` | Message shown to user/Claude when blocking. On `Stop`/`SubagentStop` it tells Claude why to continue (no longer documented as required with `decision: "block"`) |
| `suppressOutput` | Accepted but has **no effect** — successful hook stdout is never shown in the transcript anyway |
| `systemMessage` | Warning string shown to the user |
| `terminalSequence` | Terminal escape sequence Claude Code emits on your behalf (desktop notif, title, bell). Only OSC `0`/`1`/`2`/`9`/`99`/`777` and bare BEL allowed — anything else is silently ignored. Use instead of writing to `/dev/tty` (unavailable to hooks) |

All hook output strings (`additionalContext`, `systemMessage`, `initialUserMessage`, plain stdout) are capped at 10,000 chars; overflow is saved to a file and Claude gets the path plus a 2,000-char preview. A literal `<system-reminder>` or `</system-reminder>` tag in `additionalContext` has its `<` replaced with `&lt;`.

An **async** hook's JSON response must be alone on stdout or on one line of its own; multi-line (pretty-printed) JSON alone on stdout needs v2.1.295+ (earlier versions ignore it). Fields with the wrong type are dropped, and `--debug` names each one.

**Other event-specific outputs** (`hookSpecificOutput`): `PostToolUse` → `updatedToolOutput` (replaces what Claude sees; the tool already ran; `updatedMCPToolOutput` does the same for MCP tools only — prefer `updatedToolOutput`); `SessionStart` → `additionalContext`, `initialUserMessage`, `watchPaths`, `sessionTitle`, `reloadSkills`; `SubagentStart`/`PostModelSwitch` → `additionalContext`; `MessageDisplay` → `displayContent` (display-only); `PreModelSwitch` → `permissionDecision` (`allow`/`deny`/`ask`); `PermissionRequest` `allow` → optional `updatedPermissions`.

### PreToolUse decisions (use `hookSpecificOutput`)

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow",
    "permissionDecisionReason": "Safe command",
    "updatedInput": { "command": "npm run lint" },
    "additionalContext": "Running in production environment"
  }
}
```

`permissionDecision` values: `"allow"` | `"deny"` | `"ask"` | `"defer"`. Multiple hooks disagreeing resolves as `deny` > `defer` > `ask` > `allow`. Deny/ask permission *rules* still apply regardless of what a hook returns (deny always wins). `"allow"` never skips the prompt for connector tools your org set to `ask`, or MCP tools marked `requiresUserInteraction`.

`"defer"` — honored in non-interactive mode (`-p`); in the main conversation of an interactive terminal session the call goes through the normal permission flow instead. With several tool calls in one response at most one stays pending: `deferred_tool_use` names the first call your hook deferred, Claude Code refuses any other deferred call and tells Claude to make it again (the hook runs again on the repeat), and if Claude Code retries the response without streaming it refuses every deferred call so none stays pending (v2.1.349+; before that it kept one and didn't run the others). Exits with `stop_reason: "tool_deferred"` and the pending call in `deferred_tool_use` (id/name/input); an external process resumes with `claude -p --resume <session-id>` and the same tool call fires `PreToolUse` again so the hook can return `"allow"` with the answer in `updatedInput`. Typical use: `AskUserQuestion` answered by a host UI with no terminal.

`updatedInput` replaces the whole input object, so include the unchanged fields too. Changelog only (v2.1.300): the value from a `PreToolUse` or `PermissionRequest` hook is validated like Claude's own input: unknown keys are dropped, and input the tool rejects denies the call.

**Legacy note**: top-level `decision`/`reason` (`"approve"`/`"block"`) are deprecated for `PreToolUse` specifically — use `hookSpecificOutput.permissionDecision`. Other events (`PostToolUse`, `Stop`, etc.) still use top-level `decision`/`reason`.

**Changelog only (v2.1.321–v2.1.323):** `PreCompact`, `PostCompact` and post-compaction `SessionStart` hooks now receive `agent_id` and `agent_type` when a subagent compacts; a `PreToolUse` `ask` is no longer lost when another hook's `defer` finishes first and cannot be honored; a `PreToolUse` `mcp_tool` hook whose answer is over 16 MiB now refuses the tool call instead of being skipped; and `claude -p` and SDK sessions send a progress heartbeat every 30 seconds while hooks run long.

### PermissionRequest (use `hookSpecificOutput.decision`)

```json
{ "hookSpecificOutput": { "hookEventName": "PermissionRequest", "decision": { "behavior": "allow", "updatedInput": { "command": "npm run lint" } } } }
```

`decision.behavior`: `"allow"` | `"deny"`. No prompt reaches the user; runs even for background subagents in headless mode (denies by default if no hook decides). For `allow`, `updatedPermissions` can also add rules or change the session mode. Not run for a sandboxed command's network request. Changelog only (v2.1.300): in Cowork cloud sessions a `setMode` update in a hook's `allow` is ignored; the rest of the approval still applies.

### PreSkillShellCommand (v2.1.332+)

Fires before a skill's injected shell command runs. Add it to a settings file only after upgrading: v2.1.331 and older open a startup dialog (`Unknown hook event "PreSkillShellCommand" was ignored`) and run injected commands without calling it. To block commands, use matcher `Bash|PowerShell` and a non-async `command`, `http` or `mcp_tool` hook with `onFailure: "block"`; a `prompt` or `agent` hook can't run on this event and blocks each command it matches. Define it in a settings file or plugin: a skill's own frontmatter hooks don't apply to its first load in a session, to loads inside a subagent, or to a forked skill's injected commands. Input adds `tool_name`, `tool_input.command`, `tool_use_id`, `command_name`, `command_source` and `invoked_by` (`user`, `claude` or `other`). The hook can only block: exit 2, `permissionDecision: "deny"` or a top-level `decision: "block"` skips that command (Claude reads `[not run: blocked by hook: <reason>]` and the skill still loads); `ask`, `defer` or any `updatedInput` also block; `continue: false` fails the whole skill invocation. It runs after the injected-command permission check, so it sees only commands that passed, and also in `bypassPermissions`. In auto mode a command that would need approval doesn't run at load; Claude can run it afterward as a tool call, which fires `PreToolUse` only, so keep a blocking script on both events. Source: hooks docs.

### PermissionDenied retry

```json
{ "hookSpecificOutput": { "hookEventName": "PermissionDenied", "retry": true } }
```

### Elicitation (answer without showing the dialog)

```json
{
  "hookSpecificOutput": {
    "hookEventName": "Elicitation",
    "action": "accept",
    "content": { "username": "alice" }
  }
}
```

`action` is `"accept"` (with form values in `content`, keyed by the request's `requested_schema` property names), `"decline"`, or `"cancel"`; the server receives it and no dialog appears. No output and exit 0 leaves the request to the user. Exit code 2, or a top-level `"decision": "block"`, also declines (the block overrides an `action` in the same output; `decision: "block"` was ignored from v2.1.105 until the fix in v2.1.284). `reason`, `systemMessage`, and `continue` are discarded. When several hooks match, a decline overrides an accept or cancel.

### WorktreeCreate (hook must print the worktree path to stdout)

```bash
# Command hook: print the created directory path on stdout
echo "$HOME/.claude/worktrees/$NAME"
```

Changelog only (v2.1.300): plugin `WorktreeCreate` and `WorktreeRemove` hooks now also run when Claude Code starts with `--worktree` (not yet with `--tmux`).

---

## Common hook patterns

### Run linter after every file edit

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "cd \"$CLAUDE_PROJECT_DIR\" && npm run lint --silent 2>&1 || true" }]
      }
    ]
  }
}
```

### Desktop notification when Claude stops

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [{ "type": "command", "command": "osascript -e 'display notification \"Claude finished\" with title \"Claude Code\"'" }]
      }
    ]
  }
}
```

### Block dangerous bash commands (using `if` for efficiency)

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{
          "type": "command",
          "if": "Bash(rm *)",
          "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-rm.sh"
        }]
      }
    ]
  }
}
```

### MCP security scan after each write

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [{
          "type": "mcp_tool",
          "server": "my_server",
          "tool": "security_scan",
          "input": { "file_path": "${tool_input.file_path}" }
        }]
      }
    ]
  }
}
```

### Block task completion until tests pass

```json
{
  "hooks": {
    "TaskCompleted": [
      {
        "hooks": [{
          "type": "command",
          "command": "cd \"$CLAUDE_PROJECT_DIR\" && npm test 2>&1 || (echo 'Tests must pass before completing' >&2; exit 2)"
        }]
      }
    ]
  }
}
```

### Reload direnv when .envrc changes

```json
{
  "hooks": {
    "FileChanged": [
      {
        "matcher": ".envrc|.env",
        "hooks": [{ "type": "command", "command": "direnv reload 2>/dev/null || true" }]
      }
    ]
  }
}
```

### Load .env on session start

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup",
        "hooks": [{ "type": "command", "command": "[ -f \"$CLAUDE_PROJECT_DIR/.env\" ] && cat \"$CLAUDE_PROJECT_DIR/.env\" >> \"$CLAUDE_ENV_FILE\" 2>/dev/null || true" }]
      }
    ]
  }
}
```

---

## Disable all hooks (emergency off switch)

```json
{ "disableAllHooks": true }
```

Also turns off a custom `statusLine` and `fileSuggestion`. The value after settings precedence applies — pass `--settings '{"disableAllHooks": true}'` to force it for one run. Changelog only (v2.1.353): `disableAllHooks`, `disableSkillShellExecution` and `"skipWebFetchPreflight": false` in user settings now win over a project's `.claude/settings.json` (not over `settings.local.json`); before that a project `false` overrode a user `true`. Outside managed settings it can't disable managed hooks. Per the settings reference, in any non-managed file it disables project and local hooks and, in most cases, user and plugin hooks; managed hooks, Agent SDK hooks and hooks from plugins force-enabled in managed `enabledPlugins` keep running.

## View configured hooks

Type `/hooks` inside Claude Code for a read-only browser of all configured hooks, labeled by type and source (`User Settings`, `Project Settings`, `Local Settings`, `Plugin Hooks`, `Session Hooks`). Direct edits to settings files are normally picked up by the file watcher.

## Debug a slow hook

Run with `--debug` (or `CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose` for matcher counts) and search the log for `Hooks:` lines. From v2.1.296 each command hook on a tool event, `UserPromptSubmit`, `SessionStart`, `Stop`, and several other events logs one when it finishes, e.g. `Hooks: PostToolUse:Write [.claude/hooks/log-write.sh] finished with status 0 (31ms)`. A run can also end as `timed out after <N>ms`, `cancelled`, `moved to the background`, or `failed to start`. On some events (`Notification`, `SessionEnd`, `PreCompact`) the line is `completed with status` without a duration.
