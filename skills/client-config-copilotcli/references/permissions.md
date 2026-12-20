# Permissions Reference

Covers trusted directories, tool/path/URL permissions, permission patterns, saved approvals
(`permissions-config.json`), permission modes, sandboxing, and managed permission policy.

## Where permission state lives

| What | Where | Lifetime |
|------|-------|----------|
| Trusted directories | `trustedFolders` in `~/.copilot/config.json` | Permanent |
| Tool approvals "for this location" | `~/.copilot/permissions-config.json` | Per repo/directory, permanent |
| Extra allowed directories for a location | `allowed_directories` in `permissions-config.json` | Per location, permanent |
| Permanently approved URLs | `allowedUrls` in `~/.copilot/settings.json` | All sessions |
| Always-denied URLs | `deniedUrls` in `settings.json` (user or repo) | All sessions |
| `--allow-tool`, `--deny-tool`, etc. | Command line | Current session only |
| "Allow for session" prompt answers | Memory | Current session only |

Deny rules always take precedence over allow rules — even with `--allow-all` or a saved approval.

---

## Trusted directories

At startup you confirm trust for the launch directory: this session only, or this and future
sessions (written to `trustedFolders` in `config.json`). Edit that array to add or remove
permanent trust. Trust also gates project MCP servers, hooks, skills, plugins, and repository
model/effort overrides. Scoping is heuristic — avoid launching from `$HOME` or directories with
untrusted executables.

`--trust-folder` trusts the working directory's hooks, workspace MCP servers, and repository plugin
settings for one new non-interactive session (`-p` or piped standard input). The trust is not
saved to `trustedFolders`, does not extend to parent or sibling directories, and is not a tool,
path, or URL permission grant; managed policy still applies. It can't be combined with
`--resume`, `--continue`, or `--session-id`. Use it only for configuration you have reviewed.

`--add-dir=PATH` / `/add-dir PATH` grants file access to another directory **and** loads its
`.github/skills` and `.github/agents` as trusted configuration. With local sandboxing on,
`/add-dir PATH` also grants the sandbox access to that directory for the current session.
`/list-dirs` shows granted directories.

---

## Command-line permission flags

### Tools

| Flag | Effect |
|------|--------|
| `--allow-all-tools` | Skip approval for every tool (required for `-p` automation; env `COPILOT_ALLOW_ALL`) |
| `--allow-tool=PATTERN` | Pre-approve matching tools (quoted, comma-separated list for many) |
| `--deny-tool=PATTERN` | Block matching tools; beats every allow |
| `--available-tools=LIST` | Only these tools exist for the model (allowlist). An empty value (`--available-tools=`) gives the model no tools (release notes only: v1.0.115; not in the docs as of 2026-12-20) |
| `--excluded-tools=LIST` | Remove these tools from the model (denylist). With `--available-tools`, both lists apply: a tool in `--excluded-tools` stays disabled even if it is also available |

`--available-tools`/`--excluded-tools` control what the model can *see*; `--allow-tool`/`--deny-tool`
control whether it is *prompted*. A tool outside the available set can't be used even if allowed.

### Paths

| Flag | Effect |
|------|--------|
| (default) | cwd, its subdirectories, and the system temp directory |
| `--allow-all-paths` | Disable path verification |
| `--disallow-temp-dir` | Remove automatic temp-dir access |
| `--add-dir=PATH` | Grant an additional directory (repeatable) |

Path checks apply to shell commands, file tools, and search tools. For shell commands paths are
extracted heuristically: complex constructs may be missed, only `HOME`, `TMPDIR`, `PWD` and
similar variables are expanded, and symlinks resolve only for existing files.

### URLs

| Flag | Effect |
|------|--------|
| (default) | Every URL requires approval |
| `--allow-all-urls` | Skip URL verification |
| `--allow-url=DOMAIN` | Pre-approve a domain |
| `--deny-url=DOMAIN` | Block a domain; beats `--allow-url` |

URL checks apply to `web_fetch` and a curated set of network shell commands (`curl`, `wget`,
`fetch`, ...). HTTP and HTTPS are approved separately. URLs inside files, config, env vars, or
obfuscated strings are not detected.

