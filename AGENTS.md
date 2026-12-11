# Project instructions

## Non-negotiable
- Entire chosen application stack is local and FOSS: verify SPDX license of harness, model weights, inference engine, extensions and required runtime. No proprietary services, cloud inference, account-required components or unverified closed engine binaries.
- Primary objective: correctly completed coding tasks per wall-clock time. Correctness, repeatability, safety and interactive desktop usability are guardrails. Raw tokens/second alone cannot select a winner.
- ChatGPT owns research, architecture, comparative analysis, test design and repository documentation. Codex only performs machine-local installation, coding to an exact spec, build, measurement and result commits.
- Before edits, read README, this file, DECISIONS and the applicable task. Do not broaden a Codex task or independently redo research.
- Keep research commits distinct from implementation changes; preserve working configs and a CPU-only fallback. No permanent changes to NixOS configuration without explicit task authorization.
- Never commit secrets, identifying local paths, access tokens, browser profiles, private code or unredacted hardware telemetry. This repository is public.
- Prefer nixpkgs and source-pinned Nix; std/existing tools before new dependencies. Avoid global package managers, unreviewed scripts, paid compute and downloads unrelated to an approved experiment.
- Performance preference within quality constraints: runtime > memory > compilation time > binary size. Optimize minimal code/low dependence.
- Do not generate alleged local benchmark numbers. Label vendor claims as **vendor claims**, user diagnostics as **user-supplied**, source inspections as **verified source**, and projections as **hypotheses**.
- In every result capture model/quant hashes, exact commits, settings, memory, tool trace, elapsed time, test outcomes, failure reason and swap/page fault information.
- Recheck upstream flags and license before use; fail visibly with distinct nonzero exits and concise stderr. Avoid routine debug logging and stack traces. Do not use unsafe Rust without prior approval.
- Benchmark on throwaway repos; do not run autonomous shell commands against personal repositories without review. Preserve holdout tasks and avoid leakage/contamination.

## Repo layout
RESEARCH/ARCHITECTURE/DECISIONS describe validated research choices; BENCHMARKS defines evaluation; CODEX_TASKS is implementation authority. Results belong in `results/`, reproducible builds in `nix/`. Keep concise docs updated in place instead of accumulating phase files.

## Codex deliverables
One task at a time. Return Git commit, build status, scripts/config, machine-readable JSON/JSONL and a short failure summary. Do not silently change model, quantization, backend, harness or quality settings. Record deviations for ChatGPT review.
