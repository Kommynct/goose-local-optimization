# Codex local execution queue — small, ordered, implementation-ready

**Only execute a task when explicitly assigned.** ChatGPT performs research, comparative architecture and review. Codex does not select a backend/model/harness or expand scope. Read AGENTS and BENCHMARKS; produce reproducible source and JSON evidence. No paid compute. Nix-only dependencies; no global npm/pip or automated `curl | sh`. Preserve user's NixOS configuration.

## Task 01 — backend enumeration COMPLETE (2026-12-11)

User ran one combined read-only command; no Codex action needed. Mesa RADV 26.3.1 recognized RX 6650 XT, and ROCm HSA Runtime 1.18 recognized gfx1032 with KERNEL_DISPATCH; `rocminfo_exit=0`, accessible KFD/render node. Sanitized records: [Vulkan](results/preflight-2026-12-11/vulkan.json), [ROCm](results/preflight-2026-12-11/rocm.json). **Do not repeat hardware enumeration or CPU power tuning.** These are device-access results, not valid inference results.

## Task 02 — reproducible minimal llama.cpp CPU + Vulkan builds (after Task 01)

**Goal:** execute the minimal pinned llama.cpp Nix Vulkan build already authored by ChatGPT, inspect usable backend devices, and later verify CPU fallback. **Do not download a model** yet. No Codex coding work is required for initial build attempt.

**Version:** `ggml-org/llama.cpp@d3178706c44cca43ac5f4c37b60715f9aa254938`. Pin nixpkgs revision in `flake.lock` and fetch hash; do not substitute `latest`. Nixpkgs [llama-cpp derivation](https://github.com/NixOS/nixpkgs/blob/master/pkgs/by-name/ll/llama-cpp/package.nix) already contains CPU-all-variants and Vulkan support; use nixpkgs package override where compatible, or minimal pinned-source derivation if the packaged tag lacks Qwen4 features.

**Files:** [`flake.nix`](flake.nix) is now pre-authored from the pinned upstream source package. Source revisions are embedded; `flake.lock` and NAR hashes are not yet generated because this agent cannot execute Nix. If evaluation succeeds, commit Nix-generated `flake.lock` in a follow-up; never invent its contents. Sanitized build results go in `results/local-preflight-YYYYMMDD/builds.json`. No system module edits. Initial run builds Vulkan only; CPU fallback follows. HIP build is **separate** to keep failure diagnosis and compilation costs controlled.

**First user-run smoke (one combined fish command, clipboard):**

```fish
begin; set -l tmp (mktemp -d); printf '== pinned Vulkan build/device list ==\n'; nix -L shell --output-lock-file "$tmp/flake.lock" 'github:Kommynct/goose-local-optimization#llama-vulkan' -c llama-server --list-devices; set -l rc $status; printf 'llama_vulkan_exit=%s\n' $rc; if test -s "$tmp/flake.lock"; printf '== generated flake.lock ==\n'; cat "$tmp/flake.lock"; else; printf 'flake_lock_missing\n'; end; rm -f "$tmp/flake.lock"; rmdir "$tmp"; end 2>&1 | tail -n 200 | wl-copy
```

**First attempt `38ae313` failed before compilation:** remote GitHub flake has no `flake.lock`, and Nix tried to write it back to a read-only source (`cannot write modified lock file`). This is an evaluation/lockfile-output issue, not a failed Vulkan build. The corrected one-liner uses Nix's documented `--output-lock-file` to create the real lock in a temporary writable directory. It attempts the build and prints the exact generated JSON plus its exit code in **one clipboard response**. ChatGPT must inspect and commit that lock through GitHub before declaring the Nix build reproducible. Nix docs: https://nix.dev/manual/nix/2.20/command-ref/new-cli/nix3-shell . If subsequent evaluation or build fails, inspect the actual stderr; do not claim success. No model weights, permanent NixOS configuration, or background service.

**Acceptance:** first Vulkan build succeeds and `llama-server --list-devices` reports hardware RADV RX 6650 XT rather than llvmpipe, with actual llama.cpp device name; then CPU fallback builds in separate run. Check versions and dependency source. Input URLs are pinned to full Git SHAs; complete lockfile integrity pending Nix generation. No model bytes downloaded. FOSS dependency licenses documented. **Rollback:** revert single build commit, delete generated Nix store GC roots if any; leave NixOS config untouched. **Output:** source/build commit SHAs and machine-readable build manifests with duration, compiler, flags, target, backend inventory and errors.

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

## Earlier preflight command (COMPLETE, not to repeat)
Vulkan already detected; **do not re-run**. User requests **one combined command**, one clipboard output. Candidate (fish; do not upload personal group names to GitHub):

```fish
begin; printf '== KFD ==\n'; if test -e /dev/kfd; stat -c '%A %G %n' /dev/kfd; else; printf 'missing\n'; end; printf '== render nodes ==\n'; if test -d /dev/dri; ls -l /dev/dri; else; printf 'missing\n'; end; printf '== groups ==\n'; id -nG; printf '== rocminfo ==\n'; nix -L shell 'nixpkgs#rocmPackages.rocminfo' -c rocminfo; set -l rc $status; printf 'rocminfo_exit=%s\n' $rc; end 2>&1 | wl-copy
```

This emits headers and an exit status even if rocminfo itself has zero output, and includes any stderr. The package attribute is corroborated by nixpkgs' `rocminfo` derivation and package index; on the user's pinned branch it still needs to be evaluated. Distinguish package failure, missing KFD permission and unsupported hardware.
