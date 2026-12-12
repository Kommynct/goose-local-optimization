# Decisions — 2026-12-11

Decisions are provisional where marked. Cite RESEARCH for complete sources and limitations.

| ID | Status | Decision | Evidence / reconsider when |
|---|---|---|---|
| D01 | **Accepted constraint** | Entire selected stack must be local and FOSS, including harness, engine, model weights and required plugins. No cloud/paid inference. | User requirement. Current candidates list MIT/Apache-2.0 license. Re-audit dependency binaries before install. |
| D02 | **Revised** | Goose is **not mandatory**. Pi (MIT) is provisional primary harness; mini-SWE-agent (MIT) bash-only challenger. OpenCode (MIT), Goose (Apache-2.0), Aider (Apache-2.0) remain eligible. | Pi direct llama.cpp integration/Nix build; mini-SWE simple actions. No actual local matched benchmark yet; winner must be measured. |
| D03 | **Accepted first baseline** | llama.cpp pinned at d317870 (CPU/Vulkan Nix build definition committed); use upstream capabilities rather than writing MoE engine. | RADV device visible; compiled inference not yet tested. Nix derivation **unbuilt** until local run. |
| D04 | **Preflight complete, inference unverified** | Evaluate HIP next to Vulkan, but don't assume performance advantage until an actual compiled HIP llama.cpp/Strata kernel runs. | `rocminfo` exit 0, HSA runtime 1.18, gfx1032 `KERNEL_DISPATCH`, accessible KFD/render node. No model result. |
| D05 | **Provisional alternative** | Compare **nokeepai Unbound-Strata v1.2 Compact** against Unbound-GGUF v1.2; NEVER use stock Strata as an equivalent Unbound checkpoint. | Author-published separate Unbound-Strata Apache-2.0 repo, 11.49 GB Compact + 11.52 GB mandatory PLE. Same BF16 parent but distinct quant, untested coding quality. |
| D06 | **Deferred** | Do not pick a Qwen GGUF quant or download several quants now. | Even published IQ2_M is 23.77 GiB disk model; viable host+VRAM residency and quality untested. |
| D07 | **Accepted approach** | Use existing `--lazy-mode`, CPU-MoE/cache, and model MTP as experiment candidates; no custom optimization before profiling. | Verified llama.cpp source and CLI. GPU in-graph caching feature is CUDA-centric; avoid assuming parity. |
| D08 | **Accepted design** | Persistent memory starts with project-scoped indexed retrieval and explicit provenance, deletion/contradiction support; baseline without memory required. | Goose built-in memory inserts all saved records into prompts; retrieval should minimize token and false-recall cost. |
| D09 | **Deferred** | Native Titans/MIRAS/ATLAS/HOPE or EAGLE/DFlash auxiliary training. | New trained representations are not compatible with unchanged pretrained Qwen4 weights by default; resource/benefit unproven. |
| D10 | **Accepted benchmark rule** | Quality-gated successful coding tasks/time, not token rate; matched fresh worktrees and desktop pressure. | Primary objective and resource ceiling. Use BENCHMARKS before accepting any speed claim. |
| D11 | **FOSS repo metadata** | Research repo uses MIT license for author-created materials and future code; third-party code retains its own license and notices. | Public collaborative FOSS requirement. Change licensing intentionally if copyleft is preferred. |
| D12 | **Verified hardware** | Mesa RADV Vulkan RX 6650 XT is enumerated; do not rerun basic detection. Use `--list-devices` and explicit GPU selection after a llama.cpp build. | User `vulkaninfo --summary`: API 1.4.363, Mesa 26.3.1, 1002:73ef; llvmpipe is CPU fallback. No inference run yet. |
| D13 | **Excluded optimization** | Never enable Strata `STRATA_RDNA23=1` on gfx1032. Ordinary Strata HIP remains a possible comparison. | Verified device guard in `engine/src/q4lite/q4_rdna23.cu` rejects gfx1032. |
| D14 | **Baseline guardrail** | Explicit bounded llama.cpp RAM prompt cache and adjusted Pi compaction reserve/keepRecent before 8K/16K benchmarks. | Current llama.cpp defaults cache cap 8192 MiB; Pi reserve 16,384 and keepRecent 20,000 are incompatible with small context. |
| D15 | **Verified hardware** | ROCm HSA preflight passed on gfx1032; no more KFD or rocminfo diagnostics unless regression. | User output: exit 0, ROCk loaded, kernel dispatch supported, 32 CU, wavefront 32, HSA runtime 1.18. |
| D16 | **Optional fallback** | Keep pinned `flake.nix` CPU/Vulkan builds, but inspect existing ROCm service first. | First remote-flake attempt failed while writing missing lockfile, before compilation. |
| D17 | **New first runtime target** | Reuse user-configured NixOS `llama-cpp.service` on 127.0.0.1:11434; check status, installed executable/version/backend and model list with no modifications. | User reports `pkgs.llama-cpp-rocm`, 8K context; module at nixpkgs f13cc22 verified. |
| D18 | **Layer semantics** | `n-gpu-layers=-1` is auto, not all. Do not change before measuring placement. | Verified `common/arg.cpp` upstream. |

