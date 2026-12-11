# Provisional local FOSS architecture

## Selection rule
The repository name is historical. Choose model + backend + harness jointly by **successful coding work/time**; do not lock Goose in. No cloud APIs, hosted accounts or closed acceleration executables. All code sourced and pinned; ensure model weight license and NOTICE compliance.

## Initial architecture (test, not installed)

```text
terminal / Hyprland -> Pi coding-agent (MIT; provisional)
                    -> localhost llama.cpp OpenAI-compatible endpoint or llama router
                    -> qwen4exp GGUF (Apache-2.0; split main + PLE)
                    -> RDNA2 Vulkan (primary test) / CPU fallback
                    -> src worktree and test runner (restricted permissions)
                    -> per-task JSONL traces + summaries (redacted)
                    -> SQLite FTS project-scoped memory (only if baseline shows gain)
```

Run one local model at a time; keep inference bound to 127.0.0.1; no unsolicited model search/download. Use separate saved configuration profiles and controlled server lifecycle. Maintain distinct CPU-only and Vulkan builds. ROCm/HIP and source-build Strata are comparative backends gated by gfx1032 support and model-quality tests. Do not rely on a vendor Strata binary if its provenance/source and dependency license cannot be audited.

**Harness comparator:** mini-SWE-agent (MIT), minimal bash-only, to test whether model format/tool-call failures dominate. OpenCode (MIT) and Goose (Apache-2.0) are follow-on comparator candidates, not required dependencies. Keep one model/backend/settings constant across harness trials. Aider (Apache-2.0) remains optional, with repo-map/edit semantics to test if needed.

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
