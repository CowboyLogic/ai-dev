# V2 Providers and Models Reference

Sources: <https://opencode.ai/v2/docs/providers/>, <https://opencode.ai/v2/docs/models/>,
<https://opencode.ai/v2/docs/cli/providers/>.

## Credentials

Connect first, then pick a model:

```text
/connect
/models
```

```bash
opencode auth login                      # interactive picker
opencode auth login anthropic --method key
opencode auth list
opencode auth switch anthropic work      # switch active saved account
opencode auth logout anthropic work
(umask 077; rm -f creds.json; opencode auth export > creds.json)   # stored credentials, INCLUDING SECRETS
opencode auth import creds.json          # import a file produced by `auth export` (reads stdin when omitted)
```

`auth export` takes an optional integration ID or name (all integrations when omitted). `auth import` needs a file
argument or piped stdin (`opencode auth export | opencode auth import`). Both appear in `opencode auth --help` on
2.0.27; the 2.2.5 CLI docs now show both. Treat the exported file as a secret and delete it after use. Create it owner-only
(the `umask 077` above): a plain `>` uses the caller's umask, often `022`, which makes the file world-readable. The
`rm -f` matters on a rerun, because redirecting onto an existing file keeps that file's mode.

Saved keys and OAuth tokens live in the server's SQLite database (usually `~/.local/share/opencode/opencode.db`;
`opencode debug paths db` prints it). V2 imports the legacy `auth.json` once and never writes back to it. Never
edit the database — use `/connect` or `opencode auth`.

Environment credentials must reach the **server process**:

```bash
opencode service set env ANTHROPIC_API_KEY sk-ant-...   # shared background server (restarts it)
ANTHROPIC_API_KEY=sk-ant-... opencode --standalone      # private server
```

A saved account takes precedence over an environment connection.

## Provider entry

The `providers` map (plural) is keyed by the provider ID used in model references (`acme/qwen3-coder`).

```jsonc
{
  "providers": {
    "acme": {
      "name": "Acme",
      "env": ["ACME_API_KEY"],
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "https://llm.acme.example/v1" },
      "headers": { "X-Gateway-Tenant": "engineering" },
      "body": { "metadata": { "application": "opencode" } },
      "models": {
        "qwen3-coder": { "name": "Qwen 3 Coder" },
      },
    },
  },
}
```

| Field | Purpose |
|-------|---------|
| `name` | Display name |
| `env` | Ordered env var names that can supply the credential |
| `package` | Runtime provider package |
| `canonical` | Built-in provider ID whose catalog defaults this provider inherits |
| `compatibility` | Request/response compatibility defaults inherited by every model of the provider; a model's `compatibility` overrides individual fields (see [Compatibility](#compatibility)) |
| `settings` | Typed OpenCode controls and JSON options passed to the package (e.g. `baseURL`, `apiKey`); package-specific |
| `headers` | String HTTP headers on every request |
| `body` | JSON merged into every request body |
| `models` | Models to add or override, keyed by OpenCode model ID |

