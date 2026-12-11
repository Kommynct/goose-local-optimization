# Named Pi tasks and reviewed patch export — candidate

**Status:** implementation candidate; no Nix build, kernel sandbox verification, or local inference has been performed for this revision. Do not merge to phase-1-local-pi or run the installed updater against it before the gates below pass.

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

## Local qualification task (Codex)

Build the exact candidate checkout with Nix; do not install. Run `./result/bin/phase1 verify-workflow --output workflow.jsonl`, `./result/bin/phase1 verify --output integration.jsonl`, and `./result/bin/phase1 dry-run --output inventory.jsonl`. Fix failures before live inference. Extend deterministic checks for task escape/symlinks, session directory override, oversized patches, concurrent review/launch and read-only metadata after review if not already proven. Test tracked changes, deletions, new binary and executable files, symlinks and filenames containing spaces with git apply --check and roundtrip. Preserve all frozen fixture and grader bytes.

Then run the original eight development and twelve protocol cases with exact original GGUF pair, MTP, 8K context, sampler, seed and timeout. Require 8/8 and 12/12, all model-independent checks, no sustained swap, and desktop latency measured under the Walker profile. Repeat randomized paired trials with the installed baseline; the earlier edit-receipt candidate may be evaluated separately, not merged by default. A strict edit call sequence is distinct from code correctness; report both without altering the grader. Collect redacted evidence and exact revisions. No held-out fixture invention or tuning on heldout outcomes. Do not promote until local gates pass. Do not modify NixOS configuration.

## Next isolated capability

Google Search remains unimplemented. Before any external query choose an explicitly approved Google access method and cost, and consent scope. A host-side broker may return bounded, cited, untrusted search/source text, but never expose browser profiles or keys, arbitrary URLs/host networking, or external inference to Pi. Require interactive authorization before the broker sends data, fail closed in noninteractive mode, keep query/source logs local and redact secrets. Start with manual user-mediated search if no approved API is available; no scraping or browser automation assumption. Compare against no-search on fixed public-documentation tasks. Review security before capability expansion.

Subsequent work: source-backed repository retrieval before embedding indexes, measured compaction improvements, deterministic recovery and exact tool execution, then cross-session memory qualification and a matched independent Codex comparison. Preserve the 120-second idle policy and Walker priority unless measurements support a change. No claim of Codex parity or perfection without independent outcomes.
