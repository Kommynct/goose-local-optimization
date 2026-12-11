# Codex local execution queue — small, ordered, implementation-ready

**Only execute a task when explicitly assigned.** ChatGPT performs research, comparative architecture and review. Codex does not select a backend/model/harness or expand scope. Read AGENTS and BENCHMARKS; produce reproducible source and JSON evidence. No paid compute. Nix-only dependencies; no global npm/pip or automated `curl | sh`. Preserve user's NixOS configuration.

## Task 01 — read-only backend capability and FOSS audit (FIRST; no model download)

**Goal:** **Vulkan enumeration already confirmed** (RADV RX 6650 XT; sanitized output in `results/preflight-2026-12-11/vulkan.json`). Determine only HIP/KFD device access, `rocminfo` exit status, and FOSS-build requirements. No CPU boost retest, Vulkan re-enumeration, model inference or local system changes.

**Upstream sources:** llama.cpp `d3178706c44cca43ac5f4c37b60715f9aa254938`; Strata `7db50583baa0cb355bcb156cd51651260c771546` and issue #5261. Read their build docs and LICENSE.

**Files:** new `results/local-preflight-YYYYMMDD/backend.json` plus `README.md` (sanitized). No application-source changes.

**Approach:** inspect existing pinned nixpkgs and user-provided Vulkan evidence. Read-only KFD `/dev/kfd` permissions, `/dev/dri` render node presence and HIP/ROCm tool execution with exact exit status; a previous clipboard captured **nothing** for rocminfo, so do not assume failure or success. Investigate kernel/ICD/build target and dependency licenses. Verify current Strata RX6000 package declares gfx1032 if contemplating a separate source build. No model download, no kernel/driver changes or benchmarks invented. **All user diagnostics must be one combined fish-compatible one-liner ending `| wl-copy`; ask for just one pasted output.**

**Acceptance:** `cpu: available`, `vulkan: enumerated (RADV, but inference untested)`, `hip: yes|no|unknown`, relevant exit code, KFD status, Strata package evidence, failure reason and source/driver versions. All commands read-only; redacted environment and minimal file paths. **Rollback:** remove preflight result only; no system changes. **Stop:** any command requires administrator/root changes, fetching a non-FOSS component, or unsupported architecture bypass.

## Task 02 — reproducible minimal llama.cpp CPU + Vulkan builds (after Task 01)

**Goal:** build and smoke test two exact-source llama.cpp binaries; **do not download a model** yet.

