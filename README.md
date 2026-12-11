# Local FOSS coding-agent optimization

**Goal:** maximize *correctly completed coding tasks per wall-clock hour* on a Ryzen 9 3900XT, Navi 23 / gfx1032 (8 GiB VRAM), and ~23 GiB usable RAM, while preserving desktop responsiveness. All application, inference and model components must have acceptable free/open-source licenses and run locally.

**Status (2026-12-11):** Existing NixOS ROCm llama.cpp service identified; runtime and model availability not yet verified. RADV and ROCm HSA gfx1032 device enumeration confirmed. [Vulkan](results/preflight-2026-12-11/vulkan.json), [ROCm](results/preflight-2026-12-11/rocm.json).

Goose is **not a requirement**. Current provisional harness is [Pi](https://github.com/earendil-works/pi), with [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) as a low-tool-overhead challenger. [OpenCode](https://github.com/anomalyco/opencode) and [Goose](https://github.com/aaif-goose/goose) remain eligible. **Do not claim any is fastest until identical local coding-task benchmarks agree.**

**Primary baseline:** reuse user-configured NixOS `services.llama-cpp` with `package=pkgs.llama-cpp-rocm`, `host=127.0.0.1`, `port=11434`, `ctx-size=8192`, `n-gpu-layers=-1`, and no uncommented `model` in the supplied snippet. Verify the running binary and model list first. [`flake.nix`](flake.nix) CPU/Vulkan builds remain optional comparison/fallback, **not** immediate prerequisites. If benchmarking Strata, compare [Unbound-Strata v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata) with [Unbound-GGUF v1.2](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF), not a stock checkpoint.

Documents:
- [AGENTS.md](AGENTS.md): change discipline and FOSS policy.
- [HARDWARE.md](HARDWARE.md): user-verified machine facts and outstanding checks.
- [RESEARCH.md](RESEARCH.md): source-backed compatibility and candidate techniques.
- [ARCHITECTURE.md](ARCHITECTURE.md): proposed system and memory design.
- [BENCHMARKS.md](BENCHMARKS.md): controlled evaluation and result schema.
- [DECISIONS.md](DECISIONS.md): accepted, rejected, and deferred choices.
- [CODEX_TASKS.md](CODEX_TASKS.md): narrowly scoped work reserved for the local machine.

**Next:** one read-only fish command collecting `llama-cpp.service` status, executable version, GPU backends and `http://127.0.0.1:11434` health/model endpoints. Do not rebuild, download, restart or modify service configuration until its actual capabilities are known.

Research is a snapshot, not a promise of performance. Source versions, assumptions and open issues are recorded in RESEARCH.md.
