# Decisions — 2026-12-11

Decisions are provisional where marked. Cite RESEARCH for complete sources and limitations.

| ID | Status | Decision | Evidence / reconsider when |
|---|---|---|---|
| D01 | **Accepted constraint** | Entire selected stack must be local and FOSS, including harness, engine, model weights and required plugins. No cloud/paid inference. | User requirement. Current candidates list MIT/Apache-2.0 license. Re-audit dependency binaries before install. |
| D02 | **Revised** | Goose is **not mandatory**. Pi (MIT) is provisional primary harness; mini-SWE-agent (MIT) bash-only challenger. OpenCode (MIT), Goose (Apache-2.0), Aider (Apache-2.0) remain eligible. | Pi direct llama.cpp integration/Nix build; mini-SWE simple actions. No actual local matched benchmark yet; winner must be measured. |
| D03 | **Accepted first baseline** | llama.cpp pinned at d317870 (CPU then Vulkan), use upstream capabilities instead of writing a new MoE engine. | Current Qwen4Exp, PLE lazy, MoE cache, MTP implementation in source; hardware supports no proven backend yet. |
| D04 | **Deferred** | ROCm/HIP before a working CPU+Vulkan reference. | gfx1032 is RDNA2; Strata fix claimed after 0.2.16 but package/run not validated locally; ROCm licensing/runtime and kernel compatibility need checks. |
| D05 | **Provisional alternative** | Compare Strata Compact against llama.cpp GGUF only if FOSS/runtime audit passes and the Qwen quant passes held-out task-quality gate. | Strata Compact 11.49 GB **plus** 11.52 GB PLE; vendor reported 89.3% next-token parity, not proof of coding parity. |
| D06 | **Deferred** | Do not pick a Qwen GGUF quant or download several quants now. | Even published IQ2_M is 23.77 GiB disk model; viable host+VRAM residency and quality untested. |
| D07 | **Accepted approach** | Use existing `--lazy-mode`, CPU-MoE/cache, and model MTP as experiment candidates; no custom optimization before profiling. | Verified llama.cpp source and CLI. GPU in-graph caching feature is CUDA-centric; avoid assuming parity. |
| D08 | **Accepted design** | Persistent memory starts with project-scoped indexed retrieval and explicit provenance, deletion/contradiction support; baseline without memory required. | Goose built-in memory inserts all saved records into prompts; retrieval should minimize token and false-recall cost. |
| D09 | **Deferred** | Native Titans/MIRAS/ATLAS/HOPE or EAGLE/DFlash auxiliary training. | New trained representations are not compatible with unchanged pretrained Qwen4 weights by default; resource/benefit unproven. |
| D10 | **Accepted benchmark rule** | Quality-gated successful coding tasks/time, not token rate; matched fresh worktrees and desktop pressure. | Primary objective and resource ceiling. Use BENCHMARKS before accepting any speed claim. |
| D11 | **FOSS repo metadata** | Research repo uses MIT license for author-created materials and future code; third-party code retains its own license and notices. | Public collaborative FOSS requirement. Change licensing intentionally if copyleft is preferred. |

## Rejected shortcuts
- Treating GGUF byte size or mmap virtual bytes as resident RAM fit.
- Counting extra-high swap usage alone as proof of active thrash.
- Equating Qwen4's pretrained PLE table to online Titans/MIRAS learning.
- Trusting a vendor's BF16 next-token agreement as downstream coding-task equivalence.
- Blindly applying transformer-only KV trimming to QSA+Gated DeltaNet.
- Writing a Goose fork before evaluating built-in extensions and lighter harnesses.
- Selecting FOSS by source-publicity alone without checking license and linked runtime artifacts.

## Open for decision after first local results
Vulkan vs HIP support and overall speed on gfx1032; choice of weight quantization/Strata pack; acceptable context; whether native tool calls or bash-only succeed more; how much memory to reserve for desktop; whether indexed memory beats context compaction. No local measurement yet.
