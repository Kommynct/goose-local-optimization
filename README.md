# Local FOSS coding-agent optimization

**Goal:** maximize *correctly completed coding tasks per wall-clock hour* on a Ryzen 9 3900XT, Navi 23 / gfx1032 (8 GiB VRAM), and ~23 GiB usable RAM, while preserving desktop responsiveness. All application, inference and model components must have acceptable free/open-source licenses and run locally.

**Status (2026-12-11):** user-verified existing NixOS llama.cpp service **active** with localhost `/health` HTTP 200 and `/v1/models` HTTP 200 returning an **empty model list**. Exact server binary version/backend and loaded Qwen4 inference remain unverified. [Sanitized service preflight](results/preflight-2026-12-11/service.json); prior [Vulkan](results/preflight-2026-12-11/vulkan.json) and [ROCm](results/preflight-2026-12-11/rocm.json) device checks passed.

Goose is **not a requirement**. Current provisional harness is [Pi](https://github.com/earendil-works/pi), with [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) as a low-tool-overhead challenger. [OpenCode](https://github.com/anomalyco/opencode) and [Goose](https://github.com/aaif-goose/goose) remain eligible. **Do not claim any is fastest until identical local coding-task benchmarks agree.**

**Primary baseline:** reuse user-configured NixOS `services.llama-cpp` with `package=pkgs.llama-cpp-rocm`, `host=127.0.0.1`, `port=11434`, `ctx-size=8192`, `n-gpu-layers=-1`, and no uncommented `model` in the supplied snippet. Verify the running binary and model list first. [`flake.nix`](flake.nix) CPU/Vulkan builds remain optional comparison/fallback, **not** immediate prerequisites. If benchmarking Strata, compare [Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata) with [Unbound-GGUF v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF), not a stock checkpoint.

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

**Next:** user will install chosen GGUF independently. ChatGPT focuses on selecting Unbound v1.2 precision/PLE and architecting the local FOSS coding harness, source-backed persistent memory and a trainable Titans/MIRAS-derived native adapter. Existing ROCm service already responds on localhost; stop requesting repeated device, service, model placement or binary diagnostics. When model ID is available, run a small integration/quality smoke then measure actual task throughput. Native model changes require trained memory projections and a modified Qwen4Exp forward graph, not just editing GGUF metadata.

Research is a snapshot, not a promise of performance. Source versions, assumptions and open issues are recorded in RESEARCH.md.
