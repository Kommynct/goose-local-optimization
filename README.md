# Local FOSS coding-agent optimization

**Goal:** maximize *correctly completed coding tasks per wall-clock hour* on a Ryzen 9 3900XT, Navi 23 / gfx1032 (8 GiB VRAM), and ~23 GiB usable RAM, while preserving desktop responsiveness. All application, inference and model components must have acceptable free/open-source licenses and run locally.

**Local status (2026-12-11):** the Nix-installed `pi-local` command opens a private workspace and starts the pinned ROCm executable for that session. The installed Unbound v1.2 IQ3_XXS and IQ4_NL PLE use an 8K context and embedded MTP decoding. The installed build passed all eight development and eleven of twelve protocol cases. See the [on-demand validation](results/local-agent-20261211/on-demand/README.md) and [launcher commands](HARNESS.md#phase-1-on-nixos).

Goose is **not a requirement**. Current provisional harness is [Pi](https://github.com/earendil-works/pi), with [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) as a low-tool-overhead challenger. [OpenCode](https://github.com/anomalyco/opencode) and [Goose](https://github.com/aaif-goose/goose) remain eligible. **Do not claim any is fastest until identical local coding-task benchmarks agree.**

**Primary baseline:** use the same `pkgs.llama-cpp-rocm` executable as the original NixOS service. The launcher binds it to a private Unix socket and provides the OpenAI-compatible endpoint on `127.0.0.1:11434` inside Pi's sandbox. [`flake.nix`](flake.nix) retains optional CPU and Vulkan comparison builds. If benchmarking Strata, compare [Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata) with [Unbound-GGUF v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF).

Documents:
- [MODEL_PLAN.md](MODEL_PLAN.md): **exact GGUF release, memory-fit quant candidates, modification architecture and training gates**.
- [HARNESS.md](HARNESS.md): verified Pi/mini-SWE interfaces, localhost provider, compaction and sandbox.
- [NEURAL_MEMORY.md](NEURAL_MEMORY.md): genuine Titans/MIRAS neural-memory design, training requirements, native Qwen4Exp modifications and evaluation.
- [AGENTS.md](AGENTS.md): change discipline and FOSS policy.
- [HARDWARE.md](HARDWARE.md): user-verified machine facts and outstanding checks.
- [RESEARCH.md](RESEARCH.md): source-backed compatibility and candidate techniques.
- [ARCHITECTURE.md](ARCHITECTURE.md): proposed system and memory design.
- [BENCHMARKS.md](BENCHMARKS.md): controlled evaluation and result schema.
- [DECISIONS.md](DECISIONS.md): accepted, rejected, and deferred choices.
- [CODEX_TASKS.md](CODEX_TASKS.md): narrowly scoped work reserved for the local machine.

**Evaluation status:** the on-demand results cover model-independent validation, live smoke, development and tool protocol checks. [BENCHMARKS.md](BENCHMARKS.md) defines the remaining held-out evaluation. [HANDOFF.md](HANDOFF.md) maps the installed setup, experiments, branch and updater workflow, and the user's goals for Google Search and Codex replacement. Native memory changes require trained projections and a modified Qwen4Exp forward graph.

Research is a snapshot, not a promise of performance. Source versions, assumptions and open issues are recorded in RESEARCH.md.