Other documented `settings` keys: `cache.ttl`, `cache.warming` (see [Cache lifetime](#cache-lifetime)), `tls` (see [Client certificates](#client-certificates)), `transport` (`"websocket"` \| `"http"` for OpenAI, xAI, supported Azure
Responses), `compaction.type` (`"native"` \| `"summary"`), plus provider-specific keys below.

## Packages

Native packages:

```text
@opencode/ai/providers/openai            @opencode/ai/providers/openai/chat
@opencode/ai/providers/openai/responses  @opencode/ai/providers/openai-compatible
@opencode/ai/providers/openai-compatible/responses
@opencode/ai/providers/anthropic         @opencode/ai/providers/anthropic-compatible
@opencode/ai/providers/google            @opencode/ai/providers/google-vertex
@opencode/ai/providers/google-vertex/gemini   @opencode/ai/providers/google-vertex/chat
@opencode/ai/providers/google-vertex/responses @opencode/ai/providers/google-vertex/messages
@opencode/ai/providers/azure             @opencode/ai/providers/azure/chat
@opencode/ai/providers/azure/responses   @opencode/ai/providers/amazon-bedrock
@opencode/ai/providers/amazon-bedrock/mantle   @opencode/ai/providers/amazon-bedrock/mantle/chat
@opencode/ai/providers/amazon-bedrock/mantle/responses
@opencode/ai/providers/openrouter        @opencode/ai/providers/xai
```

Also accepted: an npm package (`@acme/opencode-provider`) or an absolute `file://` URL. When migrating a V1 `npm`
AI SDK package, the migration guide shows the `aisdk:` prefix (`"package": "aisdk:@ai-sdk/openai-compatible"`).

> [!NOTE]
> The providers/models pages use `@opencode/ai/providers/openai-compatible` for new OpenAI-compatible providers,
> while the migration guide converts V1 `npm` values to `aisdk:@ai-sdk/...`. Both forms appear in official docs;
> prefer the native package for new configs.

## Models

```jsonc
{
  "model": "openai/coding-default",
  "providers": {
    "openai": {
      "models": {
        "coding-default": {
          "modelID": "gpt-5.2",
          "name": "Coding default",
          "capabilities": { "tools": true, "input": ["text", "image"], "output": ["text"] },
          "limit": { "context": 200000, "output": 32000 },
          "settings": { "reasoningEffort": "medium" },
          "variants": [
            { "id": "fast", "settings": { "reasoningEffort": "low" } },
            { "id": "deep", "settings": { "reasoningEffort": "high" } },
          ],
        },
        "legacy-model": { "disabled": true },
      },
    },
  },
}
```

| Field | Purpose |
|-------|---------|
| `modelID` | ID sent to the provider (map key is the OpenCode ID) |
| `name` | Display name |
| `family` | Grouping |
| `package` | Per-model runtime override |
| `settings` / `headers` / `body` | Per-model request options |
| `type` | What the model produces: `chat` (default), `decision`, `image`, `video`, `realtime`, `embedding`, or `transcription` (2.4.5 docs); only chat models are offered for sessions (2.2.0), and realtime models that answer in speech are offered for voice. A transcription model names its protocol in `package`, such as `@opencode/ai/protocols/openai-transcription` |
| `releaseDate` | `YYYY-MM-DD` or `YYYY-MM` |
| `capabilities` | `tools`, `input`, `output` media types, `freeform` tool-input formats, temperature support, and `reasoning` controls (see below) |
| `compatibility` | Per-model overrides of the provider's `compatibility` (see [Compatibility](#compatibility)) |
| `variants` | **Array** of `{ id, settings?, headers?, body? }` |
| `cost` | Input/output and optional `cache.read`/`cache.write` per million tokens |
| `limit` | `context`, `input`, `output` |
| `disabled` | Hide from selection |

`capabilities.freeform` (2.3.0) lists the freeform tool-input formats the model's API accepts (`text`, `regex`, `lark`; other names from
models.dev are ignored). It is absent or empty by default, which means JSON tools only; set it to `[]` on a model if a proxy
in front of it rejects freeform tools.

`capabilities.reasoning` (2.2.x docs, models.dev v2 shape) replaces the model's reasoning variants; variants listed in
`variants` still apply on top. Fields: `supported` (`false`, or `true` without controls, adds no variants), `toggle`
(adds a `none` variant that turns reasoning off), `effort` (levels to offer; `default` keeps the provider default and
adds no variant), and `budget` (`min`/`max` thinking tokens, ignored when `effort` is set).

Unknown models default to tools on, text+image in, text out, 200,000 context, 32,000 output — set real values.
Options apply provider → model → variant; `settings` and `body` deep-merge, arrays/scalars replace, headers match
case-insensitively.

## Timeouts

Requests wait up to five minutes for response headers and up to fifteen minutes between streamed chunks. The 2.0.28
release notes raised the default streamed-chunk timeout from 5 to 15 minutes; the 2.0.29 providers docs page still said
five, and the 2.2.5 page says fifteen, so the conflict is resolved in favor of 15 minutes. Set these on the provider's `settings` (provider-wide; not per model or variant), in milliseconds, or `false`
to disable a limit:

```jsonc
{ "providers": { "anthropic": { "settings": { "headerTimeout": 600000, "chunkTimeout": false } } } }
```

| Setting | Default | What it limits |
|---------|---------|----------------|
| `headerTimeout` | 5 minutes (10 minutes for Gemini and DeepSeek models since 2.4.4) | Wait for response headers |
| `chunkTimeout` | 15 minutes since 2.0.28 (30 minutes on a WebSocket transport, where it bounds the gap between frames) | Gap between streamed chunks |
| `timeout` | none | The whole request, from send until the response completes |

