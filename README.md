# Local Goose optimization

Research and benchmark a fully local Goose coding agent using llama.cpp on AMD Ryzen 9 3900XT, Navi 23 (8 GiB VRAM), and approximately 23 GiB system RAM.

**Primary objective:** maximize correctly completed coding tasks per unit wall-clock time without unacceptable quality loss or desktop unresponsiveness.

**State (2026-12-11):** research and benchmark design only; no local integration, model download, or measured results. The repository is public: do not commit credentials or personal environment data.

Read `AGENTS.md` before changes. Hardware evidence: `HARDWARE.md`; sources and compatibility: `RESEARCH.md`; proposed components: `ARCHITECTURE.md`; benchmark protocol: `BENCHMARKS.md`; decisions: `DECISIONS.md`; tightly specified execution tasks: `CODEX_TASKS.md`.

Next: establish reproducible llama.cpp CPU/Vulkan baseline, validate memory/load behavior and tool calls, then compare agent task throughput. No claims of improved task performance until measured.
