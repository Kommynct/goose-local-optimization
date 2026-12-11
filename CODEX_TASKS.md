# Codex local execution queue — small, ordered, implementation-ready

**Only execute a task when explicitly assigned.** ChatGPT performs research, comparative architecture and review. Codex does not select a backend/model/harness or expand scope. Read AGENTS and BENCHMARKS; produce reproducible source and JSON evidence. No paid compute. Nix-only dependencies; no global npm/pip or automated `curl | sh`. Preserve user's NixOS configuration.

## Task 01 — backend enumeration COMPLETE (2026-12-11)

User ran one combined read-only command; no Codex action needed. Mesa RADV 26.3.1 recognized RX 6650 XT, and ROCm HSA Runtime 1.18 recognized gfx1032 with KERNEL_DISPATCH; `rocminfo_exit=0`, accessible KFD/render node. Sanitized records: [Vulkan](results/preflight-2026-12-11/vulkan.json), [ROCm](results/preflight-2026-12-11/rocm.json). **Do not repeat hardware enumeration or CPU power tuning.** These are device-access results, not valid inference results.

## Task 02 — existing ROCm service audit (FIRST, no downloads/builds/restarts)

**Known configuration:** NixOS `services.llama-cpp` enabled, `package=pkgs.llama-cpp-rocm`, localhost port 11434, context 8192, GPU layers -1 (auto), no uncommented model path in provided snippet. This is *configuration*, not proof of running inference.

**Objective:** identify systemd state, running `llama-server` version/device support, API health and model list. The NixOS systemd service uses DynamicUser and ProtectHome. Do not build another engine, modify service, download model, or repeat GPU enumeration.

**Single read-only fish command (one clipboard paste):**
```fish
begin; printf '== service ==\n'; systemctl is-active llama-cpp.service; set -l pid (systemctl show -P MainPID llama-cpp.service); printf 'service_pid=%s\n' "$pid"; if test -n "$pid"; and test "$pid" -gt 1; printf '== binary version ==\n'; /proc/$pid/exe --version; printf '== backend devices ==\n'; /proc/$pid/exe --list-devices; else; printf 'service process unavailable\n'; end; printf '== health ==\n'; curl -sS -m 5 -w '\nHTTP %{http_code}\n' http://127.0.0.1:11434/health; printf '== model list ==\n'; curl -sS -m 5 -w '\nHTTP %{http_code}\n' http://127.0.0.1:11434/v1/models; end 2>&1 | tail -n 120 | wl-copy
```

**Interpretation:** `/proc/<pid>/exe` may be inaccessible from the interactive user even if service works; report as permission limitation, not a failed HIP backend. The API port could belong to a different process, so correlate with systemd state. Avoid uploading raw local model paths/identifiers to a public GitHub repo. `--version` and `--list-devices` run the binary as a separate short-lived process without loading model weights.

**Acceptance:** service state and PID, binary version/backend enumeration where readable, health/model-list HTTP statuses and content, errors. ChatGPT reviews one output and determines if installed ROCm package already satisfies requirements; no unsupported speed claims.

## Task 02b — optional pinned llama.cpp CPU/Vulkan build (DEFERRED)

Only if the installed ROCm package is too old for Qwen4Exp/PLE, its compiled inference fails, or later controlled comparison requires another backend. `flake.nix` exists but was not built: remote GitHub source lacked `flake.lock`, so Nix could not write an updated lockfile. Generate real lock in a writable location, commit through GitHub, then validate build. Do not replace the working NixOS service without approval.

## Task 03 — single carefully selected model baseline (GATED; assign only after Task 01/02 review)

**Goal:** if the installed ROCm service supports Qwen4Exp/PLE, use it for one selected Apache-2.0 quant+matching PLE and safe text/tool-call smoke. Verify DynamicUser access to GGUF location before loading; no new engine unless needed. Do not download additional model families or vision/projector/MTP until need is proven. ChatGPT chooses exact HF repo, revision, file list, SHA-256, quant and total byte budget **before** Codex runs task.

**Files:** `nix/` runtime profile only if needed; `results/local-model-YYYYMMDD/*` redacted JSONL and concise summary. Start 8K context and conservative VRAM reserve, keep browser active; fall back to CPU if Vulkan fails. Capture physical RAM, VRAM, major faults, swap in/out, TTFT, prompt/decode tok/s, Qwen4 chat-format tool-call JSON, tool-call parse success. Test lazy PLE auto and off only if both load without memory pressure.

**Acceptance:** 3 repeatable short responses and 3 structured tool-call messages with no corruption/hang or sustained swapping. Set `--cache-ram` to an explicit small cap (or 0 under memory pressure), record actual RAM use; `--lazy-mode auto` initially. Failing fit/perf is valid evidence and should stop task. **Rollback:** stop process, remove task-only binaries/config, retain or delete downloaded model per user instruction; no permanent services. Do not claim multi-hour benchmark from a smoke.

## Task 04 — matched FOSS harness A/B (GATED; after model baseline)

**Goal:** Pi vs mini-SWE-agent at identical local inference backend/model/sampler/context/desktop workload; optional OpenCode/Goose only after two baselines are evaluated. Pin harness revisions when assigned. Pi provides llama router integration and native tools; mini-SWE has bash-only action interface. Restrict action scope to throwaway worktrees with network disabled for task execution.

**Files:** small Nix package configs if needed; test harness wrappers only to normalize the same fixtures, `results/harness-YYYYMMDD/` JSONL. Never alter unmodified user repos.

**Method:** BENCHMARKS development tasks then untouched holdout; capture turn counts, prompt sizes, elapsed, tool format errors, patch success and hidden checks. Same inference service shared, sequential paired runs and randomized order; control different tool schemas by reporting actual tokens and calls. **Pi must override default reserveTokens=16384, keepRecentTokens=20000 at 8K/16K context** (candidate 8K=2048/3072; 16K=4096/6144), disable cache warming initially and count compactions. Block external network egress.

**Acceptance:** credible completed-tasks/time comparison and failures with reproducible environment; recommendation reviewed by ChatGPT, not selected by Codex. **Rollback:** delete temporary worktrees and installed isolated binaries.

## Later tasks (not authorized yet)
Existing MoE cache autotune and PLE I/O sweep; MTP vs n-gram; bounded tool outputs; SQLite FTS5 project memory; independent holdout test. New kernels, quant converter, HIP patching and native neural memory require additional evidence and separate precise tasks.
