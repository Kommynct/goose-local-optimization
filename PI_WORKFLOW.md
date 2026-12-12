# Named Pi tasks and reviewed patch export — candidate

**Status:** workflow candidate. `update-pi-local` builds and checks this branch on the user's machine and keeps the installed version if a gate fails. The candidate can be tested and installed without merging it to `phase-1-local-pi`.

## Why

The installed launcher persists files in its default private workspace but disables Pi sessions. A --repo invocation archives committed HEAD into a scratch checkout, mounts its Git metadata read-only, and exposes neither the original repository nor a structured return path. These are major obstacles to practical daily coding. Keep the existing isolation boundary and add workflow rather than adding tools to every model prompt.

## Candidate behavior

- Create a task: `pi-local --repo /path/to/repo --task bugfix`.
- Reopen the same private workspace and native Pi session: `pi-local --task bugfix`.
- After exiting Pi, export a patch without loading any model: `phase1 review bugfix --output bugfix.patch`.
- Inspect the patch and run `git apply --check bugfix.patch` from the intended source checkout yourself before applying it. The patch is relative to the archived committed snapshot. The original worktree is never mounted into Pi; uncommitted source changes, ignored files, submodule content and files omitted by git archive are not copied. New ignored scratch files are not included in the patch. Git attributes can affect archived or staged representations. The user reviews all changes and resolves drift manually; no automatic application, commit, push or credentials.
- Task state is private under XDG_STATE_HOME/pi-local/tasks, locked per name. Only that task's workspace and sessions are writable within the guest. Config and extension discovery remain isolated. Session transcripts are private local data; never commit them. The default launcher and frozen suite invocations still use --no-session.
- Review uses a temporary index and object directory under the existing sandbox, while the baseline Git objects remain read-only. The output is created exclusively and only after successful bounded export. No new runtime dependencies.

## Source verification

Pinned Pi [CLI](https://github.com/earendil-works/pi/blob/867444aa64f64a5dd69efe74a620530fa5fd37ea/packages/coding-agent/docs/cli.md#sessions) documents --session-id as opening or creating the named session and --session-dir as overriding project sessionDir. The pinned [security guide](https://github.com/earendil-works/pi/blob/867444aa64f64a5dd69efe74a620530fa5fd37ea/packages/coding-agent/docs/security.md) warns that project trust does not isolate commands. Pi [MIT license](https://github.com/earendil-works/pi/blob/867444aa64f64a5dd69efe74a620530fa5fd37ea/LICENSE) inspected. No dependency or model changes.

## Local qualification

`update-pi-local` builds the exact candidate with Nix, then runs `verify-workflow`, `verify`, and `dry-run` before live inference. It compares the frozen fixture, grader, and specification files against the stable branch. Fix failures on `phase-2-pi-workflow` and run the updater again. Extend deterministic checks for task escape/symlinks, session directory override, oversized patches, concurrent review/launch and read-only metadata after review if not already proven. Test tracked changes, deletions, new binary and executable files, symlinks and filenames containing spaces with git apply --check and roundtrip.

Then run the original eight development and twelve protocol cases with exact original GGUF pair, MTP, 8K context, sampler, seed and timeout. Require 8/8 and 12/12, all model-independent checks, no sustained swap, and desktop latency measured under the Walker profile. Repeat randomized paired trials with the installed baseline; the earlier edit-receipt candidate may be evaluated separately, not merged by default. A strict edit call sequence is distinct from code correctness; report both without altering the grader. Collect redacted evidence and exact revisions. No held-out fixture invention or tuning on heldout outcomes. Do not promote until local gates pass. Do not modify NixOS configuration.

## Memory pressure candidate

User-supplied result: updater revision cd0dbfad passed 14 workflow and 42 integration checks; it stopped during live validation because of sustained host swap. Stable installation remained intact. The local report has not been retrieved; the exact failing case and attribution are unknown.

Historical two-task MTP trials completed in 47.01 s at a 2 GiB fit target and 52.51 s at 3 GiB; the larger reserve reduced observed peak VRAM to 6707 MiB but still had 719 MiB of host swap-in. Host counters include other applications, and sampled available RAM does not establish backend ownership of the swap. Do not infer that changing the fit target alone fixes this.

This candidate defaults to `--memory-profile compact`: logical batch 512, physical batch 128, four generation and batch threads, and disabled **separate RAM prompt cache**. The server still retains its ordinary active context, 8192-token context, 2048 output budget, original GGUF pair, lazy auto, MTP, one slot, sampler, warmup, and idle policy. The original settings remain available as `--memory-profile baseline`. The 2 GiB direct/validation fit target and the 3 GiB Walker target stay unchanged. Compact is a multi-factor **screen**, not proof of a causal improvement; a later paired one-factor trial is necessary for attribution. A smaller microbatch can reduce temporary working buffers but can also slow prompt processing. No model or quantization change.

Verified engine [argument parser](https://github.com/ggml-org/llama.cpp/blob/1579b02545274244eb159d204218d8dfab37baf0/common/arg.cpp), [defaults](https://github.com/ggml-org/llama.cpp/blob/1579b02545274244eb159d204218d8dfab37baf0/common/common.h), [MIT license](https://github.com/ggml-org/llama.cpp/blob/1579b02545274244eb159d204218d8dfab37baf0/LICENSE). Defaults 2048/512 for batches; 0 disables the RAM cache. No dependencies added.

The existing updater can exercise the candidate without changing its installed script: it runs the same live commands, which now use the candidate default. The live suite writes a private sibling `protocol.resources.jsonl` or `development.resources.jsonl` with actual memory-profile flags, host available RAM, cumulative swap/page-fault counters, backend RSS breakdown and swap, optional PSI and AMD VRAM. Samples are flushed every five seconds so an interrupted run retains evidence. This is diagnostic, not a memory cap or attribution proof. All frozen fixtures, grader, acceptance thresholds and installed rollback behavior remain unchanged. Added deterministic checks for profile selection and telemetry; these checks and live inference have not yet run for this candidate.

Run `update-pi-local` next. If it still stops, inspect the retained resource report and suite JSONL before choosing the next intervention. Do not disable the guard or automatically download a smaller quant. If compact completes, run paired profile comparisons and test actual Walker responsiveness before declaring the performance issue solved. The two fit-target settings are different workloads and must be reported separately.

## Next isolated capability

Google Search remains unimplemented. Before any external query choose an explicitly approved Google access method and cost, and consent scope. A host-side broker may return bounded, cited, untrusted search/source text, but never expose browser profiles or keys, arbitrary URLs/host networking, or external inference to Pi. Require interactive authorization before the broker sends data, fail closed in noninteractive mode, keep query/source logs local and redact secrets. Start with manual user-mediated search if no approved API is available; no scraping or browser automation assumption. Compare against no-search on fixed public-documentation tasks. Review security before capability expansion.

Subsequent work: source-backed repository retrieval before embedding indexes, measured compaction improvements, deterministic recovery and exact tool execution, then cross-session memory qualification and a matched independent Codex comparison. Preserve the 120-second idle policy and Walker priority unless measurements support a change. No claim of Codex parity or perfection without independent outcomes.
