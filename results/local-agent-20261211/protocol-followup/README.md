# Experimental literal edit protocol follow-up

The launcher prioritizes the existing edit tool for literal replacements. Pi performs the native match and replacement. Small edits return the native diff as part of the model-visible receipt. A successful read after a read error reports recovery separately from the file text. The native launcher keeps the ROCm process scoped to its session.

The [fixture inventory](../../../phase1/suites.json), [graders](../../../phase1/trials.py) and [benchmark specification](../../../BENCHMARKS.md) match the previous release byte for byte. Three full protocol runs each passed 11 of 12 cases. The failed case differed among the three configurations.

| Configuration | Protocol | Development |
| --- | --- | --- |
| Guarded edit receipt | [11/12, read recovery made extra calls](protocol.jsonl) | [8/8 in 135.94 s](development.jsonl) |
| General completion rule | [11/12, edit made extra calls](final-protocol.jsonl) | [8/8 in 111.33 s](final-development.jsonl) |
| Read recovery receipt | [11/12, no-op made tool calls](recovery-release-protocol.jsonl) | [Stopped during sustained host swap](recovery-release-development.jsonl) |

The read recovery receipt configuration passed the original edit check with a single native edit call and passed the missing-file recovery check. In its no-op case the model created an unrelated file in the disposable workspace. The [greedy diagnostic](recovery-greedy.jsonl) reached its 110-second cap before completing the no-op case. The [Nix profile](installed-state.json) stays on the previously installed release. The inference process, private socket and host TCP listener were absent after all diagnostics. [Model-independent verification](recovery-release-integration.jsonl) passed all 42 checks. The [machine-readable summary](summary.json) includes model identity, configuration, fixture and grader hashes, timings and aggregate host measurements. Timing includes backend startup. The held-out comparison was withdrawn before any held-out runs.

```sh
nix build .#phase1
./result/bin/phase1 verify --output integration.jsonl
./result/bin/phase1 smoke --seed 42 --timeout 120 --output protocol.jsonl
./result/bin/phase1 benchmark --seed 42 --timeout 120 --output development.jsonl
```
