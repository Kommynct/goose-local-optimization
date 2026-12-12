# FOSS coding-agent harness selection and integration

**Current decision:** Pi first, mini-SWE-agent second; not an unmeasured declaration of speed. The local Nix launcher starts the existing pinned ROCm build on demand using the installed GGUF. Pi reaches its OpenAI-compatible API at http://127.0.0.1:11434 inside the sandbox.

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

## Phase 1 on NixOS

From this checkout, build with `nix build .#phase1`. The flake locks nixpkgs and uses its MIT Pi 1.8.0 package (upstream commit `867444aa64f64a5dd69efe74a620530fa5fd37ea`). This release supports the required provider, compaction, offline, tool and JSONL APIs. The package includes Python and Rust tooling for the development checks. The package also includes the pinned native ROCm llama.cpp executable. Neither the CPU nor Vulkan fallback is built by `.#phase1`.

```sh
nix run .#phase1 -- verify --output integration.jsonl
nix run .#phase1 -- dry-run --output benchmark-dry-run.jsonl
nix run .#phase1 -- models
nix run .#phase1 -- smoke --output protocol.jsonl
nix run .#phase1 -- benchmark --output development.jsonl
nix run .#phase1 -- launch
```

Use a fresh output filename each time. The smoke command accepts `--preliminary` to run only the first two cases. `verify` runs Pi against a deterministic local HTTP/SSE fixture and probes the kernel-enforced isolation. `dry-run` enumerates twelve protocol and eight synthetic MIT development fixtures and exercises the offline graders. `smoke` requires the live endpoint and gates the tool suite on text with tools disabled and a read-only tool call. `benchmark` runs fresh development trials with a time limit, independent checks and per-task JSONL. Use `--case FIXTURE_ID` to repeat a development subset and `--seed` to hold sampling constant. Use `--provenance file.json` to supply `engine`, `model`, `hardware` and server `config` fields described by BENCHMARKS.md. `--project` identifies the benchmark code revision when run outside its checkout. Use `--no-compaction` for the fixed-versus-disabled comparison and `--traces new-private-directory` to keep raw Pi events and diagnostics. Exit 1 means a check failed, 2 means launch or setup failed, and 3 means there was no selectable endpoint model. The held-out protocol stays in BENCHMARKS.md.

The launcher works from any directory. Its default file workspace is the private `$XDG_STATE_HOME/pi-local/workspace`, which defaults to `~/.local/state/pi-local/workspace`. Files saved there carry across launches. Install the built package into your Nix profile to start it with `pi-local`. Supply `--repo /path/to/checkout` to archive a repository's committed HEAD into a disposable checkout. Supply `--prompt` for a single print-mode run. Bubblewrap excludes the real home, desktop and credential sockets, system configuration, other repositories and the Nix daemon. It exposes the package's read-only runtime closure, a writable scratch checkout and private temporary files. Pi and its tools share the private network namespace. A per-run relay forwards only `GET /v1/models` and bounded text-only `POST /v1/chat/completions` to the same local server. There is no listening relay on the host network. The launcher supports one advertised ID automatically or an explicit `--model-id` selected from `/v1/models`. Global config, cached credentials and extension discovery are disabled for the run. Pi starts a private native inference process when it opens. The launcher connects over a Unix socket with directory permissions restricted to the user and reaps the backend when Pi exits. Linux parent-death handling covers a killed launcher. While Pi stays open, llama.cpp unloads the model after 120 idle seconds and reloads it when work arrives. Benchmark commands own their model for the duration of the suite and record the startup time. Use `--gguf` to select a readable installed main shard or keep the default under `/var/lib/pi-local/models`.

The bundled tool extension pages reads to 80 lines and limits large result previews to 2 KiB before compaction. It provides a continuation offset for longer files and retains both ends of large shell output. Positive decimal strings work as read offsets. The optional `finalNewline` write parameter preserves an explicitly requested final newline. The sandbox still disables discovered extensions. The model reasoning effort and sampling temperature can be selected with `--effort` and `--temperature`.

