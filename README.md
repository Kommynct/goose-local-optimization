# Local FOSS coding-agent optimization

**Goal:** maximize *correctly completed coding tasks per wall-clock hour* on a Ryzen 9 3900XT, Navi 23 / gfx1032 (8 GiB VRAM), and ~23 GiB usable RAM, while preserving desktop responsiveness. All application, inference and model components must have acceptable free/open-source licenses and run locally.

**Status (2026-12-11):** research + reproducible build definition. **RADV Vulkan and ROCm HSA detect the gfx1032 GPU**; compiled llama.cpp kernels, HIP execution, model load and coding-task performance remain untested. Sanitized [Vulkan](results/preflight-2026-12-11/vulkan.json) and [ROCm](results/preflight-2026-12-11/rocm.json) evidence retained.

Goose is **not a requirement**. Current provisional harness is [Pi](https://github.com/earendil-works/pi), with [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) as a low-tool-overhead challenger. [OpenCode](https://github.com/anomalyco/opencode) and [Goose](https://github.com/aaif-goose/goose) remain eligible. **Do not claim any is fastest until identical local coding-task benchmarks agree.**

Inference baselines: pinned [llama.cpp](https://github.com/ggml-org/llama.cpp) CPU/Vulkan build definition in [`flake.nix`](flake.nix); evaluate HIP next if Vulkan works. [Strata](https://github.com/Niko1221/Strata) is a promising separate FOSS inference backend; **use [Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata), not a stock Qwen4 pack, to compare against [Unbound-GGUF v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF)**. Both use the author's Apache-2.0 modified checkpoint, but quantizations differ. A smaller model remains eligible if it wins quality-gated task throughput.

Documents:
- [AGENTS.md](AGENTS.md): change discipline and FOSS policy.
- [HARDWARE.md](HARDWARE.md): user-verified machine facts and outstanding checks.
- [RESEARCH.md](RESEARCH.md): source-backed compatibility and candidate techniques.
- [ARCHITECTURE.md](ARCHITECTURE.md): proposed system and memory design.
- [BENCHMARKS.md](BENCHMARKS.md): controlled evaluation and result schema.
- [DECISIONS.md](DECISIONS.md): accepted, rejected, and deferred choices.
- [CODEX_TASKS.md](CODEX_TASKS.md): narrowly scoped work reserved for the local machine.

**Next:** initial remote Nix build was blocked by missing `flake.lock` before compilation. Generate a real lockfile with `nix shell --output-lock-file` in a writable temporary directory (single combined command in CODEX_TASKS.md), commit it through GitHub, and then validate the pinned **Vulkan llama.cpp** build/device enumeration (RADV rather than llvmpipe). Then CPU fallback/optional HIP build, matching Unbound model+PLE, and safe coding-task smoke. Per-model Pi compaction settings must be constrained for 8K/16K before harness trials. No inference measurement yet; add actual results under `results/`.

Research is a snapshot, not a promise of performance. Source versions, assumptions and open issues are recorded in RESEARCH.md.
