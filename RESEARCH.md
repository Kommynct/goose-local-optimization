# Research record — 2026-12-11

Labels: **SOURCE** = inspected upstream file or official card; **VENDOR** = unreplicated author benchmark/claim; **UNKNOWN** = requires local verification. The date and commit pins below are essential; update this document as upstream changes.

## Source snapshot

| Source | Revision / authority |
|---|---|
| llama.cpp | `d3178706c44cca43ac5f4c37b60715f9aa254938` on master (2026-12-11): [model](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/src/models/qwen4exp.cpp), [PLE](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/models.md), [MoE cache](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/moe-cache.md), [speculation](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/speculative.md), [CLI](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/common/arg.cpp) |
| Pi | `earendil-works/pi` MIT; [local llama router](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/llama-cpp.md) and [custom endpoints](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md); main moving, pin at implementation |
| Goose | `bcf21779dd7cfaa0ad5bee9c882d8de95044bd2f` (2026-12-10), Apache-2.0; [built-in memory](https://github.com/aaif-goose/goose/blob/bcf21779dd7cfaa0ad5bee9c882d8de95044bd2f/documentation/docs/mcp/memory-mcp.md), [agent loop](https://github.com/aaif-goose/goose/blob/bcf21779dd7cfaa0ad5bee9c882d8de95044bd2f/crates/goose/src/agents/state_machine_builder.rs) |
| Strata | `Niko1221/Strata@7db50583baa0cb355bcb156cd51651260c771546`, MIT; [AMD guide](https://github.com/Niko1221/Strata/blob/main/docs/AMD_HIP.md), [older GPUs](https://github.com/Niko1221/Strata/blob/main/docs/OLDER_GPUS.md), [source build](https://github.com/Niko1221/Strata/blob/main/docs/SOURCE_INSTALL.md); gfx1032 [issue #5261](https://github.com/Niko1221/Strata/issues/5261) |
| Other harnesses | [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) MIT, [OpenCode](https://github.com/anomalyco/opencode) MIT, [Aider](https://github.com/Aider-AI/aider) Apache-2.0. [Nix pi source build](https://github.com/earendil-works/pi/blob/main/README.md) verified. |
| Official Qwen4 | [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), Apache-2.0; [HF engineering overview](https://huggingface.co/blog/qwen4); [vLLM architecture](https://vllm-project.github.io/2026/12/04/qwen4-35b-a3b.html). |
| Target modified model | [nokeepai Unbound v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound), [GGUF](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF) **and [Unbound-Strata](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata)** are Apache-2.0 author-published variants, all claiming derivation from **same Unbound v1.2 BF16 checkpoint**. Snapshot verified Dec 11, 2026. Pin HF revision and full SHA-256 before actual download. |

## Verified local preflight and new source findings (2026-12-11)

- **User-measured Vulkan status:** RADV GPU `RX 6650 XT (RADV NAVI23)` API 1.4.363, Mesa 26.3.1; enumerated under vendor 0x1002/device 0x73ef. llvmpipe also enumerated and is *CPU*, not a valid GPU benchmark. Display extension warnings were non-fatal. **Meaning:** Vulkan driver visibility is proven; actual llama.cpp Vulkan compute, Qwen4 quant kernels and performance remain unverified. Record: [`results/preflight-2026-12-11/vulkan.json`](results/preflight-2026-12-11/vulkan.json).
- **ROCm HSA preflight PASSED on this user's device:** `rocminfo` exit 0, kernel `ROCk module is loaded`, runtime 1.18, GPU agent `gfx1032`, KERNEL_DISPATCH, wavefront 32, 32 CU, GPU pool 8,372,224 KB and accessible `/dev/kfd` + render node. This verifies HSA device access, not a compiled HIP kernel nor full ROCm GPU libraries. Sanitized [`rocm.json`](results/preflight-2026-12-11/rocm.json). [ROCm/TheRock Linux matrix](https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md) also lists gfx1032 but is not a substitute for inference validation. HIP merits follow-up after a Vulkan reference; **stop repeating preflight**. Audit runtime/linked components against FOSS requirement before installing additional dependencies.
- **Caution: Strata `STRATA_RDNA23=1` is NOT a gfx1032 optimization.** [Actual device guard](https://github.com/Niko1221/Strata/blob/7db50583baa0cb355bcb156cd51651260c771546/engine/src/q4lite/q4_rdna23.cu#L76-L123) only activates on specific gfx1100 RX 7900 XT / gfx1031 RX 6700 XT combinations and rejects other cards, including this RX 6650 XT. The *ordinary* gfx1032 HIP build remains eligible ([packaging script](https://github.com/Niko1221/Strata/blob/7db50583baa0cb355bcb156cd51651260c771546/tools/packaging/build_hip_linux.sh)); do not force the specialized switch or extrapolate benchmark gains.
- **Strata already has PLE storage-tier controls** (`--ple-io auto|direct|ram|mmap`, `--ram-budget-mib`, `--ram-reserve-mib`) in [Qwen4 q4lite engine](https://github.com/Niko1221/Strata/blob/7db50583baa0cb355bcb156cd51651260c771546/engine/src/q4lite/q4_main.cpp#L698-L729). It can perform direct SSD lookups instead of pinning the entire PLE table; page-cache, SSD read latency and expert contention still require real measurement. A Qwen4-specific [PLE hash implementation](https://github.com/Niko1221/Strata/blob/7db50583baa0cb355bcb156cd51651260c771546/engine/include/strata/q4lite/q4_ple.hpp) indexes 16 rows/token. **Do not copy the 320M-row/160-value constants from Strata's older Flash-Next generic reader and incorrectly label them Qwen4.**
- **llama.cpp selection and memory:** [arg.cpp](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/common/arg.cpp) supports `--list-devices`, `--device <list>`, `--lazy-mode on|auto|off`, `--load-mode` and `--cache-ram`; [server README](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/tools/server/README.md) documents an **8,192 MiB default ceiling** for RAM prompt cache (not necessarily preallocated). Baseline must set an explicit smaller cap and measure reuse rather than silently allowing a cache to consume most available memory.
- **Pi compaction setting is incompatible with a small context by default.** [Pi compaction source](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/src/core/compaction/compaction.ts) uses `reserveTokens=16384`, `keepRecentTokens=20000`; threshold is `contextTokens > contextWindow - reserveTokens`. At 8K, that can trigger compaction even with minimal context; for 16K, threshold is nonpositive. Set per-model overrides first and test short task runs *without* automatic compaction loops. Consider initial 8K `(reserve=2048,keepRecent=3072)`, 16K `(4096,6144)`, 32K `(6144,12288)` as **untested starting settings**. [Docs](https://github.com/earendil-works/pi/blob/7cf495dd7a90b837afe3ca5eaf35180f561e4b8f/packages/coding-agent/docs/settings.md).

## Qwen4 architecture (SOURCE, official card)

40 decoder layers: ten repeats of 3 Gated DeltaNet layers + 1 Qwen Sparse Attention (QSA) layer. Each layer has 256 routed experts, of which 8 plus 1 shared expert execute/token; 2048 hidden dimension, 4 gated-residual streams, top 512 QSA blocks (~2048 attended tokens), native context limit 1,048,576. Approx. 35B backbone and 20.48B hashed PLE/Engram rows (10,000,000 x 2048), **~56B total stored parameters despite '35B' model name**. Active backbone per token ~3–3.8B depending convention; active count is **not** RAM size. Only QSA layers use conventional KV; Gated DeltaNet also maintains recurrent states. One updated MTP layer released 2026-12-07. Qwen4's PLE table is a pretrained n-gram lookup, **not** a Titans test-time trainable memory and not an agent memory store. [Official](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [vLLM](https://vllm-project.github.io/2026/12/04/qwen4-35b-a3b.html)

## GGUF memory arithmetic (published model-card sizes, not local measurements)

nokeepai's GGUF splits model main+MTP and a separate PLE; quoted **GiB** as published:

| Quant | Main | PLE | Total | Finding |
|---|---:|---:|---:|---|
| IQ2_M | 13.04 | 10.73 | **23.77** | smallest published in that repository, still > ~23 GiB RAM *before* runtime |
| RCO-IQ3_XXS | 14.47 | 10.73 | 25.20 | higher main precision, larger |
| IQ3_XXS | 15.27 | 10.73 | 26.00 | not a resident-RAM fit |
| IQ4_XS | 19.28 | 10.73 | 30.01 | large desktop cost |
| Q4_K_M | 21.63 | 13.11 | 34.74 | not a practical fully resident baseline |

Source: [GGUF model card](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF). **Disk, mmap virtual bytes, resident physical RAM, VRAM and KV/recurrent/compute buffers are distinct.** GPU offload reduces host-resident weight needs, but desktop RAM is currently constrained and lazy PLE/expert reads can cause NVMe stalls. Do not infer success from being able to mmap or from the file fitting on disk. At 95 GiB free, plan downloads carefully and keep one selected variant.

**Strata alternative (SOURCE model card + VENDOR claims):** MIT engine/source; **[nokeepai's Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata)** offers a format matched to *the same modified Unbound source model* as the GGUF. Compact is 11.49 GB **plus mandatory 11.52 GB PLE** = 23.01 GB decimal (~21.43 GiB) before runtime/VRAM/caches, not an 11.49 GB complete model. Optional 0.38 GB MTP. This pack is distinct from [strata-engine stock Qwen4 Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata); **never use the stock pack as though it were Unbound**. The author says Unbound v1.2 inherits original PLE/vision unchanged and Compact works from 6 GiB VRAM by streaming; this is *vendor claim* not local verification. Quant differences mean task quality may diverge even at identical base checkpoint; compare 8K workload quality and total throughput. Balanced + PLE ~34.16 GB. **Before download** validate exact SHA-256 from source `SHA256SUMS.txt` and model compatibility with the pinned Strata version.

## Implemented upstream mechanisms (SOURCE)

- **llama.cpp Qwen4:** Qwen4Exp graph including QSA, Gated DeltaNet, PLE, HC, MTP [source](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/src/models/qwen4exp.cpp). Check actual GGUF load and image/tool request; source implementation does not certify correctness on this GPU.
- **PLE split:** `--shard` or `--ple` can replace the PLE table. Conversion supports separate PLE precision and `--tensor-type` overrides [docs/models.md](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/models.md), [llama-quant.cpp](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/src/llama-quant.cpp). Use matched version, never mix incompatible PLE.
- **Lazy PLE:** `--lazy-mode on|auto|off`; default auto reads eligible >4 GiB tensors on demand through mmap [common/arg.cpp](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/common/arg.cpp). Useful to *test*, potentially slow with random PLE reads.
- **MoE placement:** `--cpu-moe`, `--n-cpu-moe`, `--override-tensor` are implemented. `--moe-cache-mib` and `--moe-cache-cpu-share` expose expert caching; source and [tuner](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/scripts/moe-cache-tune.py). CUDA has enhanced in-graph handling; **Vulkan/HIP equivalence is NOT established**. Linux direct I/O for oversize host experts is documented. Tests before custom caching.
- **MTP:** `--spec-type draft-mtp --spec-draft-n-max 3` available, source [speculative.md](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/speculative.md), [HF day-0 guide](https://huggingface.co/blog/qwen4). Need actual quant MTP metadata compatibility and acceptance on gfx1032.
- **Draftless speculation:** `ngram-simple`, `ngram-map-k`, `ngram-mod` upstream; cheaper first than training EAGLE/DFlash auxiliaries. Long draft verification may **worsen** slow CPU/PCIe bottlenecks.
- **Goose memory:** built-in MCP memory writes project/global files but [documentation](https://github.com/aaif-goose/goose/blob/bcf21779dd7cfaa0ad5bee9c882d8de95044bd2f/documentation/docs/mcp/memory-mcp.md) says it inserts *all* memories into each session's prompts. Thus good simple baseline, not a scalable retrieval store.
- **Pi:** Nix source build, local llama router and OpenAI-compatible custom endpoint, project instructions, session persistence, local reasoning level control [docs](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/llama-cpp.md). Better-sized initial integration target than custom Goose patches (hypothesis).
- **mini-SWE-agent:** bash-only action path, can function without native tool-calling support; [upstream README](https://github.com/SWE-agent/mini-swe-agent). Untrusted shell in throwaway worktrees only.
- **Strata gfx1032:** [issue #5261](https://github.com/Niko1221/Strata/issues/5261) matches PCI ID 1002:73ef and reports a packaged target fix at 0.2.16 (2026-11-20); older AMD_HIP guide still lists only gfx1030/31. This is a **maintainer claim**, not a validated current gfx1032 runtime on this user's NixOS. Recheck package manifest/source before testing.
- **Nix package trap:** `nixpkgs#goose` currently denotes [pressly/goose SQL migrations](https://github.com/NixOS/nixpkgs/blob/master/pkgs/by-name/go/goose/package.nix), **not** aaif Goose; use pinned upstream source if choosing Goose. Nixpkgs [llama-cpp](https://github.com/NixOS/nixpkgs/blob/master/pkgs/by-name/ll/llama-cpp/package.nix) supports Vulkan/HIP switches; branch package version may lag required features.

## Candidate ranking — hypothesis, not speed results

| Priority | Candidate | Value | Risk / gate |
|---|---|---|---|
| 1 | Reproducible llama.cpp Vulkan vs CPU, minimal Pi harness | working FOSS reference, prompt reuse and direct local control | Vulkan ICD/Qwen4 kernel support, tool reliability |
| 2 | **Unbound-Strata v1.2** Compact+PLE on source-backed HIP engine | lower disk footprint and streaming; same parent checkpoint as Unbound GGUF | gfx1032 compiled HIP kernels untested; quant drift may reduce coding quality |
| 3 | PLE lazy/off + host residency, MoE cache and quant offload placement | most plausible hardware bottleneck on 8 GiB/23 GiB | page faults, PCIe, shared desktop memory |
| 4 | Qwen MTP and n-gram speculation | existing code, low implementation effort | accepted draft length vs extra memory/verification overhead |
| 5 | Prompt-prefix caching, bounded tool output and persistent indexed memory | fewer repeated prefills/roundtrips, likely useful even if decode slow | context/tool-call correctness and retrieval false positives |
| 6 | mini-SWE-agent vs Pi/Goose/OpenCode matched tasks | tool semantics can dominate token speed | methodology/format differences |
| 7 | expert-specific requantization or custom GPU kernel | possible large gains after profiling | heavy engineering; quality validation |
| 8 | EAGLE-3/DFlash, native Titans/MIRAS, H2O/SnapKV/Quest custom ports | interesting research | extra compatible weights, online training, sparse/recurrent incompatibility; **defer** |


## Existing server API verified, binary identity pending (2026-12-11)

**USER RUN:** `systemctl is-active llama-cpp.service` => `active`; `GET /health` HTTP 200 `{"status":"ok"}`; `GET /v1/models` HTTP 200 `{"data":[],"object":"list"}` on localhost:11434. **No model advertised**, but this does not establish no GGUF on disk or prove whether router mode is enabled. Unexecuted binary capabilities still unknown: previous invocations of `/proc/<pid>/exe --version` and `--list-devices` yielded *no visible output without captured statuses*. The **next** read-only check should parse the executable from `systemctl show -P ExecStart`, invoke that exact executable and capture exit codes. No redundant CPU/Vulkan/ROCm preflight, model downloads, repeated API checks or Nix builds. Sanitized [service result](results/preflight-2026-12-11/service.json).

## Existing NixOS ROCm service — first runtime target (2026-12-11)

**User configuration, not verified operation:** `services.llama-cpp` enabled with `package=pkgs.llama-cpp-rocm`, `settings.host=127.0.0.1`, `settings.port=11434`, `settings.ctx-size=8192`, `settings.n-gpu-layers=-1`; model commented out. Earlier GitHub-flake attempt failed when Nix tried to write a missing lock file to a read-only source; it **never reached compilation**. Use existing server first.

**Verified source:** [NixOS module at f13cc22](https://github.com/NixOS/nixpkgs/blob/f13cc2263db2091fb4650f8029eb334455cbde33/nixos/modules/services/misc/llama-cpp.nix) runs `llama-server` from `cfg.package` and converts `settings` to CLI arguments. It uses `DynamicUser=true`, `ProtectHome=true`, `WorkingDirectory=/var/lib/llama-cpp`, `LLAMA_CACHE=/var/cache/llama-cpp`, `PrivateDevices=false`. [Nixpkgs package source](https://github.com/NixOS/nixpkgs/blob/f13cc2263db2091fb4650f8029eb334455cbde33/pkgs/by-name/ll/llama-cpp/package.nix) declares v1.1.1 and `GGML_HIP` when ROCm enabled; **actual `pkgs.llama-cpp-rocm` version/definition is not yet verified**, and could be overridden.

**Layer semantics:** [upstream llama.cpp parser](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/common/arg.cpp) maps `n-gpu-layers=-1` to `auto`; `-2`/`all` requests full offload. This does not imply enough 8 GiB VRAM for Qwen4. No model setting shown does not prove an empty router: cached models may be available. Probe `GET /health`, `GET /v1/models`, binary version and `--list-devices` before any new download/build. Avoid raw service journals or private model paths in public results.

## Initial Nix build source design (unexecuted, optional)

Pinned source inputs are now in [`flake.nix`](flake.nix): nixpkgs `f13cc2263db2091fb4650f8029eb334455cbde33` (matches the previously reported NixOS snapshot) and llama.cpp `d3178706c44cca43ac5f4c37b60715f9aa254938`. Reuse [upstream's own CMake/Nix package](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/.devops/nix/package.nix) through `callPackage` with `useWebUi=false`, `useBlas=false`, no CUDA/ROCm, and separate Vulkan/CPU outputs. Upstream package explicitly has `GGML_VULKAN`, `GGML_HIP` flags and `LLAMA_BUILD_WEBUI`; no custom build helper or npm required for headless engine. `flake.lock` has **not** been computed/committed because Nix is unavailable in ChatGPT's work environment; exact commit URLs are pinned but the required NAR metadata should be locked after first successful evaluation. **No one has validated the Nix build yet.**

One important experiment distinction: the original [stock Strata model card](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) describes **stock** Qwen4; the author separately publishes [Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata) derived from **Unbound v1.2**, with published file hashes and the same 11.49GB+11.52GB tier structure. This is the legitimate model-backend quality-controlled comparison; use equal held-out tasks and explicitly report differing quantization fidelity. MTP sidecars are optional and not in first baseline.

## Neural memory literature — no claim of Qwen4 plug-and-play

- [Titans (NeurIPS 2025)](https://proceedings.neurips.cc/paper_files/paper/2025/hash/a4ca07aa108036f80cbb5b82285fd4b1-Abstract-Conference.html): trained neural long-term memory with test-time updates alongside short-term attention.
- [MIRAS](https://arxiv.org/abs/2504.13173): framework varying associative memory form, attentional-bias objective, retention gate and update algorithm (Moneta, Yaad, Memora).
- [ATLAS](https://arxiv.org/abs/2505.23735): memory optimization over current/past tokens; new trained architecture, not a GGUF runtime switch.
- [Nested Learning / HOPE](https://research.google/blog/introducing-nested-learning-a-new-ml-paradigm-for-continual-learning/): nested learning rates / continual memory architecture; no proof pretrained Qwen4 benefits from an untrained plug-in.
- [Google Research overview](https://research.google/blog/titans-miras-helping-ai-have-long-term-memory/) describes architecture, not a production local agent-memory implementation.
- Third-party PyTorch experiments are **unofficial** (e.g. [reproduction](https://github.com/aryateja2106/neural-memory-reproduction)); never relabel RAG as Titans. For coding-session recall begin with persistent *retrieval*, instrument precision and false recall, then compare trained external associative memory only if strong retrieval baseline fails.

## Open compatibility questions

1. gfx1032: RADV and ROCm HSA enumerations **verified**; llama.cpp Vulkan/HIP compiled kernel and Strata source build still untested.
2. Correct Qwen4 GGUF tool-call/chat template and `reasoning_effort` behavior; MTP acceptance; repeated prefix caching of recurrent and QSA state.
3. Actual host RAM/VRAM page residency and PLE read pattern under browser load; whether source pack can be runnable without excessive swap.
4. Minimal enough task-quality quant: **Unbound** IQ2_M vs **Unbound-Strata v1.2** Compact (not stock Strata); same BF16 parent but distinct quantization; independent coding-task evaluation still needed. No selected quant yet.
5. License audit of final runtime's linked artifacts and any downloadable ROCm binaries beyond repository SPDX declarations.
6. If tool-call reliability is poor, whether mini-SWE bash-only beats native structured tools.

No trustworthy local performance benchmarks have been run. Source availability and vendor benchmarks do **not** settle fastest option.