On the workflow candidate, the default `--memory-profile direct` uses native direct I/O with explicit lazy tensor mapping and the same smaller working-memory settings as `--memory-profile compact`. Compact retains the original auto loading mode, batch 512, microbatch 128, four inference threads, and disabled separate RAM prompt cache. `--memory-profile baseline` retains prior engine defaults and 256 MiB cache. This is a qualification experiment, not a proven optimization. Live smoke and benchmark write private sibling resource JSONL reports (see [PI_WORKFLOW.md](PI_WORKFLOW.md#memory-pressure-candidate)). The stable package has the original profile.

The installed default uses reasoning effort `none`, temperature 0.2 and a 2 GiB target GPU margin. Embedded MTP is enabled for the installed Unbound GGUF. Use `pi-local --speculation none` for ordinary decoding. A different `--gguf` path defaults to ordinary decoding. Use `pi-local --effort high` for more deliberation. The `--no-warmup` and `--vram-reserve` flags support startup and GPU margin comparisons.

## Walker and updates

Build and install the user-local launcher and updater from this checkout.

```sh
nix build .#phase1
bash ./result/share/pi-local-desktop/update-pi-local --install-desktop
```

Search for **Pi Local** in Walker. Alacritty runs Pi in a transient user scope with CPU and disk weights of 10, a CPU quota equivalent to four logical cores, nice level 15, and idle disk I/O priority. The launcher requests a 3 GiB GPU memory fit margin. Commands and inference inherit the scope, which closes with the session. The same profile can be started in a terminal with `pi-local-low-priority`.

Run `update-pi-local` from Fish. It checks `phase-2-pi-workflow` on GitHub for candidates based on `phase-1-local-pi`, builds the exact revision with Nix and validates it locally before replacing Pi. Push follow-up candidates to `phase-2-pi-workflow` on top of the current stable branch. `update-pi-local --stable` selects `phase-1-local-pi` directly. Neither path requires a Codex session or a local checkout.

The updater runs offline integration and inventory checks, workflow checks when present, and live checks in a lower-priority scope. Candidates have to pass the complete frozen protocol and development suites. It stops at the first failed gate or after three consecutive five-second windows with at least 64 MiB of host swap-in each. The host counter includes other applications. It rejects changes to the frozen fixtures, grader and benchmark specification on the candidate branch. Stable updates that only change the updater or documentation skip live inference when the runtime source and launch wrappers match the installed package. The installed profile is kept when validation fails, and the previous package is restored if installation fails. Private JSONL reports are saved under `$XDG_STATE_HOME/pi-local/updates`, which defaults to `~/.local/state/pi-local/updates`. The branch [phase-1-protocol-followup](https://github.com/Kommynct/goose-local-optimization/tree/phase-1-protocol-followup) preserves separate edit experiments and results.


### Standalone benchmark

`benchmark-pi-local` is installed by the Nix package and refreshed by the desktop updater. Run it from Fish in any directory. It resolves and builds the exact current candidate revision using the same ancestry and frozen-file checks as the updater, runs the offline integration, inventory and applicable workflow checks, then executes all 12 protocol and 8 development cases in the same low-priority scopes, with seed 42 and a 120-second per-case timeout. It does not install, promote or change the working Pi profile. The benchmark deliberately attempts the development suite after a completed protocol suite with correctness failures; setup failures, interruptions and sustained swap stop further live work. Exit 0 means both suites passed, 1 means correctness failure, 2/3 mean setup/model failure, 4 means sustained swap, and interrupted runs remain failures.

`benchmark-pi-local --stable` measures the current stable branch instead of the candidate. The candidate is built, not assumed to be the installed package. Close any open Pi session first to avoid the existing exclusive backend lock. Each run saves private reports under `$XDG_STATE_HOME/pi-local/benchmarks` (default `~/.local/state/pi-local/benchmarks`), including the revision, suite outcomes and elapsed rates in `summary.txt`, per-case JSONL, raw local traces and host swap guard samples. On candidates with runtime telemetry, the corresponding resource JSONL files are also retained. Reports are never uploaded automatically. The summary and retained logs show partial runs; these are development/protocol screens, not independent held-out or Codex-parity evidence.

For a first installation on a system whose old updater rejects the experimental candidate, run `update-pi-local --stable` once to install the benchmark command and updated updater without promoting the candidate. Subsequent `benchmark-pi-local` runs can evaluate the candidate independently of installation. Ordinary `update-pi-local` retains the existing full promotion gates.