### Master override

```bash
copilot --allow-all   # = --allow-all-tools --allow-all-paths --allow-all-urls
copilot --yolo        # alias for --allow-all
```

Never put an allow-all flag in a shell alias — use it only in isolated environments.

---

## Permission patterns (`--allow-tool` / `--deny-tool`)

Format `Kind(argument)`; the argument is optional (omitting it matches every tool of that kind).

| Kind | Matches | Examples |
|------|---------|----------|
| `shell` | Shell commands | `shell`, `shell(git push)`, `shell(git:*)` |
| `write` | File creation/modification (non-shell) | `write`, `write(src/*.ts)` |
| `read` | File or directory reads | `read`, `read(.env)` |
| `url` | URL access via `web_fetch` or shell | `url(github.com)`, `url(https://*.api.com)` |
| `memory` | Storing facts to agent memory | `memory` |
| `SERVER-NAME` | MCP server tools | `MyMCP`, `MyMCP(create_issue)` |

- `shell(git:*)` matches `git` followed by a space and more text — `git push`, `git pull`, but not
  `gitea`.
- For `git` and `gh`, specify a first-level subcommand: `shell(git push)`.
- `--deny-tool='write(secret.txt)'` denies that path only (exact or trailing-segment match; no
  globs yet; symlinks and `.`/`..` resolved; case-insensitive on macOS/Windows).
- Use the raw MCP server name (see `/mcp`).
- MCP deny rules match a server-advertised tool name, not only the sanitized name, even with
  `--allow-all-tools`, and MCP allow rules match advertised names such as `server(weather.lookup)`.
  Approving an MCP server's tools does not also approve built-in requests when the server name
  matches a built-in permission type, and saved MCP tool approvals do not count as sampling
  approvals (release notes only: v1.0.108, v1.0.109, v1.0.117, v1.0.121; not in the docs as of 2026-12-20).

```bash
# All git except push
copilot --allow-tool='shell(git:*)' --deny-tool='shell(git push)'

# Everything except rm and git push
copilot --allow-all-tools --deny-tool='shell(rm)' --deny-tool='shell(git push)'

# All reads, and writes to one file
copilot --allow-tool='read, write(.github/copilot-instructions.md)'

# Restricted session: explore, edit, commit — no internet, no subagents, no push
copilot --available-tools='bash,edit,view,grep,glob' \
  --allow-tool='shell(git:*)' --deny-tool='shell(git push)'
```

### Tool names (for `--available-tools` / `--excluded-tools`)

| Group | Tool names |
|-------|------------|
| Shell | `bash`/`powershell`, `list_bash`/`list_powershell`, `read_bash`/`read_powershell`, `stop_bash`/`stop_powershell`, `write_bash`/`write_powershell` |
| Files | `apply_patch`, `create`, `edit`, `view` |
| Agents | `list_agents`, `read_agent`, `task`, `write_agent` |
| Other | `ask_user`, `glob`, `grep` (or `rg`), `skill`, `web_fetch` |

---

## Approval prompts

Keys: `y` allow once, `n` deny once, `!` allow similar for the session, `#` deny similar for the
session, `?` details.

Full dialog options:

| Option | Persistence |
|--------|-------------|
| Once | None |
| This location | Saved to `permissions-config.json` for the Git root or cwd |
| Always | Config file |

Approving a tool "for the rest of the session" allows it in any form (approving `rm ./file` allows
`rm -rf ./*`).

Path access prompts can also grant a session-scoped read-only directory approval (release notes
only: v1.0.90; the docs say only that directory approvals are not restored on resume, as of
2026-12-20). URL prompts can approve every subdomain for the session; extension approval can be
granted once for all folders or for folders under the current location's parent; and Autopilot
asks before launching each extension (release notes only: v1.0.109, v1.0.120, v1.0.117; not in the docs as of 2026-12-20).

### Permission modes and resets

