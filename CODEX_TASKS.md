# Narrow local execution queue — updated 2026-12-11

**Scope:** user already runs NixOS ROCm llama.cpp on localhost:11434, and will download/configure the chosen Unbound GGUF personally. **No Codex time for model search, downloads, rebuilding a second llama.cpp, CPU diagnostics, service inspection or literature review** unless actual model execution fails. ChatGPT owns research/design, task specification, benchmark scoring and GitHub research commits. Use AGENTS.md, HARNESS.md, MODEL_PLAN.md, NEURAL_MEMORY.md and BENCHMARKS.md.

## T0 — user-owned model provisioning (not Codex)

Chosen source family: nokeepai Unbound GGUF **v1.2** plus matching PLE. Initial IQ3_XXS with IQ4_NL PLE **only if memory-fit makes sense**; IQ2_M if constrained, IQ3_M if fidelity needs improvement and space permits. User obtains exact tag/sha, validates full SHA-256 and makes model available through existing service. No download task assigned. Report actual /v1/models ID when ready. We do not need more ROCm/VRAM enumerations now.

## T1 — Pi local provider + tool safety and 8K-context smoke (FIRST CODEX TASK, GATED ON USER'S MODEL)

**Exact objective:** configure a pinned MIT Pi installation under NixOS to use existing ROCm llama.cpp /v1 at 127.0.0.1:11434, with no new inference service, no cloud accounts, no model changes, no global npm/pip. Verify the installed package/source and SPDX/dependency license before use.

**Pinned source target:** Pi [7cf495dd7a90b837afe3ca5eaf35180f561e4b8f](https://github.com/earendil-works/pi/tree/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f) and its [models.json specification](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/models-configuration.md), [CLI](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/cli.md), [settings](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/settings.md). Use nixpkgs if same needed APIs present, else pinned source derivation; no opaque installs.

**Files to create on local execution only:** minimal Nix expression under nix/ if necessary, model provider JSON in isolated local Pi agent directory, task-harness invocation config, results/local-agent-YYYYMMDD/*.jsonl. Do not commit a file containing a private model location, secret or endpoint token. Reuse server; no package/systemd replacement.

**Design:** custom provider local-llama, api openai-completions, baseUrl http://127.0.0.1:11434/v1, exact model ID from /v1/models. Context 8192, output budget 2048 provisional, initial model thinking/reasoning options only if template supports. Pi default tools read/bash/edit/write, no extra MCP/plugins. Override compaction reserveTokens=2048 and keepRecentTokens=3072; cacheWarming off; block remote provider traffic. Run only in disposable isolated worktree with no access to real home/credentials, no network other than required loopback model endpoint. OS sandbox verification is mandatory; UI confirmation alone is insufficient.

**Tests:** 12 tool-protocol cases and 8 development coding tasks per BENCHMARKS; capture parsed tool calls, invalid JSON, context/compaction, tests, wall time, memory load and sandbox violations. Use documented Pi --mode json to obtain event JSONL; log nonzero failures, no debug dumps. Ensure first short no-tool question and a read-only tool question work before allowing writes.

**Acceptance:** reproducible local-model connection, no cloud traffic, proper sandbox, at least smoke tools and deterministic tests, full JSONL outcome with errors. Quality measurement remains provisional until heldout tasks. **Rollback:** remove isolated Pi config/Nix package, scratch worktrees and task results; original llama.cpp service and GGUF unchanged.

## T2 — mini-SWE v2 text-action A/B (GATED ON T1)

**Goal:** same exact model/backend/context/sampler/tasks/limits as Pi, but use MIT mini-SWE-agent text-based model [litellm_textbased_model.py](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/models/litellm_textbased_model.py) and [mini_textbased.yaml](https://github.com/SWE-agent/mini-swe-agent/blob/main/src/minisweagent/config/mini_textbased.yaml). The default v2 model uses tool-call schema and is a separate comparator; avoid mixing.

**Files:** isolated Nix source/package only if unavailable through nixpkgs, config and redacted results/harness-YYYYMMDD/*.jsonl. Run same OS sandbox; compare successful coding tasks per end-to-end wall time and tool formatting errors, no random extra models or cloud use. **Acceptance:** paired outcomes with valid baseline and failure reasons. **Rollback:** remove isolated runner; no service changes.

## T3 — source-backed persistent FTS memory (GATED ON A/B TASK RESULTS)

**Goal:** project-scoped SQLite FTS5 with provenance, revision scope, evidence-linked decisions, update/supersede/delete and forgetting; read-only retrieval first, approved writes only after tests. No neural-memory claims. **Files:** focused extension/runner under memory/ only after appropriate Pi/mini APIs verified; deterministic fixture and schema tests under tests/; results/memory-*.jsonl. **Acceptance:** all 10 frozen cross-session fixture tests pass on data correctness with no cross-repo leakage, and no negative coding throughput effect. **Rollback:** remove extension and its isolated SQLite DB; model unchanged.

## T4 — actual Titans/MIRAS-inspired external trainable memory (RESEARCH GATE)

Only after T3 baseline: train small external online associative memory with learned encoder/query/value projection, update rule and retention. Prove weights change at test time and persist reproducibly. Match source evidence and token budget against FTS5. **No Codex literature review.** Promotion requires better heldout coding-task throughput and controlled false/stale memory recall. No Qwen4 weight modification in this stage.

## T5 — true native Qwen4Exp neural adapter (RESEARCH GATE)

After a trainable external prototype and feasible gradient/representation evidence: implement tiny gated memory-read proof and zero-gate equivalence against the unmodified Qwen4Exp model. Only then plan actual Qwen4 loader/GGML graph/HIP kernel changes, trained native weights and sidecar GGUF/state checkpoint schema. No full Qwen4 backprop or GGUF rewrite until training compute, model correctness and independent reserves justify it. **A user request for native memory is captured as a goal, not falsely reported as delivered.**

## Source build fallback

The pre-authored flake.nix CPU/Vulkan package has **never built**; first remote try failed before compile because remote flake lacks flake.lock. Keep as a fallback only if installed ROCm package lacks required Qwen4Exp/PLE functionality, or controlled backend comparison later justifies the cost. Do not ask user for repeated diagnostics.
