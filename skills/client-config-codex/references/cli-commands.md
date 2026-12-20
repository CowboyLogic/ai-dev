# CLI Commands, Options, and Slash Commands

Run `codex --help` or `codex <command> -h` for built-in help. Run `/` in a session to open the
slash-command popup. Flag tables below were verified against `codex-cli 0.163.0`, the `rust-v0.166.0` and `rust-v0.177.4` source where marked, and the published CLI page, including its rendered flag tables (checked 2026-12-20). Claims marked "release notes only" are not in the docs as of that date. The binary was not run after 0.163.0; slash commands come
from the Codex docs and release notes and cannot be listed from the terminal.

> [!NOTE]
> Prefer local `-h` output over the docs when they differ. The upstream developer-commands page
> renders its flag tables as components, so most flag-level detail here comes from `-h`. In 0.163.0,
> `codex <group> <sub> --help` and `-h` both print the subcommand help; a single quoted string such
> as `codex 'mcp list' --help` is parsed as a prompt and prints the root help.

The CLI reads defaults from `~/.codex/config.toml`. Any `-c key=value` override applies to that one
invocation and wins over the file.

## Terminal commands

| Command | Purpose |
|---------|---------|
| `codex [PROMPT]` | Interactive TUI; accepts the global flags plus `-i` image attachments |
| `codex exec` (`codex e`) | Non-interactive run for scripts and CI (see [Non-interactive runs](#non-interactive-runs)) |
| `codex review` | Non-interactive code review |
| `codex resume` / `codex fork` | Resume or fork a saved interactive session |
| `codex queue` | Queue a message for an existing session |
| `codex archive` / `unarchive` / `delete` | Manage saved sessions |
| `codex login` / `logout` | Authenticate / remove stored credentials |
| `codex mcp list\|get\|add\|remove\|login\|logout` | Manage MCP servers (see `mcp.md`) |
| `codex plugin add\|list\|remove\|marketplace` | Manage plugins and marketplaces (`add`/`remove PLUGIN[@MARKETPLACE]` or `-m MARKETPLACE`; `list [--available] [--json]`; `marketplace add SOURCE [--ref REF] [--sparse PATH]\|list\|upgrade [NAME]\|remove NAME`) |
| `codex features list\|enable\|disable` | Inspect or persist feature flags |
| `codex doctor` | Diagnose installation, config, auth, and runtime health |
| `codex debug models\|prompt-input\|app-server` | Debugging tools |
| `codex sandbox [COMMAND]...` | Run a command under the Codex sandbox; `codex sandbox uninstall` removes the legacy Windows sandbox's machine-wide accounts and network rules |
| `codex execpolicy check -r RULES... COMMAND...` | Check execpolicy rule files against a command (preview; not listed in `codex --help`, but `codex help execpolicy` works). Flags: `--pretty`, `--resolve-host-executables` |
| `codex agents` | Browse all agent sessions on the shared local app-server daemon (the agent command center). Takes `--remote`, `--remote-auth-token-env`, `-C`, `--no-alt-screen`. `--no-daemon` (run with an embedded app server) is in the 0.167.0 release notes and the `rust-v0.177.4` source, but the published CLI page says `codex agents` doesn't support `--no-daemon` (source conflict as of 2026-12-20, recorded not resolved) |
| `codex migrate-rollouts [--apply]` | Report, or with `--apply` migrate, legacy local sessions to paginated thread history. Also `--thread ID`, `--max-mib-per-second N`, `--json`, `--verbose` |
| `codex app [PATH]` | Open a workspace in the ChatGPT desktop app (macOS, Windows); offers the installer when missing |
| `codex exec --cloud` | Run a Codex Cloud task from a script, resume Cloud threads, and stream JSON output. `--cloud` on `exec` is in the `rust-v0.177.4` source; the behavior is release notes only (0.175.0; not in the docs as of 2026-12-20). Replaces `codex cloud` and `codex apply` |
| `codex completion [SHELL]` | Shell completion script: `bash` (default), `elvish`, `fish`, `powershell`, `zsh` |
| `codex update` | Self-update when the installed release supports it |
| `codex app-server`, `codex remote-control`, `codex exec-server` | Experimental server tooling; may change without notice |

`codex mcp-server` was removed (the docs point to the Codex app server); `0.163.0` confirms it is gone.
`codex cloud` and `codex apply` were removed in 0.175.0: the `rust-v0.177.4` source has neither subcommand, and the published CLI page no longer lists them. Use `codex exec --cloud`. `codex --cloud` starts a Cloud chat, `codex resume --cloud` reopens one, and `--env ENV_ID` picks the saved Cloud environment; `--cloud` works with interactive sessions, `agents`, `resume`, and `exec` (`rust-v0.177.4` source; not in the docs as of 2026-12-20).

Experimental server tooling, from `-h` on 0.163.0:

- `codex app-server daemon` has `bootstrap`, `start`, `restart`, `update`, `enable-remote-control`,
  `disable-remote-control`, `stop`, and `version` subcommands (`/daemon` in the TUI manages the same
  background server).
- `codex app-server` takes `--listen stdio://|unix://[PATH]|ws://IP:PORT|off`, `--code-mode-host`, and
  `--ws-*` authentication options, and has subcommands `daemon`, `proxy`, `generate-ts`, and
  `generate-json-schema`.
- `codex remote-control [start|stop|pair]` starts or stops the app-server daemon with remote control
  enabled; `pair` prints a short-lived pairing code. `--json` emits JSON and `--no-daemon` runs an
  embedded server in the foreground.
- `codex exec-server [--listen URL]` runs the standalone exec-server; `exec-server forward` registers
  an existing WebSocket exec-server as a remote environment.

---

## Global flags

These apply to `codex` and propagate to most subcommands. Run the subcommand's `-h` for exceptions.

### Configuration and features

| Flag | Purpose |
|------|---------|
| `-c`, `--config key=value` | Override a config value; dotted path for nested keys; value parsed as TOML, else a literal string. The 0.175.0 release notes and the `rust-v0.177.4` help text deprecate it and limit it to legacy config keys, preferring dedicated flags or `config.toml`; the published CLI page still documents it without a deprecation (source conflict as of 2026-12-20, recorded not resolved) |
| `-p`, `--profile NAME` | Layer `$CODEX_HOME/<NAME>.config.toml` on top of the base user config |
| `--enable FEATURE` / `--disable FEATURE` | Repeatable; equivalent to `-c features.<name>=true` / `false` |
| `--strict-config` | Error when `config.toml` has fields this version does not recognize |
| `--remote ADDR`, `--remote-auth-token-env ENV_VAR` | Connect the TUI to an app server (`ws://`, `wss://`, `unix://`, `unix://PATH`); token is read from the named env var |

```bash
codex -c model="o3" -c shell_environment_policy.inherit=all
codex --enable unified_exec --profile review
```

> [!NOTE]
> The docs describe `--profile` only as "profiles" in config. The `0.163.0` CLI defines `-p, --profile`
> as a separate file layer, `$CODEX_HOME/<name>.config.toml`. Note also that `-p` means `--profile`,
> not `--prompt`. `codex features` does not accept `--profile`.

### Model, sandbox, and approvals

| Flag | Purpose |
|------|---------|
| `-m`, `--model MODEL` | Model for the session |
| `--oss`, `--local-provider lmstudio\|ollama` | Use an open-source local provider |
| `-s`, `--sandbox MODE` | `read-only`, `workspace-write`, `danger-full-access` |
| `-a`, `--ask-for-approval POLICY` | `on-request` or `never` (interactive commands only; `codex exec` rejects it) |
| `--approve-for-me` | Route approval requests through automatic review under the `workspace-write` sandbox. In the ordinary launch it applies only to the initial conversation, not ones opened with `/new` or `/resume` (release notes only: 0.174.0, 0.175.0; not in the docs as of 2026-12-20). The exception is `codex agents`, where the tagged CLI help says it applies throughout the session |
| `--dangerously-bypass-approvals-and-sandbox` | No prompts, no sandbox; only inside an externally sandboxed environment |
| `--dangerously-bypass-hook-trust` | Run enabled hooks without persisted hook trust for this invocation |
| `--search` | Live web search; default is cached mode |

For low-friction local work, use `--sandbox workspace-write --ask-for-approval on-request`.

### Directories and display

| Flag | Purpose |
|------|---------|
| `-C`, `--cd DIR` | Working root for the agent |
| `--add-dir DIR` | Extra writable directory beside the primary workspace |
| `--worktree` | Run in a new managed Git worktree |
| `-i`, `--image FILE...` | Attach images to the initial prompt |
| `--no-alt-screen` | Inline TUI that preserves scrollback |
| `--no-daemon` | Skip the shared background server, even if it is running |

### Flag safety

- Prefer `--add-dir` over `--sandbox danger-full-access` when Codex needs more write access.
- Reserve `--dangerously-bypass-approvals-and-sandbox` for a dedicated sandbox VM.
- Pass secrets through the environment, never as `-c` values, because command lines land in shell
  history and process listings.

---

## Sessions

| Command | Purpose |
|---------|---------|
| `codex resume [SESSION] [PROMPT]` | Resume by session ID (UUID) or name; opens a picker when omitted |
| `codex resume --last` | Most recent session in the current directory |
| `codex resume --all` | Search all sessions; drops the cwd filter and shows a CWD column |
| `codex resume --include-non-interactive` | Include non-interactive sessions in the picker and `--last` |
| `codex fork [SESSION] [PROMPT]` | Fork into a new chat; picker by default, `--last` for the newest |
| `codex archive SESSION` / `codex unarchive SESSION` | Hide or restore a session without deleting the transcript |
| `codex delete SESSION [--force]` | Permanently delete a session |
| `codex queue --thread SESSION --message TEXT [--resume]` | Queue a message for an existing session. `--resume` (0.166.0) then tries to resume the thread on the local daemon or the selected `--remote` server; a failed resume only warns and the command still succeeds |

```bash
codex resume --last
codex resume my-feature-work "continue with the tests"
codex fork --last
codex delete 0198a1b2-... --force    # --force only with a session UUID
```

- Session arguments accept an ID or a name; a UUID takes precedence if the value parses as one.
- `codex fork` help says UUID only for its `SESSION_ID`; `codex exec fork` and `codex queue --thread`
  accept a UUID or session name.
- `--force` on `codex delete` skips the prompt and requires a UUID. Named sessions always prompt, so a
  repeated or ambiguous name is never deleted silently.
- When the current directory differs from the session's saved directory, `resume` and `fork` ask which
  to use. Set `tui.resume_cwd` to `"current"` or `"session"` to skip the prompt; an explicit `--cd`
  beats `tui.resume_cwd`.

---

## Non-interactive runs

```bash
codex exec "summarize this repo"                  # prompt as argument
echo "fix the failing test" | codex exec -        # prompt from stdin
codex exec --json -o last.txt "audit deps"        # JSONL events + final message file
codex exec resume --last "now add tests"          # continue the latest session
codex exec fork SESSION "try another approach"    # fork by UUID or thread name
codex exec review --uncommitted                   # review inside exec
```

Piped stdin plus a prompt argument is appended as a `<stdin>` block. Default output is formatted text.

| Option | Purpose |
|--------|---------|
| `--json` | Newline-delimited JSON events on stdout |
| `-o`, `--output-last-message FILE` | Write the agent's final message to a file |
| `--output-schema FILE` | JSON Schema for the final response shape |
| `--color always\|never\|auto` | Output color (default `auto`) |
| `--skip-git-repo-check` | Allow running outside a Git repository |
| `--ephemeral` | Do not persist session files |
| `--ignore-user-config` | Skip `$CODEX_HOME/config.toml`; auth still uses `CODEX_HOME` |
| `--ignore-rules` | Skip user and project execpolicy `.rules` files |
| `--thread-source SOURCE` | Source classification for new or forked threads |

| `--trust` | Saves trust for this project and future chats, including MCP commands outside the sandbox (`codex exec` and `codex review`, added in 0.169.0). Persists even with `--ephemeral`; does not override a project explicitly marked `untrusted` (`rust-v0.177.4` source; not in the published docs as of 2026-12-20). This is a lasting grant, not a per-run setting, so do not use it just to run once in an unfamiliar repository. Without it, `codex exec` keeps project config and MCP servers disabled in untrusted directories, even under `--sandbox workspace-write` |
| `--cyber-access-program standard\|daybreak_blue\|daybreak_red` | Per-turn Cyber access program (OpenAI provider only; not supported with `review`; `fork` requires a prompt). Added in 0.161.0 |

`exec` also takes `-m`, `-p`, `-s`, `-C`, `-i`, `--add-dir`, `--oss`, `--local-provider`, `--worktree`,
`--approve-for-me`, `--dangerously-bypass-approvals-and-sandbox`, `--dangerously-bypass-hook-trust`,
`-c`, `--enable`, `--disable`, and `--strict-config`. `exec resume` adds `[SESSION_ID] [PROMPT]`,
`--last`, and `--all`; `exec resume`, `exec fork SESSION_ID [PROMPT]`, and `exec review` take the
model and output options (`-m`, `-i` except on `review`, `--json`, `-o`, `--output-schema`,
`--ephemeral`, `--skip-git-repo-check`, `--ignore-*`, `--worktree`) but not `-p`, `-s`, `-C`,
`--add-dir`, `--oss`, `--approve-for-me`, or `--color`. Pair `--json` with `--output-last-message`
in CI to capture progress and a final summary.

### Review

`codex review` and `codex exec review` take exactly one target: `--uncommitted`, `--base BRANCH`,
`--commit SHA`, or a custom `PROMPT` (`-` reads stdin). `--title` pairs only with `--commit`.

---

## Diagnostics and maintenance

| Command | Notes |
|---------|-------|
| `codex doctor` | Checks install, config, auth, runtime, Git, terminal, app-server, and thread inventory. Flags: `--json` (redacted report), `--network-only` (0.166.0: only config, network environment, provider HTTP, and Responses WebSocket checks), `--summary`, `--all` (expand long lists), `--no-color`, `--ascii` |
| `codex features list` | Known features with stage and effective state |
| `codex features enable FEATURE` / `disable FEATURE` | Persist to `$CODEX_HOME/config.toml` for future sessions |
| `codex debug models [--bundled]` | Raw model catalog as JSON; `--bundled` skips the remote refresh |
| `codex debug prompt-input [PROMPT]` | Model-visible prompt input as JSON; use to debug instruction discovery |
| `codex debug app-server send-message-v2 USER_MESSAGE` | Send one V2 thread/turn through the built-in app-server test client |
| `codex update` | Update the CLI; debug builds tell you to install a release build |
| `codex login status` | Exits `0` when credentials are present |
| `codex logout` | Removes saved API-key and ChatGPT credentials |

`codex login` opens a browser for ChatGPT OAuth by default. Alternatives: `--device-auth`,
`--with-api-key` (reads the key from stdin, for example `printenv OPENAI_API_KEY | codex login --with-api-key`), and `--with-access-token` (reads the token from stdin).

`codex sandbox` runs a command under the same policy Codex uses. The `0.163.0` CLI has one run form,
`codex sandbox [OPTIONS] [COMMAND]...`, with `-P`/`--permission-profile NAME`, `-p`/`--profile`,
`-C`/`--cd`, `--include-managed-config`, `--allow-unix-socket PATH` (repeatable), `--log-denials`
(macOS), and `--sandbox-state-json`, `--sandbox-state-readable-root`, and
`--sandbox-state-disable-network`. Its only subcommand is `codex sandbox uninstall` (added in 0.162.0).

> [!NOTE]
> The docs list separate `macos`, `linux`, and `windows` sandbox subcommands (with `seatbelt` and
> `landlock` aliases) and `sandbox` under `codex debug`. Neither exists in 0.163.0: `codex sandbox`
> has only `uninstall`, and `codex debug` has only `models`, `app-server`, and `prompt-input`. The
> canonical flag is `-P/--permission-profile`; the docs' plural `--permissions-profile` is still
> accepted as a hidden legacy alias that `-h` does not show. Check `codex sandbox -h` on the target
> platform.

`codex features enable`/`disable` edit `config.toml`; run them only for a persistent change and use
`--enable`/`--disable` for a one-off run.

---

## Interactive shortcuts

| Input | Effect |
|-------|--------|
| `@` | Search for a workspace file and insert its path |
| `!` prefix | Run a local shell command under the current approval and sandbox settings |
| Tab while working | Queue a prompt, slash command, or shell command for the next turn |
| Enter while working | Inject new instructions into the current turn |
| Up / Down | Restore draft history |
| Ctrl+R | Search prompt history; Enter uses a match, Escape cancels |
| Ctrl+O or `/copy` | Ctrl+O copies the latest completed response; `/copy` lets you choose the whole response, a code block, or a quote (docs). Ctrl+Insert copies a selection (release notes only: 0.162.0; not in the docs as of 2026-12-20) |
| Escape twice with an empty composer | Edit the previous user message and fork the chat from that point |
| Ctrl+L | Clear the terminal view only; the chat continues (unlike `/clear`) |
| Ctrl+G | Open `VISUAL` (else `EDITOR`) for a long prompt |
| Ctrl+C, `/exit`, or `/quit` | Close the session; save or commit first |

---

## Slash commands by area

Slash commands come from the docs and, for names and one-line purposes, from the `SlashCommand`
enum in the Codex source at `rust-v0.163.0`; behavior was not verifiable from the terminal.
Availability varies by model, platform, and state. Codex hides `/fast` when the model lacks support.

### Session and chat

| Command | Purpose |
|---------|---------|
| `/new [NAME]`, `/clear [NAME]` | New chat; `/clear` also clears the terminal |
| `/resume`, `/fork` | Pick a saved chat / clone the current one |
| `/side [TEXT]`, `/btw` | Side chat, temporary by default; unavailable in side chats and review mode. In a local full-screen session with `features.tui_workspace` on and saved history, `/side` reopens an existing side chat, `/side <prompt>` starts a new one, and saved side chats reopen from the sidebar after a restart (docs) |
| `/recap` | Summarize the current conversation now |
| `/export` | Export the conversation as Markdown |
| `/worktree` | Start or continue a conversation in a new worktree |
| `/cd PATH`, `/pwd` (`/cwd`) | Change / show the current working directory |
| `/rename [NAME]` | Rename the current chat |
| `/archive`, `/delete` | Archive / permanently delete the current session and exit (`/delete` also removes descendants) |
| `/compact` | Summarize the chat to free context |
| `/copy` | Copy the latest completed output (also Ctrl+O) |
| `/app` | Continue in the ChatGPT desktop app (macOS, Windows) |

### Model and behavior

| Command | Purpose |
|---------|---------|
| `/model [ARGS]` | Choose model and reasoning effort; accepts inline arguments: `/model [model] [--reasoning=<level>] [--speed=<tier>]` (docs) |
| `/presets` | Run or save reusable prompts and slash commands in numbered slots `0`-`9`, stored under `[tui.presets.<slot>]` (0.164.0; source only, not in the published docs). See `references/config-schema.md` |
| `/fast` | Toggle the Fast service tier when the model catalog offers one |
| `/plan [PROMPT]` | Plan mode; unavailable while Codex is working |
| `/goal [OBJECTIVE\|edit\|pause\|resume\|clear]` | Persistent task goal, max 4,000 characters |
| `/memories` | Toggle memory use and generation |
| `/experimental` | Toggle experimental features; may need a restart |
| `/daybreak` | Turn Daybreak on or off when you use the OpenAI provider and your account and model have access; the choice applies to the current chat and becomes the default for future chats (docs). Daybreak is on by default for eligible accounts, and `codex exec` can select it with an OpenAI API key when the server offers access (release notes only: 0.163.0; not in the docs as of 2026-12-20) |
| `/voice` | Start or stop voice; `/voice settings` chooses a voice |
| `/personality` | Choose `friendly`, `pragmatic`, or `none`; hidden when the model lacks support. The `personality` feature is `removed` in 0.163.0, so treat this as legacy |

### Permissions and safety

| Command | Purpose |
|---------|---------|
| `/permissions [ARGS]` | Change approval preset mid-session (for example Auto or Read Only), including named custom profiles; accepts inline arguments (same sourcing as `/model`) |
| `/approve` | Retry one recently denied action from the automatic reviewer |
| `/hooks` | Inspect, trust, or disable non-managed lifecycle hooks; managed hooks cannot be disabled |
| `/setup-default-sandbox`, `/sandbox-add-read-dir PATH` | Windows only: elevated sandbox setup / read access to an extra directory |

### Context and tools

| Command | Purpose |
|---------|---------|
| `/mention PATH` | Attach a file to the chat |
| `/ide` | Include IDE selection and open files |
| `/mcp [verbose\|login NAME]` | List configured MCP servers and tools; `verbose` adds diagnostics; `login NAME` signs in to a configured server from the session (docs) |
| `/apps` | Insert an app (connector) as `$app-slug` |
| `/plugins` | Browse installed and discoverable plugins; Space toggles an installed plugin |
| `/skills` | Browse and apply skills |
| `/agents` | Open the agent command center (the same view as `codex agents`) |
| `/subagents` | Switch between this session's subagents |
| `/ps`, `/stop` | List / stop background terminals (`/clean` aliases `/stop`) |
| `/import` | Import Claude Code or Cursor setup, projects, and chats from a local TUI session |

### Inspect and review

| Command | Purpose |
|---------|---------|
| `/config` | Open terminal preferences, browse them by group or press `/` to search; changes save automatically (docs). It also shows which changes need a restart (release notes only: 0.163.0; not in the docs as of 2026-12-20). The pickers listed under TUI settings below persist to `config.toml` |
| `/daemon` | Manage the local background server: install the latest stable release or use the current CLI build for it (confirming an update exits Codex and may interrupt active work), or choose **Restart background server**, after which Codex reconnects automatically; a restart may interrupt active or queued work in other chats. For a remote connection, manage the server on its host (docs) |
| `/warnings` | View retained warnings and their diagnostic details |
| `/status` | Session configuration and token usage (docs). A tabbed modal with live usage, rate limits, and confirmed permissions (release notes only: 0.174.0), which also shows rate limits reported by custom model providers (release notes only: 0.175.0); neither is in the docs as of 2026-12-20 |
| `/rc`, `/remote` | Manage local remote control and show device pairing codes (release notes only: 0.171.0; not in the docs as of 2026-12-20) |
| `/usage [daily\|weekly\|cumulative]` | Account token activity or reset redemption |
| `/debug-config` | Config layers (lowest precedence first) and policy sources |
| `/diff` | Staged, unstaged, and untracked changes (docs). It covers the whole worktree even from a subdirectory (release notes only: 0.175.0) and opens in a sidebar tab beside the chat (release notes only: 0.174.0); neither is in the docs as of 2026-12-20 |
| `/review` | Review the working tree; honors `review_model` in `config.toml` |
| `/feedback` | Send logs to the maintainers |
| `/init`, `/logout` | Write an `AGENTS.md` scaffold in the current directory / clear local credentials |

### TUI settings

`tui.max_conversation_width` limits conversation and prompt width on wide terminals (0.175.0; confirmed in the published CLI customization page), `tui.notification_method = "osc777"` selects OSC 777 terminal notifications (release notes only: 0.168.0; the docs list only `auto`, `osc9`, and `bel` as of 2026-12-20), and `features.tui_workspace` docks side conversations or a task list beside the main chat (release notes only: 0.168.0, 0.174.0; the docs mention the flag only for saved side chats as of 2026-12-20).

`/tui` (choose the TUI mode for the next launch), `/theme` (`tui.theme`; custom `.tmTheme` files go in `$CODEX_HOME/themes`), `/statusline`
(`tui.status_line`), `/title` (`tui.terminal_title`), `/keymap` (`tui.keymap`; context bindings
override `tui.keymap.global`; 0.163.0 adds a configurable leader key, default `Ctrl+X`, and moves
voice mute to `F9`), `/vim` (default via `tui.vim_mode_default = true`), `/raw [on|off]`
(default via `tui.raw_output_mode = true`), `/pets [off]` (`/pet`). The `/theme`, `/statusline`,
`/title`, `/keymap`, and `/pets` pickers persist their choice to `config.toml`; `/vim` and `/raw`
toggle for the current session only (Alt+R also toggles raw mode).

---

## Customization and notifications

- **Shell completions**: `eval "$(codex completion zsh)"` in the shell profile. If zsh reports
  `command not found: compdef`, run `autoload -Uz compinit && compinit` first.
- **Notifications**: the CLI notification settings and the external-program `notify` hook live in the
  advanced configuration guide, not in this page's sources. Do not invent key names; confirm them
  against the config reference before writing them.