| Command | Effect |
|---------|--------|
| `/permissions default\|assisted\|allow-all\|show` | Switch or show mode. `assisted` attaches an LLM safety recommendation and can auto-approve acceptable requests. The allowing-tools page also documents `/permissions manual` (return to manual approval) and `/permissions` with no argument (pick from a list). Set `defaultPermissionMode` to `assisted` to start new interactive sessions in it |
| `--assisted-approval` (env `COPILOT_ASSISTED_APPROVAL=true`) | Assisted permissions for a non-interactive run (`-p`/`--prompt` or no terminal). When enabled it takes precedence over `--allow-all-tools` but not `--allow-all-paths` or `--allow-all-urls` |
| `/allow-all [off\|auto\|show]`, `/yolo` | Aliases for `/permissions allow-all` |
| `/permissions reset` | Clear in-memory approvals for this session |
| `/reset-allowed-tools` | Revert to startup flags **and** clear saved approvals for this location in `permissions-config.json` |

**Assisted permissions** (allowing-safe-commands page). Existing rules and human approvals are
evaluated first; for eligible requests a model decides whether to approve or to ask you. It does
not review other tool calls that enterprise rules require you to approve, or requests to bypass
the sandbox. In Autopilot and non-interactive runs, requests that still need approval are denied
and the explanation goes back to Copilot.

- Billing: the docs say each safety review is a separate model request that uses AI credits
  (unless you use your own provider); the v1.0.104 release notes say review calls count as agent
  requests, not separate premium requests (source conflict as of 2026-12-20, recorded not
  resolved).
- Enterprise `ask` rules: the docs say enterprise `ask` rules for shell commands, file reads and
  writes, and URLs can be satisfied by model approval; the v1.0.119 release notes say actions
  matching an explicit enterprise `permissions.ask` rule are not auto-approved (source conflict as
  of 2026-12-20, recorded not resolved). Treat enterprise `ask` rules as possibly auto-approved.
- Release notes only, none in the docs as of 2026-12-20: it can retry with another review model and
  reuse one-time approvals, and asks before SSH key installs, deploy keys and sudoers changes
  (v1.0.115); it can skip confirmation for deleting unchanged tracked files and for non-force pushes
  to eligible non-default branches (v1.0.118), and for eligible local commits containing only
  changes made by Copilot's file tools (v1.0.119); in plan mode a request to make changes is not
  treated as approval, and Git branch or tag changes follow normal shell approval (v1.0.117,
  v1.0.121); remote hosts you have not named need approval even for read-only commands (v1.0.123);
  and the `AUTO_APPROVAL` flag was removed, so only managed policy can disable the feature
  (v1.0.115; the managed `permissions.disableAssistedPermissionsMode` is documented).

---

## permissions-config.json

Saved "this location" approvals. Resolved from `--config-dir` (legacy), then `COPILOT_HOME`, then
`~/.copilot/` — only the first applicable directory is used. An extensionless legacy
`permissions-config` file is still honored if the `.json` file is absent. Don't edit while a
session is running; entries for paths that no longer exist are removed automatically.

**Location keys** (`locations` object) are absolute paths: the Git root (linked worktrees resolve
to the main repo root; submodules use their own directory) or the normalized cwd outside Git.

```json
{
  "locations": {
    "/Users/YOUR-USER/src/my-repo": {
      "tool_approvals": [
        { "kind": "commands", "commandIdentifiers": ["git:*", "npm test"] },
        { "kind": "write" },
        { "kind": "mcp", "serverName": "github-mcp-server", "toolName": null }
      ],
      "allowed_directories": ["/Users/YOUR-USER/src/shared-docs"]
    }
  }
}
```

| `kind` | Required fields | Meaning |
|--------|-----------------|---------|
| `commands` | `commandIdentifiers` | Shell command identifiers |
| `read` | — | Read requests (usually unnecessary; interactive reads are auto-approved) |
| `write` | — | File create/modify (path prompts still apply outside allowed dirs) |
| `mcp` | `serverName`, `toolName` | One MCP tool, or every tool when `toolName` is `null` |
| `mcp-sampling` | `serverName` | MCP sampling for one server |
| `memory` | — | Memory write and vote |
| `custom-tool` | `toolName` | Custom tool by exact name |
| `extension-management` | optional `operation` | Extension management (all ops if omitted) |
| `extension-permission-access` | `extensionName` | Extension access to permission-gated capabilities |

