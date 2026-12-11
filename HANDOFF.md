# Local Pi handoff

The user's end goal is a fast everyday substitute for Codex, including Google Search and practical repository work, with local model inference and a responsive desktop. Start with [project instructions](AGENTS.md), the [architecture](ARCHITECTURE.md), [model plan](MODEL_PLAN.md), [runtime and installer](HARNESS.md), and [benchmark specification](BENCHMARKS.md).

## Working installation

- Nix builds the pinned Pi and the existing llama.cpp ROCm package. The installed model is Unbound v1.2 IQ3_XXS plus IQ4_NL PLE. Model IDs come from `/v1/models`. [Model and engine provenance](results/local-agent-20261211/on-demand/provenance.json)
- The launcher starts a user-owned ROCm process on demand behind a private Unix socket. Pi's sandbox sees only the bounded loopback inference relay. The process exits with Pi and releases the model after 120 idle seconds. Preserve guest filesystem isolation, the closed host port, and single backend ownership.
- **Pi Local** in Walker uses Alacritty, a transient user scope, low CPU and I/O priority, a four-logical-core CPU quota, and a 3 GiB GPU fit target. The fit target leaves more room for desktop apps. Shared GPU execution and memory traffic still require responsiveness testing. [Live inference priority and teardown check](results/local-agent-20261211/on-demand/walker-priority.json)
- `update-pi-local` runs from Fish and uses `refs/heads/phase-1-local-pi` in this GitHub repository. It resolves the branch to an exact revision, builds with Nix, checks the CLI, installs that output into the user profile and refreshes Walker files. Publish changes intended for the user's updater to that branch after validation.

## Reproducible evidence and open issues

- The published baseline passed 8/8 development cases, 11/12 protocol cases, and 42 model-independent checks. Bounded read pages and shell previews fixed the observed 8K large-read overflow. [Baseline measurements](results/local-agent-20261211/on-demand/README.md)
- The experimental `phase-1-protocol-followup` branch has the edit receipt, the successful one-call edit trace, and the failed alternatives. Its best edit/recovery variant produced an unrelated file during a no-op prompt. Keep it experimental until both frozen suites pass cleanly. [Experimental implementation and records](https://github.com/Kommynct/goose-local-optimization/tree/phase-1-protocol-followup/results/local-agent-20261211/protocol-followup)
- The frozen held-out criteria require at least 24 disjoint tasks. No project fixture bundle was located and the user withdrew that run. A matched comparison with Codex requires an agreed fixture set and independent grading. Preserve the existing protocol and development checks.
- Track correct tasks per elapsed hour, startup and wake time, peak VRAM, host swap and desktop latency. Include cold and warm runs and active desktop conditions. Prior runs saw severe swap and latency on some model workloads. [Resource and lifecycle data](results/local-agent-20261211/on-demand/summary.json)

## Functional goals for further work

- Add Google Search and source reading through an explicit host-side capability. Agree on the Google access method and its cost, use the user's consent for sending queries to Google, and keep keys and browser profiles outside Pi's sandbox. Keep model inference local and endpoint-only. Treat pages and snippets as untrusted data.
- Define workflows that matter for Codex replacement, including cross-file navigation, reviewing and applying changes, Git operations, targeted tests, session resume, and tool approvals. Compare scoped capabilities against the current sandbox and verify permissions before expanding host access.
- Keep launch and idle behavior on demand, limit context and tool output, and qualify improvements with the frozen tests and desktop resource measurements. The current user-level launcher provides a baseline for quiet operation while heavier functionality is evaluated.