A request that exceeds a limit fails with a transport error; OpenCode retries a timed-out request up to three times.

## Compatibility

`compatibility` adjusts how OpenCode talks to an OpenAI-compatible or otherwise non-standard endpoint. Set it on a
provider to apply to all its models, or on a model to override single fields. Fields (from the 2.0.29 config schema, re-checked against the 2.2.5 docs):

| Field | Values | Purpose |
|-------|--------|---------|
| `reasoningField` | `reasoning`, `reasoning_content`, `reasoning_text`, or a custom string | Field that carries reasoning text |
| `requireReasoning` | boolean | Require every assistant message to include its reasoning field, even when empty |
| `maxTokensField` | `max_completion_tokens` \| `max_tokens` | Request field that carries the output limit; detected from the provider and `baseURL` when unset (OpenAI-compatible chat protocol) |
| `requireFinishReason` | boolean | OpenAI-compatible chat: a stream that ends without `finish_reason` is an error (default `true`); set `false` for endpoints that omit it |
| `requireAssistantAfterTool` | boolean | OpenAI-compatible chat: append a `Done.` assistant message when the last message is a tool result (default on only for Mistral) |
| `supportsPromptCacheKey` | boolean | Send a prompt cache key (V1 `options.setCacheKey` migrates here) |
| `streamUsage` | boolean | OpenAI-compatible chat: request token usage with `stream_options.include_usage` (default `true`); set `false` for providers that reject `stream_options` (2.1.0) |
| `mediaInput` | `assets` \| `state` \| `root` | System One decision requests: where images and other media go |
| `cacheFormat` | `anthropic` \| `alibaba` | Prompt-cache marker syntax the endpoint accepts |
| `requireSignature` | boolean | Anthropic Messages: drop prior thinking blocks that have no signature; `false` sends them back with an empty signature for compatible endpoints that accept unsigned thinking. Unset defaults to `false` for the Moonshot, MiniMax, Alibaba, and Z.AI Coding Plan provider packages and some gateways (2.4.5 docs and release notes) |
| `supportsThinkingBlockBinding`, `supportsEffortUpdates`, `supportsSystemUpdates` | boolean | **Model-only**; override model-ID detection. `supportsSystemUpdates` (Anthropic Messages; unset detects Claude Opus 4.8 and Claude 5 and later) sends system messages added mid-conversation as native system messages instead of wrapping them in the next user turn (2.4.5 docs) |