- Matching is literal — no regex or globs. Only a trailing `:*` in `commandIdentifiers` is special
  (`git:*` matches `git`, `git status`; not `gitea`). `git*` does **not** match `git status`.
- `allowed_directories` entries must be absolute, existing directories; they skip the path prompt
  but don't approve the operation itself.
- Not supported here: deny rules, ask rules, default modes, URL rules, tool filtering, or shared
  repo policy. Unknown fields may be dropped on the next write.

---

## Built-in safety checks

These apply independently of the permission flags above.

- **Command safety analysis.** Shell commands are analyzed before execution for patterns such as
  file deletion (`rm -rf`), system modification (`sudo`, `chmod 777`), network exfiltration (`curl`
  with sensitive paths), credential access (reading `.env` or SSH keys), and inline assignment of
  dangerous environment variables (`PATH=...`, `LD_PRELOAD=...`). High-risk commands show extra
  warnings and need explicit confirmation.
- **Environment variable denylist.** Inline assignment of variables that can run arbitrary code is
  blocked even in otherwise read-only commands: `LD_*` and `DYLD_*`; `GIT_CONFIG`,
  `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, and the `GIT_CONFIG_COUNT` / `GIT_CONFIG_KEY_*` /
  `GIT_CONFIG_VALUE_*` family; `GIT_EXTERNAL_DIFF`, `GIT_PROXY_COMMAND`; `PATH`, `BASH_ENV`, `ENV`;
  and `PAGER`, `GIT_PAGER`, `GIT_EDITOR`, `VISUAL`, `EDITOR`, `GIT_SSH`, `GIT_SSH_COMMAND`,
  `GIT_ASKPASS`, `BROWSER`, `GH_BROWSER`.
- **`web_fetch` SSRF protection.** Only `http://` and `https://` URLs are allowed. Loopback
  addresses, RFC 1918 private ranges, and cloud metadata endpoints (such as `169.254.169.254`) are
  blocked by IP-literal check and DNS pre-resolution. Redirects are followed up to 10 hops within a
  60-second budget, each hop re-validated; a redirect to a different origin needs permission. Set
  `COPILOT_WEB_FETCH_ALLOW_LOCALHOST=1` to let `web_fetch` reach `localhost` during development.
  With sandboxing on, requests are also checked against the sandbox network policy, so
  `sandbox.userPolicy.network.allowLocalNetwork` (default `false`) must be enabled too. Per the
  sandbox docs it lets `web_fetch` reach localhost but does not lift the restrictions on other
  private-network addresses.
- **Plan mode** (`/plan`) blocks edits, patches, and file-changing shell commands in the project
  workspace, including from delegated helper sessions, while still allowing Copilot to write its
  own plan workspace. The docs call it a safety net, not a guarantee: shell commands whose effect
  can't be determined in advance and calls to connected external/MCP tools are intentionally let
  through.
- The timeline shows whether you, Assisted Permissions, policy, or the unattended fallback made
  each permission decision, and `/allow-all` stays available during startup while enterprise policy
  is still resolving (release notes only: v1.0.96; not in the docs as of 2026-12-20).
- On macOS, scratch files under `/tmp` no longer trigger path prompts unless `--disallow-temp-dir`
  is set, and read-only shell auto-approval is stricter for heredocs, `case` statements and other
  constructs (release notes only: v1.0.111, v1.0.125; not in the docs as of 2026-12-20).

---

## Sandboxing

Restricts filesystem, network, and credential access for shell commands (and, by default, MCP and
LSP servers) even under `--allow-all`. Command sandboxing is available to all users via `/sandbox`
and `--sandbox` (release notes only: v1.0.93; not in the docs as of 2026-12-20).

| Mechanism | How |
|-----------|-----|
| Local sandbox | `/sandbox enable`, the `/sandbox` dialog, `sandbox.enabled: true`, or `--sandbox` (this session only; useful with `-p`). `--no-sandbox` disables it for this session only and is ignored when managed policy enforces sandboxing |
| Cloud sandbox | `copilot --cloud --experimental` — an interactive session in a GitHub-hosted, isolated environment. Documented as public preview and experimental; org/enterprise access is off by default |

