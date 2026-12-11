# Codex local execution queue — small, ordered, implementation-ready

**Only execute a task when explicitly assigned.** ChatGPT performs research, comparative architecture and review. Codex does not select a backend/model/harness or expand scope. Read AGENTS and BENCHMARKS; produce reproducible source and JSON evidence. No paid compute. Nix-only dependencies; no global npm/pip or automated `curl | sh`. Preserve user's NixOS configuration.

## Task 01 — backend enumeration COMPLETE (2026-12-11)

User ran one combined read-only command; no Codex action needed. Mesa RADV 26.3.1 recognized RX 6650 XT, and ROCm HSA Runtime 1.18 recognized gfx1032 with KERNEL_DISPATCH; `rocminfo_exit=0`, accessible KFD/render node. Sanitized records: [Vulkan](results/preflight-2026-12-11/vulkan.json), [ROCm](results/preflight-2026-12-11/rocm.json). **Do not repeat hardware enumeration or CPU power tuning.** These are device-access results, not valid inference results.

## Task 02 — active service API CONFIRMED; exact binary/backend pending

**Measured (user, 2026-12-11):** `llama-cpp.service` active; `/health` HTTP 200 with `status:ok`; `/v1/models` HTTP 200 with `data:[]`. Model currently **not advertised**, not necessarily absent from disk. ROCm HSA and RADV hardware checks passed separately. No actual model inference yet. Sanitized [service preflight](results/preflight-2026-12-11/service.json).

**Unresolved:** running service executable path/llama.cpp version, HIP backend enumeration; earlier `/proc/$pid/exe` invocations returned no visible text with no exit codes, so nothing is proven about the installed executable. NixOS systemd module defines ExecStart from `cfg.package` and allows reading it through `systemctl show -P ExecStart`. Inspect without restarts/build/downloads.

**Single read-only fish command; ONE clipboard output.** Runs a new *help-only* process using systemd's exact executable, captures failures and versions, does not load weights:
```fish
begin; printf '== active service binary ==\n'; set -l line (systemctl show -P ExecStart llama-cpp.service); set -l exe (string match -r 'path=[^ ;]+' -- "$line" | string replace -r '^path=' ''); if test -n "$exe"; and test -x "$exe"; printf 'executable=%s\n' "$exe"; printf '== installed version ==\n'; "$exe" --version; printf 'version_exit=%s\n' $status; printf '== built-in device list ==\n'; "$exe" --list-devices; printf 'devices_exit=%s\n' $status; else; printf 'service executable unresolved or inaccessible\n'; printf 'systemd_execstart=%s\n' "$line"; end; end 2>&1 | tail -n 120 | wl-copy
```

**Acceptance:** executable resolves to an installed Nix-store path; version and `--list-devices` outputs and statuses captured, or clear failure reason. Never publish raw `systemd_execstart` unreviewed if it ever contains private model paths/tokens; sanitize public result. No further /health or /v1/models requery needed unless service state changes.

**Next decision:** if actual installed llama.cpp release supports Qwen4Exp+PLE, select one memory-feasible model quant+PLE and plan service-accessible staging. If too old, use pinned optional build or minimally update package; do not change persistent NixOS configuration without authorization.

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
