# Checkout-free local Pi and follow-up benchmarks

The installed `pi-local` command opens a persistent private workspace without requiring Git. The packaged terminal UI was verified from /tmp. Importing a committed checkout remains available through `--repo`. The relay forwards text reasoning from valid assistant turns, and the scope and connectivity checks still pass. The local server uses the same ROCm engine and model shards, 8K context, one slot, and a 2 GiB GPU fit target.

With the original GPU fit target, the benchmark stopped after five recorded tasks due to sustained host memory stalls. The final development run completed all eight cases in 229.8 s with six passes. The repository reading case returned the correct number in Markdown bold. The tool-sequence case created the correct file using bash. Both failed the frozen exact criteria. Observed peak total GPU use dropped by approximately 880 MiB, and host swap-in fell from 4.15 to 0.81 MiB/s across those development captures. The launcher also changed between arms, and the baseline stopped early, so these figures do not isolate the effect of GPU tuning on task throughput.

The twelve-case protocol run passed seven cases. It passed text, read, follow-up, bash, missing-file recovery and bounded long-output checks. Extra verification calls failed strict write and edit sequences, invalid-argument recovery timed out, context pressure exceeded the server's 8K limit, and multi-turn recovery omitted the required final newline. The deterministic offline malformed-argument test passed. Held-out cases were not run.

[Machine-readable summary](summary.json) · [Development JSONL](final-development.jsonl) · [Protocol JSONL](final-protocol.jsonl) · [Offline checks](final-integration.jsonl)

The user's Fish `upd` command applied this setup through the normal NixOS switch and boot workflow. The active and boot generations matched afterward. The local health check and both post-update smoke cases passed, and the installed Pi Local window was confirmed on Hyprland.