Backends (via Microsoft eXecution Container): Seatbelt (macOS), Bubblewrap (Linux), ProcessContainer
(Windows). Linux needs Bubblewrap 0.5.0+ and `slirp4netns` on `PATH`; macOS 15 or later is the
tested baseline; Windows needs Windows 11 25H2 with KB5124010 or later, or 26H1 with KB5124006 or
later, with the BaseContainer tier of ProcessContainer. On an unsupported
host a saved preference is turned off for the session with a notice, and `/sandbox enable` is
refused.

`/sandbox` subcommands: `config` (or bare `/sandbox`, opens the General / Credentials / Filesystem /
Network dialog), `status`, `policy [COMMAND]` (effective policy with grant sources; a command shows
its dev-tool access without running it), `enable`, `disable`, `enable session`, `disable session`,
and `ca [create|trust|rotate|remove]`
for the proxy certificate authority. The dialog's **General** tab has separate options for enabling
sandboxing for the current session and for setting the default for new sessions; changing either
leaves the other unchanged. `/sandbox enable session` and `/sandbox disable session` change
sandboxing for the current session without changing the saved default. Outside a session: `copilot sandbox ca
status|create|trust|rotate|remove`. Run `copilot help sandbox` for the full reference.
Release notes only, none in the docs as of 2026-12-20: `/sandbox policy` also shows the GitHub
account `gh` uses and extra CA certificate paths (v1.0.115, v1.0.118); `/sandbox` edits
per-platform filesystem rules (v1.0.124) and macOS Mach service lookup and registration rules by
name or prefix (v1.0.115, v1.0.125); and a `Sandbox extensions` setting exists (v1.0.106).

### Defaults and bypass

- Read/write to the working directory; in a Git repo also read/write to `.git` and read access to
  the rest of the repository. "Allow dev tool access" (default on) adds read access to toolchain
  directories and some shared caches.
- **Tool directory grants:** for each sandboxed command the CLI grants **read-only** access to
  every absolute, existing directory on `PATH` and in named toolchain variables (single directories
  such as `JAVA_HOME`, `GOROOT`, `DOTNET_ROOT`, `PYENV_ROOT`, `VIRTUAL_ENV`, `CONDA_PREFIX`,
  `RUSTUP_HOME`, `VCPKG_ROOT`, and path lists such as `GOPATH`, `NODE_PATH`, `PYTHONPATH`,
  `PSModulePath`). Relative paths, missing paths, filesystem roots, and system-critical locations
  (for example `/bin`, `/usr/bin`, `/proc`, `/sys`, `/dev`) are excluded. A symlink's target is not
  added automatically — grant the real target if access through a link is blocked. Run
  `/sandbox policy` (optionally with a command) to see the resolved grants by source.
- **Allow sandbox bypass** (default on): when a command is blocked, the CLI prompts to re-run it
  outside the sandbox. Approval covers that attempt; the prompt can also disable sandboxing for the
  rest of the session. A bypass removes only Copilot's sandbox limits, not your OS permissions.
  Detached (backgrounded) commands can't be sandboxed and prompt before they start.
- Sandbox settings are user-level or enterprise-managed. Repository settings files can't set them.
- Sandboxed shells withhold an ambient `GITHUB_TOKEN` unless it is explicitly configured (release
  notes only: v1.0.92; not in the docs as of 2026-12-20).
- `readwritePaths` keeps Git configuration and hooks read-only, and existing repository settings
  files stay read-only to sandboxed commands in writable worktrees; `allowDevToolAccess` covers more
  developer caches (Azure CLI config, Hugo and Go caches, `npm_config_cache`, Swift, Bun, Windows
  `pip.ini`) (release notes only: v1.0.106-v1.0.120; not in the docs as of 2026-12-20).

### User sandbox settings (`settings.json`)