**Version:** `ggml-org/llama.cpp@d3178706c44cca43ac5f4c37b60715f9aa254938`. Pin nixpkgs revision in `flake.lock` and fetch hash; do not substitute `latest`. Nixpkgs [llama-cpp derivation](https://github.com/NixOS/nixpkgs/blob/master/pkgs/by-name/ll/llama-cpp/package.nix) already contains CPU-all-variants and Vulkan support; use nixpkgs package override where compatible, or minimal pinned-source derivation if the packaged tag lacks Qwen4 features.

**Files:** `flake.nix`, `flake.lock`, `nix/llama.nix` only if required, `results/local-preflight-YYYYMMDD/builds.json`. No system module edits. Build two independent outputs (CPU-only and `GGML_VULKAN=ON`) without debug log spam; do not build HIP in this task. Prefer pinned nixpkgs CMake, Ninja and Vulkan toolchain; verify exact CMake options in `docs/build.md`.

**Commands expected after implementation:** `nix build .#llama-cpu`, `nix build .#llama-vulkan`, `nix flake check`, built `llama-server --help` and `--list-devices` (adjust only if pinned upstream CLI proves different); capture exact commands and exit codes. These targets are an API to **implement in this task**, not claims they already exist.

**Acceptance:** both builds succeed; `llama-server --list-devices` identifies RX 6650 XT Vulkan rather than software llvmpipe and `--device` option is pinned to its *llama.cpp device name* (not Vulkan GPU index); CPU fallback runs; binary `--version`/help identifies source; build tree reproducible; no model bytes downloaded. FOSS dependency licenses documented. **Rollback:** revert single build commit, delete generated Nix store GC roots if any; leave NixOS config untouched. **Output:** source/build commit SHAs and machine-readable build manifests with duration, compiler, flags, target, backend inventory and errors.

## Task 03 — single carefully selected model baseline (GATED; assign only after Task 01/02 review)

**Goal:** one selected Apache-2.0 quant+matching PLE (or Strata pack+PLE if source-backed AMD path wins plausibility), a functional text inference and safe tool-call smoke. Do not download additional model families or vision/projector/MTP until need is proven. ChatGPT chooses exact HF repo, revision, file list, SHA-256, quant and total byte budget **before** Codex runs task.

**Files:** `nix/` runtime profile only if needed; `results/local-model-YYYYMMDD/*` redacted JSONL and concise summary. Start 8K context and conservative VRAM reserve, keep browser active; fall back to CPU if Vulkan fails. Capture physical RAM, VRAM, major faults, swap in/out, TTFT, prompt/decode tok/s, Qwen4 chat-format tool-call JSON, tool-call parse success. Test lazy PLE auto and off only if both load without memory pressure.

**Acceptance:** 3 repeatable short responses and 3 structured tool-call messages with no corruption/hang or sustained swapping. Set `--cache-ram` to an explicit small cap (or 0 under memory pressure), record actual RAM use; `--lazy-mode auto` initially. Failing fit/perf is valid evidence and should stop task. **Rollback:** stop process, remove task-only binaries/config, retain or delete downloaded model per user instruction; no permanent services. Do not claim multi-hour benchmark from a smoke.

## Task 04 — matched FOSS harness A/B (GATED; after model baseline)

**Goal:** Pi vs mini-SWE-agent at identical local inference backend/model/sampler/context/desktop workload; optional OpenCode/Goose only after two baselines are evaluated. Pin harness revisions when assigned. Pi provides llama router integration and native tools; mini-SWE has bash-only action interface. Restrict action scope to throwaway worktrees with network disabled for task execution.

**Files:** small Nix package configs if needed; test harness wrappers only to normalize the same fixtures, `results/harness-YYYYMMDD/` JSONL. Never alter unmodified user repos.

**Method:** BENCHMARKS development tasks then untouched holdout; capture turn counts, prompt sizes, elapsed, tool format errors, patch success and hidden checks. Same inference service shared, sequential paired runs and randomized order; control different tool schemas by reporting actual tokens and calls. **Pi must override default reserveTokens=16384, keepRecentTokens=20000 at 8K/16K context** (candidate 8K=2048/3072; 16K=4096/6144), disable cache warming initially and count compactions. Block external network egress.

**Acceptance:** credible completed-tasks/time comparison and failures with reproducible environment; recommendation reviewed by ChatGPT, not selected by Codex. **Rollback:** delete temporary worktrees and installed isolated binaries.

## Later tasks (not authorized yet)
Existing MoE cache autotune and PLE I/O sweep; MTP vs n-gram; bounded tool outputs; SQLite FTS5 project memory; independent holdout test. New kernels, quant converter, HIP patching and native neural memory require additional evidence and separate precise tasks.

## First manual command when Task 01 is delegated
Vulkan already detected; **do not re-run**. User requests **one combined command**, one clipboard output. Candidate (fish; do not upload personal group names to GitHub):

```fish
begin; printf '== KFD ==\n'; if test -e /dev/kfd; stat -c '%A %G %n' /dev/kfd; else; printf 'missing\n'; end; printf '== render nodes ==\n'; if test -d /dev/dri; ls -l /dev/dri; else; printf 'missing\n'; end; printf '== groups ==\n'; id -nG; printf '== rocminfo ==\n'; nix -L shell 'nixpkgs#rocmPackages.rocminfo' -c rocminfo; set -l rc $status; printf 'rocminfo_exit=%s\n' $rc; end 2>&1 | wl-copy
```

This emits headers and an exit status even if rocminfo itself has zero output, and includes any stderr. The package attribute is corroborated by nixpkgs' `rocminfo` derivation and package index; on the user's pinned branch it still needs to be evaluated. Distinguish package failure, missing KFD permission and unsupported hardware.