| D19 | **API confirmed, model absent from list** | Reuse healthy existing service; determine actual executable version and ROCm devices before loading any model or trying another build. | User runtime: systemd active, /health HTTP 200, /v1/models HTTP 200 with `data:[]`; prior /proc executable calls blank without exit codes. |

| D20 | **Accepted scope** | User owns local GGUF download and installation. Stop repeated backend/service diagnostics; ChatGPT designs model selection/modification and agent layer. | User correction 2026-12-11. Local service already healthy with no model advertised at last check. |
| D21 | **Provisional exact release** | Use author's Unbound **v1.2** GGUF and matching PLE. IQ3_XXS first standard fit/quality trial; IQ2_M fallback, IQ3_M higher-fidelity candidate if headroom. | Author GGUF card; ~26 GiB disk total for IQ3_XXS+IQ4_NL PLE, likely requires streaming. Not locally benchmarked. |
| D22 | **Actual model modification objective** | Research a **trained online neural-memory** adapter inside Qwen4Exp. Original GGUF remains immutable until modification is trained and validated; separate sidecar/runtime state first. | Titans/MIRAS primary papers and llama.cpp graph/architecture guide. Full 56B gradient training infeasible to assume on 8 GiB GPU. |
| D23 | **Harness protocol** | Start Pi with **custom OpenAI-completions** provider to existing 127.0.0.1:11434/v1; mini-SWE-agent v2 dedicated *text-based* bash model is fallback if native tool calls fail. | Verified Pi models docs and mini-SWE source. Pi special router is not required. |
| D24 | **Security gate** | Scratch/sandboxed working directories and restricted OS permissions are necessary for untrusted agent shell commands. Permission prompts and regex filters alone do not isolate the host. | Pi upstream security docs. |

| D25 | **Experimental, not qualified** | Screen compact inference buffers and four CPU threads with RAM prompt cache disabled; preserve GGUF, 8K, MTP and the swap guard. | User-reported live validation abort after 14 workflow/42 integration passes; previous GPU-reserve screen did not eliminate host swapping. [Candidate and diagnostics](PI_WORKFLOW.md#memory-pressure-candidate). |

| D26 | **Experimental, not qualified** | Test direct I/O with explicit lazy PLE, retaining compact compute settings and the original swap guard. | Compact screen aborted at startup/first protocol case; verified pinned loader eagerly prefetches normal mappings and supports lazy mappings alongside direct I/O. [Direct loading experiment](PI_WORKFLOW.md#direct-loading-candidate). |

## Rejected shortcuts
- Treating GGUF byte size or mmap virtual bytes as resident RAM fit.
- Counting extra-high swap usage alone as proof of active thrash.
- Equating Qwen4's pretrained PLE table to online Titans/MIRAS learning.
- Trusting a vendor's BF16 next-token agreement as downstream coding-task equivalence.
- Blindly applying transformer-only KV trimming to QSA+Gated DeltaNet.
- Writing a Goose fork before evaluating built-in extensions and lighter harnesses.
- Selecting FOSS by source-publicity alone without checking license and linked runtime artifacts.

## Open for decision after first local results
Vulkan vs HIP **compiled inference performance** on gfx1032 (both have detected GPU); Unbound v1.2 GGUF vs Unbound-Strata v1.2 quant fidelity and residency; acceptable context; native tool-call vs bash-only success; desktop memory reserve; indexed memory vs compaction. No model benchmark yet.
