# OpenCode Agent Model ID Reference

Model ID format, variants, and common provider values for OpenCode agents. Applies
to both V1 and V2; syntax differences are called out.

**Sources (checked 2026-12-20):**

- <https://docs.github.com/en/copilot/reference/ai-models/supported-models>
- <https://docs.github.com/en/copilot/reference/ai-models/model-comparison>
- <https://models.dev/api.json> (the catalog OpenCode uses)
- <https://opencode.ai/docs/models/> (V1) · <https://opencode.ai/v2/docs/models/> (V2)

Load this file when choosing or validating a `model` value. For the `model`
property behavior and inheritance rules, load `v2/agents.md` or
`v1/properties.md`.

---

## Format

| Version | Agent `model` syntax | Variant |
|---|---|---|
| V1 | `provider/model-id` | Separate `variant: high` field |
| V2 | `provider/model-id#variant` | Joined after `#`; no separate field |

- The provider ends at the first `/`. The model ID may contain further `/`
  (for example `openrouter/anthropic/claude-sonnet-4.5`). IDs are case-sensitive.
- V2 JSON also accepts `{ "providerID": "...", "model": "...", "variant": "..." }`.
- List IDs with `opencode models` (V1 and V2 CLI) or `/models` inside a session.
  Availability depends on plan, org model policy, and provider auth.

## Variants

Variants are named per-model option sets, often reasoning effort.

- V1 built-in examples: Anthropic `high` (default) and `max`; OpenAI roughly
  `none`, `minimal`, `low`, `medium`, `high`, `xhigh` (varies by model); Google
  `low` and `high`. Not every model has every variant.
- V2: variant names come from the model's catalog metadata; an **unknown variant
  is a model-resolution error**. Confirm it exists before writing `#variant`.
- Custom variants:
  - V1: an object under `provider.<id>.models.<model>.variants`, keyed by name.
  - V2: an array under `providers.<id>.models.<model>.variants`, each entry with
    `id` and any of `settings`, `headers`, `body`. Applied after provider and
    model values.

```jsonc
// V2: define a variant, then use model: "openai/gpt-5.2#deep" on an agent
{
  "providers": {
    "openai": {
      "models": {
        "gpt-5.2": {
          "variants": [
            { "id": "deep", "settings": { "reasoningEffort": "high" } }
          ]
        }
      }
    }
  }
}
```

> [!NOTE]
> In V2, per-agent `request.body` (where `temperature` now lives) is preserved but
> not yet sent. A variant is the documented way to change request settings per
> agent today. Whether a given option such as `temperature` belongs in a variant's
> `settings` or `body` depends on the provider package; the V2 docs do not give a
> temperature example.

---

## GitHub Copilot models

Auth via GitHub OAuth: use `/connect` inside OpenCode. No API key required.
OpenCode IDs use the `github-copilot/` provider prefix.

> [!NOTE]
> The table lists models on GitHub's supported-models page whose IDs also appear
> under `github-copilot` in the models.dev catalog (2026-12-20). Model
> availability changes often. Re-check with `/models` or `opencode models`
> before hard-coding a model on an agent.

