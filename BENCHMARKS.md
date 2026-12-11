# Benchmark protocol v1 — frozen before local implementation

## Objective and decision metric
**Primary:** successful completed tasks / elapsed end-to-end wall-clock hours (includes loads, failed attempts, timeouts and recovery). For paired trials on a fixed test set: `1000 * successes / total_wall_seconds` success per 1000 seconds. Report task pass rate *separately* (not just rate). Optimize lexicographically: quality and safety gates, then success/time, then RAM/desktop burden.

No change is accepted solely because tokens/s rises. Any heldout correctness regression triggers analysis; do not claim noninferiority from small samples. Preserve per-task outcomes and confidence intervals. Compare same model, prompt/sampler/context, test set and resource conditions for each single-factor change; randomize A/B order.

## Task sets
- **Development screen:** at least 8 short isolated coding fixtures: Rust and Python bugfix, reading repository, refactor, incremental test repair, constrained edit and tool-call sequence. Deterministic tests, expected diff invariants, success definition set before trial. Use public FOSS fixtures or user-approved synthetic repos; no private user repositories.
- **Held-out comparison:** at least 24 disjoint fixtures (mix language, project shape, path length, multi-file scope, reasoning requirement). Freeze before tuning. Prefer realistic test-driven issues; report provenance/licensing. Do not tune prompts on holdout failures.
- **Memory tests:** paired multi-session work across distinct project fixture identities: fact retrieval, renamed symbol, conflicting decision revision, deletion/forgetting and failure record. Score citation-supported recall, false recall, context tokens and task success.
- **Stress:** 4K/8K/16K/32K contexts, 1/2/4 tasks, simple repeated prefix, large tool output, normal browser desktop occupancy. Avoid 1M-context experiments until 32K usable.

All task runs must operate in fresh throwaway worktrees/containers with resource limits. No commands that can modify the real home, tokens, NixOS config or other repos.

## Measurement
Inference: warm/cold load time, TTFT, prompt tok/s, decode tok/s, exact token count, total response latency, prefix-cache hit and saved prompt tokens, MTP acceptance and net t/s, RAM RSS/PSS, peak VRAM, swap in/out, major faults and read bytes, CPU/GPU usage, context. For model with GDN, record recurrent+QSA context state and KV settings; do not label all state 'KV'.

Agent: task outcome (tests, hidden checks, code quality invariant), wall time inclusive of failed loops/retries, inference turns and sampled tokens, tool calls/errors, parsed tool-call failure count, incorrect edit count, shell execution safety, context compactions and retrieval hit/miss. Record desktop p95 input/shell responsiveness or an agreed representative probe.

Use **median + p95**, variability and full raw samples. Warm and cold runs separately. Run at least 3 repeats for small inference sweeps; for harness comparisons use matched fixture identities and interleaved order. Stop pathological swap/latency early. Include total energy only if reliable meter available.

## Additional preflight and configuration correctness gates

- **Hardware provenance:** RADV RX 6650 XT visibility confirmed by user; no inference speed measured. Log the actual llama.cpp `--list-devices` output and selected `--device` identifier, refuse llvmpipe as GPU.
- **Runtime memory:** llama.cpp advertises `--cache-ram` ceiling of 8192 MiB by default. Explicitly cap or disable it in the initial low-memory configuration; measure prompt cache reuse and resident memory when raising it. Do not interpret configured capacity as allocated RSS.
- **Pi context mismatch:** at 8K or 16K context, do not use the upstream compaction reserve=16K and keepRecent=20K defaults. Tune per-model conservative values and count actual compaction calls. Compare both fixed and disabled settings with reproducible workloads.
- **ROCm:** user confirmed `/dev/kfd`, render node and `rocminfo` exit 0 with HSA GPU agent `gfx1032/KERNEL_DISPATCH`. HIP kernel **execution and inference correctness remain unproven**; benchmark a source-built HIP configuration only after toolchain/architecture audit. The prior empty clipboard has been superseded.
- **Data hygiene:** user-provided device identity and nonunique driver versions may be committed. Do not commit device UUIDs, usernames, group membership, host paths, kernel logs or full process lists.

- **Same checkpoint, different quant:** compare Unbound GGUF v1.2 only against **nokeepai's Unbound-Strata v1.2** pack. The official `strata-engine` pack is based on stock Qwen4 and is not a fair inference-only comparison. Even same BF16 source does not guarantee quantized-model equivalence; record model revision and hash alongside quant-specific quality metrics.

## New model and memory gates (2026-12-11)

**Quant quality:** first control same Unbound v1.2 checkpoint/installed llama.cpp and identical tasks while changing only IQ3_XXS vs a memory-fallback IQ2_M, or a fidelity-upgrade IQ3_M if justified. Evaluate valid JSON tool outputs, code correctness and successful tasks/time; author perplexity or next-token parity is not enough. Record main and PLE hashes and whether PLE is lazy/streamed.

