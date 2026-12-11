# Local FOSS coding-agent optimization

**Goal:** maximize *correctly completed coding tasks per wall-clock hour* on a Ryzen 9 3900XT, Navi 23 / gfx1032 (8 GiB VRAM), and ~23 GiB usable RAM, while preserving desktop responsiveness. All application, inference and model components must have acceptable free/open-source licenses and run locally.

**Status: research + benchmark design (2026-12-11). No local build or performance result yet.**

Goose is **not a requirement**. Current provisional harness is [Pi](https://github.com/earendil-works/pi), with [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) as a low-tool-overhead challenger. [OpenCode](https://github.com/anomalyco/opencode) and [Goose](https://github.com/aaif-goose/goose) remain eligible. **Do not claim any is fastest until identical local coding-task benchmarks agree.**

Inference baselines: [llama.cpp](https://github.com/ggml-org/llama.cpp) CPU/Vulkan first; [Strata](https://github.com/Niko1221/Strata) is a promising FOSS expert-residency alternative requiring validation on gfx1032. Primary model: Apache-2.0 [Qwen4-35B-A3B-Unbound](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound); a smaller fallback is permissible if it wins on completed work/time.

Documents:
- [AGENTS.md](AGENTS.md): change discipline and FOSS policy.
- [HARDWARE.md](HARDWARE.md): user-verified machine facts and outstanding checks.
- [RESEARCH.md](RESEARCH.md): source-backed compatibility and candidate techniques.
- [ARCHITECTURE.md](ARCHITECTURE.md): proposed system and memory design.
- [BENCHMARKS.md](BENCHMARKS.md): controlled evaluation and result schema.
- [DECISIONS.md](DECISIONS.md): accepted, rejected, and deferred choices.
- [CODEX_TASKS.md](CODEX_TASKS.md): narrowly scoped work reserved for the local machine.

**Next:** read-only graphics backend capability check; reproducible CPU and Vulkan llama.cpp builds with no model download; then memory-fit validation and a paired harness comparison. Add local results under `results/` only after real measurements. Add `nix/` only when building actual Nix definitions.

Research is a snapshot, not a promise of performance. Source versions, assumptions and open issues are recorded in RESEARCH.md.