`cacheFormat` is for Claude models behind an OpenAI-compatible proxy such as LiteLLM, where OpenCode cannot tell that
Anthropic-style `cache_control` breakpoints are needed. It marks the last tool definition, the system prompt, and the
latest message with `cache_control: { "type": "ephemeral" }` (the endpoint's default five-minute lifetime).
`alibaba` uses the same markers but skips tool definitions. Routes known to need breakpoints, such as Anthropic, get
them automatically.

```jsonc
{
  "providers": {
    "litellm": {
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "https://litellm.example.com/v1" },
      "models": {
        "claude-sonnet-5": { "compatibility": { "cacheFormat": "anthropic" } },
      },
    },
  },
}
```

## Cache lifetime

OpenCode sends no cache lifetime by default, so each provider uses its own (five minutes on Anthropic). Set
`settings.cache.ttl` on a provider or model to request another one; a model setting overrides the provider setting
(2.3.0 docs; the 2.2.6 schema already defined it, and the warming defaults depend on it):

```jsonc
{
  "providers": {
    "anthropic": {
      "settings": { "cache": { "ttl": "1h" } },
      "models": { "claude-haiku-5-5": { "settings": { "cache": { "ttl": "5m" } } } }
    }
  }
}
```

`ttl` is a number and a unit (`ms`, `s`, `m`, `h`, `d`) and is sent as given, so use a value the provider accepts:
Anthropic Messages takes `"5m"` and `"1h"` as `cache_control.ttl`; Bedrock Converse sets `ttl` on each `cachePoint`
(older Claude models that cache only five minutes ignore `"1h"`); OpenAI Chat and Responses send `"24h"` as
`prompt_cache_retention` and other values as `prompt_cache_options.ttl`. Providers that cache automatically, such as
Gemini, ignore it. A longer lifetime usually costs more to write (Anthropic charges 2x the input price for a one-hour
write and 1.25x for a five-minute one). `interval: "auto"` in [warming](config-schema.md#warming) times its requests from
this lifetime. Warming itself can also be set here with `settings.cache.warming`.

## Client certificates

`settings.tls` on a provider presents a client certificate to a gateway that requires mutual TLS (2.3.0 docs and release
notes):

```jsonc
{
  "providers": {
    "company": {
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": {
        "baseURL": "https://llm.company.example/v1",
        "tls": { "cert": "{file:/etc/company/client.pem}", "key": "{file:/etc/company/client.key}", "passphrase": "{env:CLIENT_KEY_PASSPHRASE}" }
      }
    }
  }
}
```

`cert` and `key` are PEM text (use `{file:...}`; a file that cannot be read leaves `tls` unset); `passphrase` is only for an
encrypted key. It works on the Bun and Node builds, not on Cloudflare Workers. Every model request of that provider
presents it (chat, compaction, image and decision models) over HTTP rather than WebSockets, and such requests do not
follow redirects. Webfetch, remote MCP servers and plugin installs do not present it.

## Request encoding

`settings.encoding` compresses HTTP request bodies with `"zstd"` or `"gzip"`, or sends plain JSON with `"none"`. Set it
on a provider, model, or variant; the most specific value wins. Only enable an encoding the endpoint decodes: most
providers and gateways reject compressed bodies. OpenAI defaults to `"zstd"` when signed in with ChatGPT and no custom
`baseURL` is configured; API keys send plain JSON. WebSocket messages are unaffected (2.0.28 release notes and the
2.0.29 providers page).

```jsonc
{ "providers": { "openai": { "settings": { "encoding": "none" } } } }
```

## Model references

```text
openai/gpt-5.2
openai/gpt-5.2#high
openrouter/anthropic/claude-sonnet-4.5#high
```

Provider ends at the first `/`; model may contain `/`; `#variant` is optional; IDs are case-sensitive. Root, agent,
and command `model` fields also accept `{ "providerID": "...", "model": "..." }`. The root `model` does **not**
retain a variant — select variants per run (`opencode run --model x/y#high`), agent, or command.

## Provider recipes

### Endpoint override (keep the catalog provider)

```jsonc
{ "providers": { "anthropic": { "settings": { "baseURL": "https://llm-proxy.example.com/anthropic" } } } }
```

### Amazon Bedrock

```jsonc
{ "providers": { "amazon-bedrock": { "settings": { "profile": "work", "region": "us-west-2" } } } }
```

A profile, `AWS_PROFILE`, `AWS_ACCESS_KEY_ID`, web identity token file, or container credential URI activates the
provider — a region alone does not. Region falls back to `AWS_REGION`, `AWS_DEFAULT_REGION`, then `us-east-1`.
VPC endpoint: `settings.baseURL`. Bedrock API keys use `AWS_BEARER_TOKEN_BEDROCK`.

### Google Vertex

```jsonc
{ "providers": { "google-vertex": { "settings": { "project": "my-project", "location": "us-central1" } } } }
```

Auth via ADC (`gcloud auth application-default login` or `GOOGLE_APPLICATION_CREDENTIALS`). Since 2.0.26 `/connect` →
Vertex also offers **Google Cloud credentials (gcloud auth or environment)**, which uses ADC and lets you pick or
enter the project and location, and ADC also works when `CLOUDSDK_CONFIG` points to a custom gcloud configuration
directory (release notes only: 2.0.26, 2.0.27; not in the docs as of 2026-12-20). Project env
fallback:
`GOOGLE_VERTEX_PROJECT`, `GOOGLE_CLOUD_PROJECT`, `GCP_PROJECT`, `GCLOUD_PROJECT`. Location fallback:
`GOOGLE_VERTEX_LOCATION`, `GOOGLE_CLOUD_LOCATION`, `VERTEX_LOCATION`, default `global` since 2.6.x (the docs say it serves the most models; `us-central1` through 2.5.1). One `google-vertex` ID
covers Gemini, Anthropic, and OpenAI-compatible Vertex models; `google-vertex-anthropic` is rejected in V2.

### Azure

```jsonc
{ "providers": { "azure": { "settings": { "resourceName": "my-models" } } } }
```

Or `AZURE_RESOURCE_NAME` (legacy `AZURE_COGNITIVE_SERVICES_RESOURCE_NAME`). Entra ID via `az login`, then choose
Microsoft Entra ID (Azure CLI) in `/connect`; it uses the account selected in the Azure CLI, so select a tenant and
subscription explicitly (`az login --tenant`, `az account set --subscription`) for another one. A resource name
entered when connecting is saved with the connection and takes precedence over configuration; connect again to
change it. The V1 ID `azure-cognitive-services` is rejected — use `azure`.

**Deployments.** Azure serves a model only through a deployment, so OpenCode lists your resource's deployments in
the background (after startup, connecting, and switching accounts) and shows those instead of the whole catalog.
The whole catalog stays available until the list loads or if it fails. Deployment names become lowercase model IDs
(`azure/gpt-production`); a deployment named after its model (`gpt-5-mini`) keeps the catalog ID. Restart OpenCode
or connect again to pick up a new deployment. A custom `settings.baseURL` keeps the catalog.

Configure a deployment explicitly when its model is not in the catalog (a fine-tuned model), or to map a model ID to
a deployment yourself; explicitly configured models are always kept:

```jsonc
{ "providers": { "azure": { "models": { "gpt-5-mini": { "modelID": "gpt-production" } } } } }
```

### ChatGPT sign-in

`/connect` → OpenAI → **Sign in with ChatGPT** (or a legacy **Codex** method) uses a ChatGPT Plus or Pro plan instead of
an API key; usage counts against the plan, so these models show no cost. OpenCode follows Codex's default input limits: 272,000 tokens for Astra and models before GPT-6.1, and 500,000 for other GPT-6.1
and newer models (2.6.x docs). Direct OpenAI API keys use the 500,000-token window for GPT-6.1 and newer Sol and Terra models,
and OpenAI's long-context API rates still apply above 272,000 input tokens. For other GPT API models and providers such as Zen and
OpenRouter, OpenCode caps input at the first context length where the provider's catalog prices increase; models with no recorded
price increase, such as GPT-4.1, keep their catalog limits. Claude models above 432k cap at 432,000 tokens across all providers,
auto-compacting near 367,200 (release notes: 2.6.0, and the built-in plugin `opencode.provider.claude-context-caps` in the 2.6.6 source; not in the docs as of 2026-12-20). The docs show only the OpenAI opt-out: `{ "plugins": ["-opencode.provider.openai-context-caps"] }` (2.1.4; the `-` prefix turns off a
built-in plugin). To lift the Claude cap too, also list `"-opencode.provider.claude-context-caps"`.

### Claude Agent

Added in 2.2.3. The 2.2.5 `claude-agent` docs page is marked `noindex`, so it is reachable by URL but not indexed.
Claude Code runs the model call on the OpenCode server's machine; OpenCode keeps tools, permissions, compaction,
subagents, `AGENTS.md`, skills, and MCP instructions. Install Claude Code 2.1.248 or later, run `claude auth login`,
then pick **Claude Agent** in `/connect` (or `opencode auth login claude-agent`) and choose a model; effort levels are
variants such as `claude-agent/opus#high`. OpenCode finds `claude` on `PATH`; `OPENCODE_CLAUDE_PATH` on the server
overrides it (`opencode service set env OPENCODE_CLAUDE_PATH /opt/claude/bin/claude`).

Settings on the `claude-agent` provider (or a model) pass to Claude Code and override the same shell variables:
`settings.baseURL` → `ANTHROPIC_BASE_URL`, `settings.apiKey` → `ANTHROPIC_API_KEY`, `settings.authToken` →
`ANTHROPIC_AUTH_TOKEN`, `settings.headerTimeout` → `API_TIMEOUT_MS`, `settings.chunkTimeout` →
`CLAUDE_STREAM_IDLE_TIMEOUT_MS`, `headers` → `ANTHROPIC_CUSTOM_HEADERS`, `body` → `CLAUDE_CODE_EXTRA_BODY`,
`settings.configDir` → `CLAUDE_CONFIG_DIR` (2.4.0: a Claude config folder other than the default; on the provider it may be a
list of folders, and a chat moves to the next account when one hits its usage limit; on a model it selects that account).
With Claude Agent connected, `websearch.provider: "claude-agent"` runs Claude Code's WebSearch (2.4.0, see
[config-schema.md](config-schema.md#web-search)).

Limits from the docs: not available in remote workspaces; your Claude Code settings, `CLAUDE.md`, hooks, MCP servers,
skills, and memory are not loaded; Claude Code's system prompt replaces OpenCode's built-in prompt (custom agent
prompts still apply); temperature, top-p, top-k, seed, and stop sequences are unsupported; plugin `http.request` and
`http.response` hooks do not run. Cost shown follows the Claude Code login (none for a subscription). This skill did
not run it.

A provider's `identity` names an `identities` entry whose token is sent as a bearer token (no flag since 2.6.0; see
[config-schema.md](config-schema.md#top-level-fields) and the enterprise page's "Company sign-in"). `azure` and `google-vertex` may
name one too (2.6.x docs, with Microsoft Entra and Google Workspace examples; the Entra app registration, the `az` and `gcloud`
commands, and Workforce Identity Federation were not tested upstream), and `{identity:<id>}` in `headers` sends the token in another header.

A `timeout` set on a provider applies to every request since 2.4.0, including image, video, speech, transcription,
embedding, and compaction requests, which could previously hang on a stalled provider (release notes only: 2.4.0;
not in the docs as of 2026-12-20; the docs say `settings.timeout` bounds the whole request).

### GitHub Copilot

Device OAuth only: `/connect` → GitHub Copilot → GitHub.com or GitHub Enterprise → `/models`. Needs Copilot Chat access.
Since 2.4.0 OpenCode no longer reads `GITHUB_TOKEN` for Copilot: set `COPILOT_GITHUB_TOKEN` or sign in with OAuth. Since
2.5.0 the Copilot model list also loads for `COPILOT_GITHUB_TOKEN` connections, and Copilot Auto has Efficiency, Balance,
and Intelligence variants (release notes only: 2.4.0, 2.5.0; not in the docs as of 2026-12-20; the docs describe only device OAuth).

### LiteLLM

On by default since 2.6.0 (the `litellm` flag is gone). `/connect` → LiteLLM
offers **Sign in with LiteLLM** (browser PKCE sign-in, LiteLLM v1.99.0 or later; SSO needs a LiteLLM Enterprise license beyond 5
users) or **LiteLLM API key**. Set the proxy once with `providers.litellm.settings.baseURL` (with or without `/v1`) in the
system config, or provide `LITELLM_API_KEY` or `LITELLM_PROXY_API_KEY` and `LITELLM_BASE_URL` or `LITELLM_PROXY_URL` to the
server. OpenCode reads `/v1/model/info` (falling back to `/v1/models`, which gives limits but no capabilities) and adds the
chat models with limits, tool, image and PDF support, reasoning efforts and prices; non-chat models are left out, tools and
images stay off unless LiteLLM reports them, and Claude models get Anthropic cache breakpoints. The list refreshes every 10
minutes. Override or `disabled: true` a discovered model under `models`. To make it the only provider, add `provider.use`
policies (deny `*`, allow `litellm`). For company sign-in through LiteLLM's JWT auth, name an identity on the provider (enterprise page, "AI gateways").

### Kong AI Gateway

On by default since 2.6.0 (2.6.x docs). Point OpenCode at a Kong route that runs the AI Proxy or AI Proxy Advanced plugin in its default OpenAI
format; use the route URL as Kong serves it, without `/chat/completions`. `/connect` → Kong AI Gateway asks for the route URL (skipped when config
or `KONG_BASE_URL` sets it) and a key (or `KONG_API_KEY`), sent in the `apikey` header that Kong's key-auth plugin reads; for a route whose
`key_names` name another header, set that header in `headers` instead. Kong has no model-list endpoint: when a route answers
`GET <route>/models` with an OpenAI list OpenCode adds those models and refreshes them every 10 minutes, otherwise list the model IDs under
`models` (limits and capabilities come from models.dev for known IDs; configured values win). Raise the AI Proxy plugin's
`max_request_body_size` (8 KB default in Kong 3.9) for coding agents. For a route behind Kong's OpenID Connect plugin, set the provider's
`identity`.

### Portkey and Bifrost gateways

Both are experimental and may change in any release (2.6.0 docs): on in dev builds, in releases turn on with `experimental.portkey: true` or
`experimental.bifrost: true` (or `OPENCODE_FLAGS=portkey` / `bifrost`).

- **Portkey:** `/connect` → Portkey with an API key (gateway URL empty for Portkey Cloud, or a self-hosted gateway, with or without `/v1`), or
  `PORTKEY_API_KEY` and `PORTKEY_BASE_URL`. The key goes in `x-portkey-api-key` and as a bearer token. OpenCode lists the workspace's Model
  Catalog from `/v1/models` by full ID such as `portkey/@openai-prod/gpt-4o`, taking limits, capabilities, and prices from models.dev
  (the key needs the `models.list` or `completions.write` scope). Portkey Enterprise also accepts a JWT: name an identity as `identity` and
  put `{identity:<id>}` in `x-portkey-api-key`.
- **Bifrost:** `/connect` → Bifrost with the gateway URL and a virtual key, or `BIFROST_BASE_URL` and `BIFROST_API_KEY`; the key goes in the
  `x-bf-vk` header. OpenCode lists the models the key may use from `/v1/models` as `bifrost/<provider>/<model>` with the limits and prices
  Bifrost reports. A gateway that does not enforce virtual keys works with the URL alone.

The lists refresh every 10 minutes and stay during an outage; override a model under `models` and your values win.

### Gateway model discovery

A custom provider can read its models from its gateway with `providers.<id>.discovery` (2.6.0; docs 2.6.x): `format` is `openai`
(model IDs from an OpenAI-style list, following `has_more` and `last_id`), `openrouter` (also context and output limits, input modalities, tool
and reasoning support, and prices), or `litellm` (LiteLLM's `/v1/model/info`, or its plain list when the key cannot read model info).
`path` is a URL path on the base URL's host, not appended to the base URL's path and never another host; the default is the base URL's path
plus `/models`, or for `litellm` that path without a trailing `/v1` plus `/v1/model/info`. Discovery authenticates like chat requests (the
identity token, else the saved key, `env`, or `settings.apiKey`, with the provider's `headers`), refreshes every 10 minutes, and keeps the
last list during an outage. Fields the gateway does not report come from the same model on models.dev; non-chat models and models.dev's
prices are left out; configured `models` entries win. The built-in `litellm`, `kong`, `portkey`, and `bifrost` providers do their own
discovery and ignore `discovery`.

### Google AI Ultra

`/connect` → Google offers **Google AI Ultra plan** (a pilot sign-in with a monthly allowance shared across Gemini models, under Google's Unpaid
Services Terms: Google logs prompts, code, tool calls, and responses to improve its models, including human review) or a Gemini API key from
Google AI Studio; use the key for Google's paid data terms (2.6.x docs). Since 2.6.5 new Google AI plan sessions default to Gemini Helium at
`high` effort (release notes only: 2.6.5; not in the docs as of 2026-12-20).

### OpenRouter

```jsonc
{ "model": "openrouter/anthropic/claude-sonnet-4" }
```

Use `OPENROUTER_API_KEY` or `/connect`. Keep the native package when overriding `settings.baseURL`.

### Local runtimes (auto-discovered)

| Provider ID | Default endpoint | Disable discovery |
|-------------|------------------|-------------------|
| `ollama` | `http://127.0.0.1:11434` | `"plugins": ["-opencode.provider.ollama"]` |
| `lmstudio` | `http://127.0.0.1:1234/v1` | `"plugins": ["-opencode.provider.lmstudio"]` |
| `vllm` | `http://127.0.0.1:8000/v1` | `"plugins": ["-opencode.provider.vllm"]` |

Point elsewhere with `settings.baseURL` (include `/v1`) and optional `settings.apiKey`. Discovered vLLM models start
with tools disabled.

### Any other OpenAI-compatible server

```jsonc
{
  "model": "local/coder",
  "providers": {
    "local": {
      "name": "Local server",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "http://127.0.0.1:1234/v1", "apiKey": "{env:LOCAL_API_KEY}" },
      "models": {
        "coder": {
          "modelID": "model-name-on-server",
          "capabilities": { "tools": true, "input": ["text"], "output": ["text"] },
          "limit": { "context": 32768, "output": 8192 },
        },
      },
    },
  },
}
```

## Restricting providers

V2 has no native `enabled_providers` / `disabled_providers`; use `provider.use` policies (see
[permissions.md](permissions.md#policies)). The V1 fields still load and are converted internally.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| `Model unavailable: provider/model` | Provider inactive, model ID absent/disabled; for aliases check the map key, not `modelID` |
| `NAME is required to resolve the provider endpoint` | A `${NAME}` placeholder remains in `baseURL`; set it on the server |
| `Azure resource name is missing` | Set `settings.resourceName`, `AZURE_RESOURCE_NAME`, or a full `baseURL` |
| Vertex/Bedrock missing | Needs a resolvable project / a credential-chain input, not just ADC or a region |
