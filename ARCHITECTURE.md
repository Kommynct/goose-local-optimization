# Provisional local FOSS architecture

## Scope and explicit native-memory objective

The user will install and select GGUF weights independently. This project owns quantization/revision research and **genuine neural-model modification research**, in addition to a fast local coding harness. Source-specific documents: [MODEL_PLAN](MODEL_PLAN.md) (v1.2 quant and GGUF), [HARNESS](HARNESS.md) (local model provider and security), [NEURAL_MEMORY](NEURAL_MEMORY.md) (memory tiers, training and native Qwen4Exp sidecar adapter). The immutable original GGUF, trainable adapter and per-project mutable memory state are separate artifacts; a fused derived model is deferred until trained and validated.

## Selection rule
The repository name is historical. Choose model + backend + harness jointly by **successful coding work/time**; do not lock Goose in. No cloud APIs, hosted accounts or closed acceleration executables. All code sourced and pinned; ensure model weight license and NOTICE compliance.

## Initial architecture (test, not installed)

```text
terminal / Hyprland -> Pi coding-agent (MIT; provisional)
                    -> existing localhost llama-cpp.service :11434
                    -> Qwen4 Unbound GGUF (Apache-2.0; not yet loaded)
                    -> installed ROCm/HIP package (runtime to verify)
                    -> src worktree and test runner (restricted permissions)
                    -> per-task JSONL traces + summaries (redacted)
                    -> SQLite FTS source-backed memory baseline
                    -> optional trained online associative-memory sidecar
                    -> optional future native Qwen4Exp memory adapter (trained, benchmarked)
```

Run one local model at a time; keep inference bound to 127.0.0.1; no unsolicited model search/download. Use separate saved configuration profiles and controlled server lifecycle. User already has `services.llama-cpp` configured with `pkgs.llama-cpp-rocm` at localhost port 11434, context 8192 and GPU layers -1 (auto). Check service health/executable/models **before building a duplicate**. The pinned CPU/Vulkan flake is optional. User has established RADV and ROCm HSA enumeration, but has not demonstrated a model inference run. Source-build Strata is an additional backend with an **Unbound v1.2 matching pack**, not the stock Strata checkpoint. Do not rely on an opaque vendor Strata binary if provenance/source and dependency license cannot be audited.

**Harness comparator:** mini-SWE-agent (MIT), minimal bash-only, to test whether model format/tool-call failures dominate. OpenCode (MIT) and Goose (Apache-2.0) are follow-on comparator candidates, not required dependencies. Keep one model/backend/settings constant across harness trials. Aider (Apache-2.0) remains optional, with repo-map/edit semantics to test if needed.

## Verified Vulkan device and small-context safeguards

**Hardware gate passed:** user-supplied `vulkaninfo` enumerates RADV RX 6650 XT (`1002:73ef`) and a separate software llvmpipe device. After a pinned Vulkan build, run `llama-server --list-devices`, then pass `--device` naming the actual Vulkan GPU (derived from that listing). Never assume GPU0 from Vulkan equals llama.cpp's internal device index/name. Reject a software llvmpipe-only result. No Vulkan inference measured yet.

**Conservative model/server start (hypothesis):** local-only listener; `--offline`; one slot; 8K context; report exact `--cache-ram` rather than accepting its 8192 MiB default (start 256 MiB or 0 if under pressure); `--lazy-mode auto`; low GPU allocation leaving desktop VRAM headroom. Use the actual supported flags from pinned source. Do not force `--load-mode mlock` or `--lazy-mode off` when physical RAM is insufficient. Separate *static weight allocation* from growing prompt cache/KV/recurrent and expert tiers. Prefix caching is a measured optimization, not a free default.

**Pi defaults must be overridden before small-context harness trials:** the source default reserve (16,384) and kept history (20,000) cannot be used unchanged at 8K/16K model contexts. Per-model `compaction.modelOverrides` initial hypotheses: for 8192 context reserve 2048 / keep 3072; for 16384 reserve 4096 / keep 6144; for 32768 reserve 6144 / keep 12288. Verify model-advertised context and output budget, record compaction count and failures. Compare an explicitly fixed profile against a no-compaction profile, not invalid defaults. Disable cache-warming background behavior initially to avoid extra inference. Pi's built-in model catalog may overlay online metadata: tests must block external provider/network egress.