**Harness correctness:** Pi localhost custom provider versus mini-SWE-agent v2 text-based mode. Inspect action formatting on 12 predeclared tool protocol cases (read, edit, write, bash, follow-up, malformed tool response, context overflow, multi-turn recovery); same model, context, time and tests. Pi default reserve/keepRecent exceed 8K; use explicit per-model values and document compaction frequency. Include sandbox failures in unsuccessful tasks.

**Long-term memory:** freeze 10 coding-specific cross-session scenarios: prior decision recall, renamed symbol, corrected API, contradiction, explicit deletion, multiple repositories, parallel-session isolation, false source injection, stale code and continuation of a prior successful fix. Compare no memory, source-backed SQLite FTS, external trained associative memory, and native adapter **only after each exists**, at identical evidence and retrieval-token budgets. Report false positives and stale/deleted recalls, write/update/read time, memory weights/state bytes, contextual token cost and coding-task success. Public LongMemEval/LoCoMo are optional supporting diagnostics, not substitutes for coding-task tests.

**Native adaptation:** include exact unmodified base model vs adapter disabled (zero-gate) to catch broken GGML integration; random untrained adapter negative control; stale/poisoned memory controls; code correctness without memory to detect catastrophic forgetting; online updates and undo/restart. Do not evaluate a random untrained adapter as if it were Titans. Track both train-time feasibility and test-time overhead.

**Promotion:** no modification accepted if the native adapter makes tests fail, degrades standard code tasks, leaks facts between repos, fails explicit deletion, or reduces correctly completed coding tasks per wall time. Small-sample success is provisional, not evidence of superhuman memory.

## Controlled experiment order
0. Backend recognition and build capability; no model download.
1. Single selected baseline quant cold-load, CPU, then Vulkan with conservative VRAM reserve, same 8K context; proof of coherent generation and JSON tool call.
2. Measure no-optimization baseline at 8K/16K, warm/cold, desktop open.
3. Single factor: PLE lazy mode/offload, CPU thread count, GPU layers, CPU-MoE placement, upstream cache.
4. Existing MTP, n-gram speculation (one at a time); compare wall times on same prompts.
5. On **identical inference** run Pi vs mini-SWE; optional OpenCode/Goose if opportunity remains.
6. Select best viable model/backend/harness then attempt retrieval memory. Final benchmark cross-product only for the top two configs, not exhaustive search.

Use screening to discard dominated configs; revisit promising candidates on held-out tasks. Do not rely on external 'SWE-bench Verified' claim as proof for this local quant/hardware.

## JSONL schema (one record per task + one per model run)
```json
{
  "schema_version": 1,
  "kind": "agent_task",
  "trial_id": "uuid-or-stable-id",
  "task_id": "public-fixture-id",
  "task_set": "development",
  "git_revisions": {"project": "", "harness": "", "engine": ""},
  "model": {"repo": "", "revision": "", "quant": "", "sha256": ""},
  "hardware": {"gpu_arch": "gfx1032", "ram_gib": 23, "vram_gib": 8},
  "config": {"backend": "vulkan", "context": 8192, "threads": 8, "gpu_layers": 0, "lazy_mode": "auto", "spec": "none"},
  "outcome": {"passed": false, "tests_passed": 0, "tests_failed": 0, "incorrect_edits": 0, "failure": ""},
  "timing": {"wall_s": 0, "ttft_ms": 0, "prompt_tps": 0, "decode_tps": 0},
  "resources": {"peak_rss_mib": 0, "peak_vram_mib": 0, "major_faults": 0, "disk_read_mib": 0, "swap_in_mib": 0, "swap_out_mib": 0},
  "agent": {"model_calls": 0, "tool_calls": 0, "tool_errors": 0, "prompt_tokens": 0, "completion_tokens": 0},
  "status": "not-run"
}
```
Zero numbers in this example are placeholders for the **schema only**, not a benchmark. Omit unavailable fields or use null, never invent zeros. Results go in date/task scoped `results/` with a manifest containing exact commands/flags (no secrets), a sanitized environment, source and model checksum, and a README indicating experimental status. Keep raw local private text out of public logs.

## Acceptance guardrails
Functional: reproducible result, valid tool calls or bash fallback, no silent model corruption, no unrecoverable task corruption, hidden tests preserved. Resource: no sustained swap-in under desktop workload and no VRAM OOM; the user must be able to keep browser/Wayland responsive. Promotion: measure at least 10% practical rate gain on repeated trials *without losing held-out successes* before describing a change as beneficial. Small samples do not support broad quality claims.
