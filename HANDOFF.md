# Local Pi handoff

The user's end goal is a fast everyday substitute for Codex, including Google Search and practical repository work, with local model inference and a responsive desktop. Start with [project instructions](AGENTS.md), the [architecture](ARCHITECTURE.md), [model plan](MODEL_PLAN.md), [runtime and installer](HARNESS.md), and [benchmark specification](BENCHMARKS.md).

## Working installation

- Nix builds the pinned Pi and the existing llama.cpp ROCm package. The installed model is Unbound v1.2 IQ3_XXS plus IQ4_NL PLE. Model IDs come from `/v1/models`. [Model and engine provenance](results/local-agent-20261211/on-demand/provenance.json)
- The launcher starts a user-owned ROCm process on demand behind a private Unix socket. Pi's sandbox sees only the bounded loopback inference relay. The process exits with Pi and releases the model after 120 idle seconds. Preserve guest filesystem isolation, the closed host port, and single backend ownership.
- **Pi Local** in Walker uses Alacritty, a transient user scope, low CPU and I/O priority, a four-logical-core CPU quota, and a 3 GiB GPU fit target. The fit target leaves more room for desktop apps. Shared GPU execution and memory traffic still require responsiveness testing. [Live inference priority and teardown check](results/local-agent-20261211/on-demand/walker-priority.json)
- `update-pi-local` runs from Fish and picks up candidates from `phase-2-pi-workflow` when that branch includes the latest `phase-1-local-pi`. It builds the exact revision with Nix and runs local gates before changing the user's profile. Publish candidates to `phase-2-pi-workflow`; the user can run the updater and share its local JSONL results without a Codex session or a branch promotion. `update-pi-local --stable` selects `phase-1-local-pi` directly. [Updater workflow](HARNESS.md#walker-and-updates)

The standalone `benchmark-pi-local` command is packaged on both branches. It builds and evaluates the latest candidate without installing it; `benchmark-pi-local --stable` measures the stable branch. If an older updater cannot install the candidate, run `update-pi-local --stable` once to bootstrap the command. Reports and traces remain private locally. [Standalone benchmark](HARNESS.md#standalone-benchmark)

## Reproducible evidence and open issues

- The published baseline passed 8/8 development cases, 11/12 protocol cases, and 42 model-independent checks. Bounded read pages and shell previews fixed the observed 8K large-read overflow. [Baseline measurements](results/local-agent-20261211/on-demand/README.md)
- The experimental `phase-1-protocol-followup` branch has the edit receipt, the successful one-call edit trace, and the failed alternatives. Its best edit/recovery variant produced an unrelated file during a no-op prompt. Keep it experimental until both frozen suites pass cleanly. [Experimental implementation and records](https://github.com/Kommynct/goose-local-optimization/tree/phase-1-protocol-followup/results/local-agent-20261211/protocol-followup)
- The frozen held-out criteria require at least 24 disjoint tasks. No project fixture bundle was located and the user withdrew that run. A matched comparison with Codex requires an agreed fixture set and independent grading. Preserve the existing protocol and development checks.
- Track correct tasks per elapsed hour, startup and wake time, peak VRAM, host swap and desktop latency. Include cold and warm runs and active desktop conditions. Prior runs saw severe swap and latency on some model workloads. [Resource and lifecycle data](results/local-agent-20261211/on-demand/summary.json)

## Current candidate blocker

User-supplied local updater result at `cd0dbfad327ab66e0e8af9724b927ab524324e4d`: 14 workflow checks and 42 integration checks passed; sustained host swap stopped live validation and the installed build was preserved. Exact live suite outcomes and resource attribution are unavailable. The compact profile subsequently failed the same host swap guard at `d4419df6abf691d49a1330f1985248ff0a36c3c3` (user-supplied: first protocol task passed, then interrupted; about 15 GiB backend file RSS, 7.6 GiB GPU usage and consecutive 85/229/156 MiB swap-in windows). The next candidate screens direct I/O with explicit lazy PLE mapping and finer attribution (see [PI_WORKFLOW.md](PI_WORKFLOW.md#direct-loading-candidate)). Keep the swap guard and full frozen validation intact. Do not claim a memory-pressure fix until the user runs `update-pi-local` successfully.

## Functional goals for further work

- Add Google Search and source reading through an explicit host-side capability. Agree on the Google access method and its cost, use the user's consent for sending queries to Google, and keep keys and browser profiles outside Pi's sandbox. Keep model inference local and endpoint-only. Treat pages and snippets as untrusted data.
- Define workflows that matter for Codex replacement, including cross-file navigation, reviewing and applying changes, Git operations, targeted tests, session resume, and tool approvals. Compare scoped capabilities against the current sandbox and verify permissions before expanding host access.
- Keep launch and idle behavior on demand, limit context and tool output, and qualify improvements with the frozen tests and desktop resource measurements. The current user-level launcher provides a baseline for quiet operation while heavier functionality is evaluated.