| Key | Default | Purpose |
|-----|---------|---------|
| `sandbox.enabled` | `false` | Sandbox shell, MCP/LSP servers, and built-in file and web tools |
| `sandbox.allowBypass` | `true` | Allow prompting to re-run a blocked command outside the sandbox |
| `sandbox.auth.git` / `sandbox.auth.gh` | `true` | Provide Git / `gh` credentials inside the sandbox as placeholders; the local proxy supplies the real credentials only in HTTPS requests to approved destinations (renamed from `sandbox.gitAuth` / `sandbox.ghAuth`; old keys are ignored) |
| `sandbox.credentials.envVars` | unset | Mask environment variables: `{ "NAME": { "injectHosts": ["api.example.com"] } }`. Processes get placeholders; the local proxy supplies the real value only in HTTPS headers to those hosts. Needs sandboxing on; the variable must be non-empty in the launching environment and must not be listed in `--secret-env-vars` |
| `sandbox.userPolicy.network.allowLocalNetwork` | `false` (see below) | Host-local access, such as local development servers; private IP ranges follow outbound and host rules instead. Effect varies by OS. Windows proxying and host rules require `true` |
| `sandbox.userPolicy.network.allowedHosts` | `[]` | Hostnames, IPs, IPv4 or IPv6 CIDR blocks (`10.0.0.0/8`, `fd00::/8`), `*.example.com` (subdomains only), or `*`; no URLs or ports; not in server-managed settings files. A non-empty list blocks unmatched hosts (localhost and loopback are added automatically when outbound and local network are both on) |
| `sandbox.userPolicy.network.blockedHosts` | `[]` | Same entry forms, CIDR included. Always beats `allowedHosts`, including CIDR denials against allowed hostnames' resolved addresses; denying a domain denies its subdomains |
| `sandbox.userPolicy.network.proxy` | unset | `url` (no embedded credentials), optional `username`/`password`. Literal passwords use the OS credential store when available (local file fallback); a whole-field `${VAR}`/`$VAR` env reference is allowed. Host rules and the proxy are inactive when outbound access is off |
| `sandbox.userPolicy.network.extraCaCertificates` | unset | Absolute paths to public CA PEM files the local proxy and supported sandboxed processes trust in addition to system roots. Managed paths add to the user's list and cannot be removed by the user |
| `sandbox.userPolicy.filesystem.deniedPaths` | `[]` | Denied paths. If the host can't enforce them (older Windows), the command fails rather than running with weaker protection |
| `sandbox.userPolicy.seatbelt.keychainAccess` | `false` | macOS only; `settings.json` only (not in `/sandbox` or `/settings`) |

Release notes only, none in the docs as of 2026-12-20: `sandbox.userPolicy.filesystem.enumeratePaths`
(v1.0.108), `sandbox.userPolicy.capabilities` (`[]` opts out of Windows package queries, v1.0.115),
`sandbox.userPolicy.seatbelt.extraMachLookups` (v1.0.115), and `sandbox.userPolicy.filesystem.platforms`
(per-OS filesystem rules, v1.0.124).

With no proxy set in sandbox settings, the local proxy takes its upstream proxy from the first
non-empty of `HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY` on the host (only `http://` and `https://`
proxies, not `socks5`). A host `NO_PROXY` match bypasses only that inherited upstream proxy; the
local proxy still applies your host rules. A proxy set in sandbox settings ignores `NO_PROXY`.

**Unresolved: local-network default.** The v1.0.99 release notes, and the CLI section of the
"Configuring local sandbox settings" page, say **Allow local network** is on by default. The
settings reference still lists `allowLocalNetwork` as `false` (source conflict as of 2026-12-20,
recorded not resolved). Run `/sandbox policy` to read the effective policy instead of assuming
either.

On macOS and Linux the sandbox blocks direct connections so programs cannot avoid the local proxy;
on Windows it relies on programs honoring the proxy settings. On macOS, localhost is reachable
through the local proxy (release notes only: v1.0.112; not in the docs as of 2026-12-20).

The `/sandbox` settings dialog suggests environment variables that may hold secrets and lets you
add masking hosts before saving. Masking applies to commands, local MCP servers, and language
servers inside the sandbox; Git and `gh` authentication are masked automatically while
`sandbox.auth.git`/`sandbox.auth.gh` are on.

