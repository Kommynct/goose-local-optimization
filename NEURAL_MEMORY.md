# Test-time neural memory and native Qwen4 integration

**Research target:** user requests actual model modifications for Titans/MIRAS-style memory, not only ordinary RAG. This document preserves that objective but separates established facts from untrained design hypotheses. No such module has been implemented.

## Verified sources

- [Titans: Learning to Memorize at Test Time](https://proceedings.neurips.cc/paper_files/paper/2025/hash/a4ca07aa108036f80cbb5b82285fd4b1-Abstract-Conference.html), NeurIPS 2025: short-term attention and learned long-term neural memory updated at test time, with surprise and retention. Requires a trained architecture.
- [MIRAS: It's All Connected](https://arxiv.org/abs/2504.13173), 2025: general design space of associative memory architecture, objective/attentional bias, retention mechanism, and online update; explores Moneta, Yaad and Memora. No MIRAS checkpoint to graft onto Qwen4.
- [ATLAS](https://arxiv.org/abs/2505.23735), [Nested Learning / HOPE](https://research.google/blog/introducing-nested-learning-a-new-ml-paradigm-for-continual-learning/) are relevant training/online-memory research, not llama.cpp runtime flags.
- [Google Research Titans+MIRAS explanation](https://research.google/blog/titans-miras-helping-ai-have-long-term-memory/) differentiates architecture and theoretical framework.
- [lucidrains/titans-pytorch](https://github.com/lucidrains/titans-pytorch) MIT, commit 35a549f137548d48aecc26e33c6f8a34a6efc97c, is an **unofficial PyTorch research implementation**, not a verified pretrained Qwen4 plug-in or low-RAM ROCm solution.
- Qwen4Exp's pretrained PLE is hashed n-gram lookup, **not a trainable Titans memory**.

## Architectures to compare

**A. Source-backed persistent retrieval (non-neural control).** Project-scoped SQLite FTS5 or existing maintained index of confirmed decisions, changed APIs/symbols, previous failures, verified fixes and task status. Each record contains repo scope, evidence/source commit, validity, supersession, deletion and creation time. Retrieval is bounded by token budget and can abstain on missing evidence. Do **not** inject all history into every prompt; ensure stale references are checked. Baseline against memory disabled and existing session compaction.

**B. Genuine external trainable memory.** Learn an encoder/key-value interface and small online-updated associative memory module with a defined prediction/surprise loss, momentum/retention and bounded update cost. It writes **from confirmed tool/test outcomes**, reads candidates and verifies them against source references before returning them to the agent. We can evaluate on modest hardware independently of Qwen4 gradient computation. Name this **Titans/MIRAS-inspired external neural memory**, not native Titans: Qwen4 only consumes text/tool results. Persist separate state per project and checkpoint updates, including rollback/deletion.

**C. Native integrated memory in Qwen4Exp.** Desired eventual modification. Attach a learned memory-read residual and a memory-write mechanism inside the Qwen4 inference graph, likely at one of the ten QSA blocks but only after validating hidden-state shapes and four-stream HC mixing. **Untrained design proposal N1:** take an intermediate h, form key q = Wq(h), retrieve r = MemoryRead(q, S_project), inject h' = h + gate(h) * Wo(r). Update memory state S_project after verified observations with surprise-based associative loss, retention and explicit session lock. Initialize gate/output so disabling adapter reproduces base model exactly. This is a hypothesis, not a tested architecture; could require costly training, impair reasoning, or conflict with Gated DeltaNet state.

Native execution requirements: model converter and tensor names; separate adapter checkpoint schema; modified Qwen4Exp loader and GGML graph; stable session state separate from shared pretrained weights; GPU/CPU kernels or safe fallback; serialization, recovery, deterministic resets; training against frozen BF16 representation, if feasible. A LoRA alone only changes fixed weights and is **not** online Titans memory. If online state changes cannot be undone or scoped, native approach is unsafe for durable coding facts.

## Training and data protocol

1. Construct licensed public coding project memory tasks: decisions across sessions, renamed symbol, updated API, new failing test, successful repair, deliberate conflicting/obsolete note, explicit deletion, cross-project negative case. Freeze independent repositories and post-cutoff checks.
2. Evaluate A with BM25/FTS5 and optional lightweight embeddings under identical retrieved-token budgets. Include data provenance and false-recall controls.
3. Train a small B with development tasks and heldout repositories; compare learned vs random weights, update rules, forgetting and online write cost. Avoid accepting a model that memorizes its own hallucinations.
4. Only if B is useful, test native N1 on tiny synthetic QSA/GDN approximations; verify zero-gate exact baseline before consuming full Qwen4 compute.
5. Assess whether frozen Qwen4 representations can be cached for training an adapter, or if end-to-end gradients require too much RAM/VRAM. Do not assume full BF16 56B training or BF16 forward+backward fits this GPU.
6. If feasible, implement a gated adapter sidecar + runtime graph with pinned model lineage; train and compare against A, B and unmodified Qwen4 using heldout coding tasks. Then consider a fused modified GGUF.

## Runtime correctness

- Per-repo/project namespaces. Concurrent sessions must not mutate shared weights accidentally; distinguish inference weights, optimizer state, and persistent learned-memory state.
- All persistent writes trace to verified source commits/tests; update, correction, forget, explicit deletion, transactional checkpoint and restore supported. Neural forget gates alone do not guarantee erasure.
- Memory reads treated as untrusted suggestions, with citation/commit checks. No persistent raw credentials or secrets. Prevent prompt injection and cross-repo fact leakage.
- Keep bounded memory parameters, update times, CPU/GPU allocations, online learning rates, regularization and replay buffers. No continuous background training without actual instrumentation.
- Frozen negative controls: no memory, stale memory, poisoned memory, random untrained adapter, memory from unrelated repo, zero-gate adapter and read-only A retrieval.

## Benchmarks and promotion

Measure evidence-supported recall, exact outdated/deleted rejection, cross-project leakage, recall under contradictory versions, write/read latency, project-specific retrieval tokens, learned adaptation stability, context size, session state bytes, real coding-test pass rate and **completed tasks per total wall time**.

Use coding-specific cross-session fixture suites as primary; [LongMemEval](https://github.com/xiaowu0162/LongMemEval) and [LoCoMo](https://github.com/snap-research/locomo) can provide optional recall checks, but chat-memory benchmark scores alone do not prove coding benefit. Compare A, B, C at the same task fixtures, token budget, source evidence and time accounting.

**Stop conditions:** degraded coding success; increased false/stale recall; unbounded state or compromised deletion; trainable module too slow; missing backend kernel; need for paid compute or unavailable large training memory. A failed native experiment remains documented, and original GGUF plus A stays fully usable.
