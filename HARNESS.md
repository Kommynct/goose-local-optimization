# FOSS coding-agent harness selection and integration

**Current decision:** Pi first, mini-SWE-agent second; not an unmeasured declaration of speed. User already runs localhost ROCm llama.cpp service at http://127.0.0.1:11434; user will install selected GGUF. Do not rebuild llama.cpp or download model on behalf of user.

## Candidates (inspected source, no local measurements)

| Harness | License | Practical strengths and caveats |
|---|---|---|
| [Pi](https://github.com/earendil-works/pi) | MIT | Local custom OpenAI-compatible provider, small toolset, sessions, exact model configuration, extensible event hooks. May fail if Qwen4 tool-calls parse poorly. |
| [mini-SWE-agent v2](https://github.com/SWE-agent/mini-swe-agent) | MIT | Extremely small loop and dedicated **text-based bash-action** mode that avoids native tool calls. Default v2 LiteLLM model **does** use a bash tool function; choose the text mode explicitly. |
| [OpenCode](https://github.com/anomalyco/opencode) | MIT | Polished full agent; more complex stack to evaluate. |
| [Goose](https://github.com/aaif-goose/goose) | Apache-2.0 | MCP, memory and workflows; tool cost and compaction unknown on this model. |
| [Aider](https://github.com/Aider-AI/aider) | Apache-2.0 | Repo map and edit support; run as optional comparator. |

Pi reference snapshot [7cf495dd](https://github.com/earendil-works/pi/tree/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f): [model API fields](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/models-configuration.md), [custom local provider](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/models.md), [CLI and JSONL tracing](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/cli.md), [extensions](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/extensions.md), [security](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/security.md). mini-SWE [native tool mode](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/models/litellm_model.py) and [text action mode](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/models/litellm_textbased_model.py).

## Pi connection to existing server

**Do not assume the Pi special llama.cpp router is configured.** Its /login llama.cpp flow uses the router (default port 9931) and dynamically discovered GGUFs. The already-running NixOS service at port 11434 supports OpenAI-style /v1 API, so initially configure a **custom provider** through Pi models.json:
- Provider ID local-llama; baseUrl http://127.0.0.1:11434/v1; api openai-completions.
- Model ID must **exactly match** the ID served by /v1/models *after the user loads a GGUF*. Do not fabricate one.
- contextWindow 8192 for initial context and conservative maxTokens (e.g., 2048); ensure reasoning tokens are accounted for separately. If hosted model metadata differs, server limits take precedence.
- Set cost to zeros for local measurements and keep API key local-only/dummy if required by Pi provider selection; block outgoing cloud credentials/model fallback.
- Disable unneeded tools, extensions, MCP servers, cache warming, asynchronous uploads and automatic online model catalog refresh during initial offline trials. Do not create global npm/pip installations; use pinned Nix package/source.

**Critical Pi compaction fix:** source defaults reserveTokens=16384 and keepRecentTokens=20000 exceed the 8192 model context. Set validated per-model overrides initially 2048/3072 at 8K and 4096/6144 at 16K, compare against compaction disabled on very short tasks. Record compaction calls, context overflow and repeated prompt prefill cost. Exact settings are in [Pi settings.md](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/settings.md).

## Coding workflow

Start with read/bash/edit/write and a stable short system prompt. Have the agent locate a symbol/path rather than ingest the entire repository. Truncate tool output with preserved start/end; leave raw output locally for inspection. Make small diffs and run targeted tests, recover only a bounded number of failed steps, stop on success. Track model calls, invalid tool calls, retries, prompt tokens, tool output lengths, TTFT, decode rate, tests passed, incorrect edits and total wall time.

For tool-call reliability, evaluate 12 controlled prompts using valid tool schema, malformed JSON attempts, multi-turn tool result continuation, no-op/no-tools prompts and long-output truncation. If native calls are unreliable, test mini-SWE **text-based** mode under identical model/sampler/tasks rather than invent a parser immediately.

## Security is a correctness requirement

Pi [explicitly warns](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/security.md) that tool commands execute with user's OS permissions; project trust and confirmation are **not isolation**. Use NixOS-compatible sandboxing (bubblewrap/containers or separate low-privilege user), scratch worktrees, disabled external network except explicitly permitted localhost inference, no home/credential/SSH access, tight tool scope and reversible Git changes. Regex deny-lists or benign-sounding prompts do not create a security boundary. The exact sandbox implementation remains to be selected after verifying Nix package and localhost networking constraints.

## Promotion criteria

Same Qwen4 quant/version, server, context, sampling, task data and task time budget across Pi vs mini-SWE. Report separate task pass rate and completed tasks/wall time (including failed runs and retries); sandbox violations fail. Choose smallest effective harness. Only introduce parallel tools, extensions, MCP or retrieval memory when they beat baseline without losing correctness. No user desktop setup commands required until model ID is available.