Managed policy can force sandboxing on as a floor that users can only tighten. With the managed
`sandbox.failIfUnavailable: true` (plus `sandbox.enabled: true`) the CLI blocks model and tool
execution when the sandbox can't be established. If a managed floor permits bypass, `/sandbox
disable` turns sandboxing off for the current session only.

### Bypass and Windows details

- **Bypass prompt.** A synchronous command blocked by the sandbox's filesystem or network policy
  prompts to re-run outside the sandbox with no model round-trip. The prompt also offers to disable
  sandboxing for the rest of the session; that does not change the saved `sandbox` setting, and
  `/new` sandboxes commands again. A blocked `EPERM`/`EACCES` result naming a sandbox-blocked path
  offers the same re-run.
- **Windows denial capture.** On supported Windows hosts a blocked interactive command escalates in
  one prompt: first a re-run that records instead of blocking file and process access (network
  policy still applies), then a full bypass only if it is still blocked.
- **`web_fetch`.** With sandboxing on, a URL blocked by the sandbox network policy fails fast
  without a permission prompt; if the proxy simply can't reach the URL and bypass is allowed, the
  tool prompts to retry outside the sandbox.

---

## Restricting allow-all

`permissions.disableBypassPermissionsMode` (user settings, server-managed, or MDM):

- `"disable"` — suppresses `--allow-all-tools`, `--allow-all-paths`, `--allow-all-urls`,
  `--allow-all`, `--yolo`, and `/permissions allow-all` (`/allow-all`, `/yolo`).
- `"allow-auto-only"` — blocks full allow-all but permits assisted approval.
- Unrecognized values fail closed to `"disable"`.
- Managed `permissions.disableAssistedPermissionsMode: true` prevents users enabling assisted
  permissions without disabling bypass mode (enterprise managed settings reference). The docs
  describe assisted permissions as a standard mode, not an experimental one (it left experimental
  mode in v1.0.104). Managed policy can keep sessions in Manual Approval mode, a policy warning is
  shown when startup bypass flags are suppressed by managed settings (release notes only: v1.0.94;
  not in the docs as of 2026-12-20), `--yolo`/`--allow-all` warn when bypass mode is disabled, and ACP clients respect
  `disableBypassPermissionsMode` (release notes only: v1.0.110, v1.0.115; not in the docs as of 2026-12-20).

## Managed permission rules (administrators)

MDM/server managed `permissions` may contain `deny`, `ask`, and `allow` arrays. (v1.0.97 release
notes: in `/config`, managed permission rules are read-only and hidden unless your organization
set them.)

```json
{
  "permissions": {
    "deny": ["Shell(rm -rf *)", "Domain(*.evil.example)"],
    "ask": ["Shell(git push *)"],
    "allow": ["Read(**)"]
  }
}
```

Rule families: `Bash(...)`/`Shell(...)`, `PowerShell(...)`, `Read(...)`, `Edit(...)`/`Write(...)`
(also cover shell redirections and `sed -i`), `Domain(...)`. Deny beats ask beats allow; when any
list is set, unmatched operations default to ask.

### Domain boundary (`limitTo`)

A managed `permissions.limitTo` array of `Domain(...)` entries is a closed-world allowlist for
agent network requests:

```json
{ "permissions": { "limitTo": ["github.com", "*.github.com"] } }
```

- The docs say only `Domain(...)` entries are supported, but their own example (shown above) lists
  bare hosts, and `deny`/`ask`/`allow` rules use `Domain(...)`. The accepted entry form isn't
  verified here; test a policy before deploying it, because an invalid entry is enforced as an
  empty list and denies every domain request.
- Requests to domains outside the list are denied without prompting; user rules, saved approvals,
  and allow-all modes can't widen it. URLs found in shell commands count as `Domain` requests.
- It doesn't restrict `shell`, `read`, or `write` by itself. `deny` still wins; `ask`/`allow` only
  refine requests already inside the boundary.
- An empty list denies every domain request; an invalid list or entry is enforced as empty. Across
  managed sources it is an intersection.