| Model ID | Display name | Best for (GitHub model comparison) |
|---|---|---|
| `github-copilot/gpt-5.3-codex` | GPT-5.3-Codex | Agentic software development; GitHub's LTS fallback model |
| `github-copilot/gpt-5.4-nano` | GPT-5.4 nano | GitHub lists it for the Codex VS Code extension only (Pro+); may not appear |
| `github-copilot/gpt-5.6-luna` | GPT-5.6 Luna | Quick, cost-efficient simple or repetitive tasks |
| `github-copilot/gpt-5.6-sol` | GPT-5.6 Sol | Complex reasoning over large codebases; long agentic work |
| `github-copilot/gpt-6-luna` | GPT-6 Luna | Quick, cost-efficient smaller tasks |
| `github-copilot/gpt-6-sol` | GPT-6 Sol | Development tasks that need careful multistep validation |
| `github-copilot/gpt-6.1-sol` | GPT-6.1 Sol | Complex coding tasks; advanced, efficient reasoning |
| `github-copilot/gpt-6.1-terra` | GPT-6.1 Terra | Everyday agentic coding and terminal work (added to the catalog 2026-10-26) |
| `github-copilot/gpt-6.2-sol` | GPT-6.2 Sol | Complex coding tasks; advanced, efficient reasoning (added to the catalog 2026-11-17) |
| `github-copilot/claude-haiku-5.5` | Claude Haiku 5.5 | Fast, reliable answers to lightweight coding questions; simple or repetitive tasks |
| `github-copilot/claude-opus-5.5` | Claude Opus 5.5 | Long-running agentic coding and knowledge work |
| `github-copilot/claude-sonnet-5` | Claude Sonnet 5 | Orchestrators, general coding and agent tasks |
| `github-copilot/claude-sonnet-5.5` | Claude Sonnet 5.5 | General-purpose coding and agent tasks; completes tasks with fewer steps, tokens, and tool calls |
| `github-copilot/gemini-4-carbon` | Gemini 4 Carbon | Complex coding, agentic, and reasoning tasks; secure code generation and security-focused work (added to the catalog 2026-11-10) |
| `github-copilot/gemini-4-neon` | Gemini 4 Neon | Agentic coding, multistep tool use, and knowledge work; near Gemini 4 Carbon quality at a lower token cost per task (in the models.dev catalog 2026-11-18 and listed GA on GitHub's supported-models page, but the comparison page still says "coming soon"; confirm with `/models`) |
| `github-copilot/gemini-helium` | Gemini Helium | Fast, efficient agentic coding and multistep workflows; fast tool use with improved instruction following (GitHub announced it 2026-12-18; listed GA on GitHub's supported-models page, but the comparison page still says "coming soon"; confirm with `/models`) |
| `github-copilot/gemini-4-hydrogen` | Gemini 4 Hydrogen | Fast, efficient agentic coding and multistep workflows; fast tool use with improved instruction following (added to the catalog 2026-11-12) |
| `github-copilot/mai-code-2` | MAI Code 2 | Deep reasoning and complex multi-step coding tasks that need high reasoning (added to the catalog 2026-11-17) |
| `github-copilot/mai-code-2-flash` | MAI Code 2 Flash | General-purpose coding and writing, image understanding; fast completions, explanations, and tool use (added to the catalog 2026-11-17) |
| `github-copilot/kimi-k3.1-pro` | Kimi K3.1 Pro | Agentic coding and long-context work; multi-step agent tasks across large codebases (GitHub announced it 2026-12-15) |
| `github-copilot/grok-4.5` | Grok 4.5 | General-purpose coding and agent tasks |
| `github-copilot/grok-4.7` | Grok 4.7 | Agentic coding and complex multistep workflows |

### Retired — avoid for new agents

| Model ID | Status on GitHub (2026-12-20) | Suggested replacement |
|---|---|---|
| `github-copilot/kimi-k3` | Retired 2026-12-18 | `kimi-k3.1-pro` |
| `github-copilot/mai-code-1.1-flash` | Retired 2026-12-18 | `mai-code-2-flash` |
| `github-copilot/gemini-3.8-flash` | Retired 2026-12-14 | `gemini-4-hydrogen` |
| `github-copilot/gemini-4-argon` | Retired 2026-12-14 | `gemini-4-carbon` |
| `github-copilot/grok-4.6` | Retired 2026-12-14 | `grok-4.7` |
| `github-copilot/claude-haiku-4.5` | Retired 2026-12-14 except annual individual subscribers | `claude-haiku-5.5` |
| `github-copilot/claude-fable-5` | Retired 2026-12-14 (gated cost class, listed in the CAUTION below) | `claude-fable-5.2` |
| Claude Opus 4.8 (fast mode) (preview) | Retired 2026-11-30 | `claude-opus-5.5` |
| `github-copilot/claude-opus-5` | Retired 2026-11-16 | `claude-opus-5.5` |
| `github-copilot/claude-opus-4.8` | Retired 2026-11-16 except annual Pro/Pro+ subscribers | `claude-opus-5.5` |
| `github-copilot/gpt-5.6-terra` | Retired 2026-11-16 | `gpt-6.1-terra` |
| `github-copilot/gpt-5-mini` | Retired 2026-10-19 | `gpt-6-luna` |
| `github-copilot/gpt-5.4-mini` | Retired 2026-10-19 | `gpt-6-luna` |
| `github-copilot/gpt-5.4`, `github-copilot/gpt-5.5` | Retired 2026-10-19 | `gpt-6.1-sol` |
| `github-copilot/gemini-3.7-flash` | Retired 2026-10-19 | `gemini-4-hydrogen` |
| `github-copilot/claude-opus-4.7` | Retired 2026-10-02 | `claude-opus-5.5` |
| `github-copilot/gemini-3.5-flash` | Retired 2026-10-02 | `gemini-4-hydrogen` |
| `github-copilot/gemini-3.6-flash` | Retired 2026-10-02 | `gemini-4-hydrogen` |
| `github-copilot/kimi-k2.7-code` | Retired 2026-10-02 | `kimi-k3.1-pro` (`kimi-k3` itself retired 2026-12-18) |
| `github-copilot/claude-sonnet-4.6` | Retired 2026-09-01 except annual Pro/Pro+ subscribers | `claude-sonnet-5.5` |
| `github-copilot/mai-code-1-flash-picker` | MAI-Code-1-Flash retired 2026-09-10 | `mai-code-2-flash` |
| `claude-opus-4.5`, `claude-opus-4.6`, `claude-sonnet-4.5`, `gemini-3.1-pro-preview` | Retired 2026-09-01 | `claude-opus-5.5`, `claude-sonnet-5.5`, `gemini-4-hydrogen` |
| `gpt-4.1`, `gpt-5.2`, `gpt-5.2-codex`, `claude-sonnet-4`, `gemini-2.5-pro`, Raptor mini | Retired | See GitHub's retirement table |

The models.dev catalog can lag GitHub: on 2026-11-22 it still listed `claude-opus-5`, `gpt-5.6-terra`, `claude-opus-4.7`, `gemini-3.5-flash`,
`gemini-3.6-flash`, `gemini-3.7-flash`, `kimi-k2.7-code`, `gpt-5.4`, `gpt-5.4-mini`, `gpt-5.5`, and `gpt-5-mini` under `github-copilot` after
GitHub retired them; by 2026-11-29 and still on 2026-12-20 it had dropped all of them (it keeps `claude-opus-4.8` and `claude-sonnet-4.6`, which remain for
annual subscribers). Check GitHub's retirement table, not the catalog, before choosing a model that looks old.

### Extreme-cost models — do not auto-select

> [!CAUTION]
> **NEVER automatically use these models.** They are intentionally **omitted**
> from the recommended tables above.
>
> | Model | Why gated |
> |---|---|
> | Claude Opus 4.8 (fast mode) (preview) | Fast-mode cost class; retired on GitHub 2026-11-30. Not in the models.dev `github-copilot` catalog; confirm the exact ID with `/models`. |
> | `github-copilot/claude-fable-5` | Retired 2026-12-14. Extreme cost; not under GitHub's ZDR agreement; org enablement required |
> | `github-copilot/claude-fable-5.1` | Same as Fable 5 |
> | `github-copilot/claude-fable-5.2` | Same as Fable 5 (added to the catalog 2026-11-09; GitHub lists it with the same data-retention caveat) |
> | `github-copilot/gpt-6.3-astra` | Priced at the Fable level in models.dev ($8/$40 per M tokens, higher above 272K context); added to the catalog 2026-12-11; GitHub's comparison page still says "coming soon" while the supported-models page lists it GA |
> | `github-copilot/gpt-6.2-astra` | Priced at the Fable level in models.dev ($8/$40 per M tokens, higher above 272K context); added to the catalog 2026-11-17 |
> | `github-copilot/gpt-6-astra` | Priced at the Fable level in models.dev ($10/$50 per M tokens, higher above 272K context) |
> | Any future `*-opus-*-fast` / "Opus (fast mode)" ID | Same fast-mode cost class |
> | Any future `claude-fable-*` ID | Same Fable cost class |
>
> Rules for this skill:
>
> 1. **Never** pick a gated model by default, as a "performance" or "strongest
>    model" upgrade, or because it appears in the model list.
> 2. **Never** write an agent config that uses one of these `model` values unless
>    the user has **explicitly named that model** and **confirmed they accept
>    the extreme cost**.
> 3. If the user asks for "faster Opus," "Opus fast," "Fable," or similar without
>    clear cost acceptance, **stop and require confirmation** before proceeding.
>    Explain that these are premium cost multipliers, not free upgrades.
> 4. Prefer the standard Opus ID (`claude-opus-5.5`; `claude-opus-5` was retired on
>    GitHub 2026-11-16, and `claude-opus-4.8` only remains for annual Pro/Pro+ subscribers) or a Sonnet / GPT alternative unless the user opts in.
>
> Required confirmation (user must clearly accept cost) before any use:
>
> - They want that **specific** model ID (not a vague "best")
> - They understand it can incur **extreme cost** vs standard alternatives
> - They still want that ID written into the agent config

### Recommended picks by agent role

| Agent role | Good starting models |
|---|---|
| Orchestrator / primary | `claude-sonnet-5.5`, `claude-sonnet-5`, `gpt-6.1-terra` |
| Complex reasoning / architecture | `claude-opus-5.5`, `gpt-6.1-sol`, `gpt-5.6-sol` |
| Code generation / agentic coding | `gpt-5.3-codex`, `claude-sonnet-5.5`, `gpt-6.1-sol` |
| Fast / cheap subagent | `claude-haiku-5.5`, `gpt-5.6-luna`, `gemini-4-hydrogen` |
| Read-only review / analysis | `gpt-6.1-terra`, `claude-sonnet-5.5`, `gpt-6-luna` |

---

## Other common providers

IDs below appear in the models.dev catalog on 2026-12-20.

| Provider | Example model IDs |
|---|---|
| Anthropic | `anthropic/claude-sonnet-5`, `anthropic/claude-sonnet-5-5`, `anthropic/claude-sonnet-4-6`, `anthropic/claude-haiku-5-5`, `anthropic/claude-haiku-4-5` |
| OpenAI | `openai/gpt-6.1-sol`, `openai/gpt-5.5`, `openai/gpt-5.3-codex`, `openai/gpt-6-luna` |
| OpenCode Zen | `opencode/gpt-5.3-codex`, `opencode/claude-sonnet-5`, `opencode/claude-sonnet-5-5` |
| Local (V2 auto-discovery) | `ollama/<model>`, `lmstudio/<model>`, `vllm/<model>` |

ID spelling differs by provider: `github-copilot/claude-sonnet-5.5` uses a dot, while `anthropic/claude-sonnet-5-5`
and `opencode/claude-sonnet-5-5` use a hyphen. Copy the ID from `/models` rather than converting one by hand.

The same extreme-cost rules apply to Fable and fast-mode IDs from any provider.

---

## When to specify model per-agent

**Default for this skill: always set `model` on new agents** unless the user
explicitly says to omit it and inherit. Be intentional: choose a model that
fits the agent's role rather than relying on ambient defaults.

- Different capability tiers for different roles: match the role table above
- Specific provider features (reasoning effort, extended context), via a variant
- Subagents that should keep a fixed model regardless of which primary invokes them

---

## Inheritance defaults

Inheritance applies only when `model` is omitted (and only when the user asked
for that):

- **Primary agents:** use the configured default model (V2: the session's
  selected model takes precedence over the configured default)
- **Subagents:** inherit the model of the invoking primary agent (V1) or the
  parent session (V2)