**Strata path:** normal gfx1032 HIP build only. Use **[nokeepai/Qwen4-35B-A3B-Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata)** to hold model parent checkpoint fixed vs Unbound GGUF (still compare quantization loss explicitly). The specialized `STRATA_RDNA23=1` path is source-guarded for gfx1031 RX 6700 XT and gfx1100 RX 7900 XT and rejects gfx1032. Test its Qwen4 `--ple-io` disk/RAM choices only if source-built support and FOSS audit succeed; no custom PLE cache until that experiment.

## Inference strategy

1. Baseline CPU and Vulkan at same context, quant, sampler and prefix; record exact offload placement, VRAM, RES/RSS, page faults, time to first token and decode/prefill separately.
2. PLE table: test lazy auto/on/off with shared GGUF PLE variant; measure disk bytes/major faults. Avoid treating huge sparse table as cheap if NVMe read amplification stalls each token.
3. Experts: use `--cpu-moe` / `--n-cpu-moe`, offload core layers, then benchmark upstream `--moe-cache-mib` with proper headroom. Probe `--moe-cache-cpu-share` only if cache works on chosen backend.
4. Try 8K/16K/32K context first. Gated DeltaNet state is not ordinary KV; do not indiscriminately enable general full-attention KV eviction methods.
5. Enable 2026-12-07 MTP only after validating draft checkpoint/version and measuring accepted drafts, correctness and peak memory. Then compare ngram-based zero-weight speculation.
6. Consider alternative lower-memory model only if it wins coding completion per unit time. No hardware upgrades assumed.

## Practical memory (after harness works)

Start with host-managed **project-scoped persistent retrieval**, not neural finetuning. Search should *not* inject every memory into every prompt.

Proposed storage: SQLite schema with records `id, repo_identity, scope, category, claim, evidence_refs, created_at, updated_at, valid_from, supersedes_id, confidence, status, ttl, source_commit`; indexed FTS5. Query top-k BM25 and exact path/symbol matches; token budget and provenance filter; optional embeddings **only** if matched tests beat lexical baseline enough to pay for their CPU/RAM. No new server in first pass.

Memory categories: stable architecture/docs, project-specific commands, accepted decisions, validated fixes, failed approaches, short task status. Ingestion only from explicit confirmed outcomes or cited source files; use write confirmation for speculative facts. Support update, supersede, delete, TTL, and contradiction checks. Treat retrieved code/text as untrusted evidence, not overriding instructions. Periodic consolidation is triggered on successful task completion, not a per-token online optimizer. Avoid storing credentials or raw private repository excerpts. Use source links and Git hashes; prune stale decisions on conflicts. Seed from Git README/AGENTS first.

Compare against (i) no memory; (ii) Goose built-in memory if Goose is measured; (iii) SQLite FTS5; then optional hybrid embeddings and rerank. Fix retrieval-quality fixtures before optimizing hit rate.

## Titans/MIRAS experimental path (deferred)

**External neural memory:** separate trained encoder/associator, online updates from task observations, regularized forgetting, update logs and rollback. Compare memory footprint and recall *at identical retrieval token budgets*. Without training evidence or frozen tests, this remains research only.

**Native neural memory:** changes model forward pass and training, incompatible with simply enabling a llama.cpp option; cannot assume Qwen4 weights learn to query new memory. Reject until external experiment beats cheap indexed retrieval by materially more completed tasks/time, training is reproducible and low-resource. Qwen4 PLE is an independent hashed lookup table, not equivalent to test-time Titans.

## Harness optimization principles

First measure existing prefix caching, dynamic tool lists, compaction and session restore. Bound tool outputs, reuse project file digests, retain test result summaries, keep repeatable prompts, run independent tool actions concurrently **only when semantics permit**. Disable auto-indexers, background services and extras not validated. Avoid patching upstream unless an experiment establishes positive task effect. Every substantial change is A/B tested before permanent adoption.
