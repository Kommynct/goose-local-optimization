# Session-owned native Pi

`pi-local` starts the pinned ROCm server only for the session. The server accepts requests over a private Unix socket. Pi's sandbox sees an OpenAI-compatible relay on its own loopback interface. The launcher releases the model at exit and unloads it after 120 idle seconds with the session open. The original system service remains disabled. The launcher uses the same checksum-verified GGUF pair as the earlier runs.

[Model-independent verification](prompt-integration.jsonl) passed 42 checks. These include kernel-enforced filesystem and network isolation, deterministic Pi SSE and tool behavior, exclusive local model ownership, process termination and the launcher-death case. The [initial ROCm lifecycle check](native-lifecycle.json) used an eight-second idle threshold to exercise unload and wake. Host VRAM fell from 7,794 to 1,897 MiB while the session stayed open. The wake request took 9.38 seconds. The host TCP port stayed closed and both the process and socket disappeared at exit. The [final lifecycle check](native-lifecycle-final.json) repeated the procedure with the installed MTP build. The [installed package](installed-state.json) passed both [live preliminary checks](candidate-installed-smoke.jsonl) with embedded MTP.

The two frozen suites retain their original fixtures and graders. Each elapsed time includes model startup.

| Decoding and suite | Passed | Elapsed |
| --- | ---: | ---: |
| [Installed prompt and MTP development](prompt-development.jsonl) | 8/8 | 171.00 s |
| [Installed prompt and MTP protocol](prompt-protocol.jsonl) | 11/12 | 105.61 s |
| [Earlier prompt and MTP development](mtp-development.jsonl) | 8/8 | 141.34 s |
| [Earlier prompt and MTP protocol](mtp-protocol.jsonl) | 9/12 | 118.34 s |
| [Ordinary decoding development](selected-development.jsonl) | 7/8 | 301.98 s |
| [Ordinary decoding protocol](selected-protocol.jsonl) | 9/12 | 121.74 s |

The 8K large-read context case passed with a bounded tool result and no overflow. The shorter prompt restored the write and exact read-follow-up checks at the cost of a slower measured development run. The remaining protocol failure was the exact edit sequence. It produced the expected file change and called `read` before and after the edit. Repository inspection timed out in the ordinary-decoding development run.

The two-fixture speed screen gave 57.68 seconds for ordinary decoding, 68.13 for n-gram speculation, 47.01 for MTP and 53.71 for ordinary decoding with startup warmup skipped. All four arms completed both tasks. With MTP and a larger 3 GiB target GPU margin, the same two fixtures passed in 52.51 seconds. Host VRAM peaked at 6,707 MiB at the larger margin and 7,883 MiB in the full MTP development run with the 2 GiB margin. Desktop activity and sampling varied. The held-out comparison remains open.

[Machine-readable summary](summary.json) includes the model hashes, benchmark identities, timing, sampling settings, draft acceptance and aggregate resource observations. The per-task JSONL records include tool counts and independent grader outcomes.

The frozen suites can be repeated from the checkout with the same model and flags.

```sh
nix build .#phase1
./result/bin/phase1 verify --output integration.jsonl
./result/bin/phase1 dry-run --output inventory.jsonl
./result/bin/phase1 benchmark --seed 42 --timeout 120 --provenance results/local-agent-20261211/on-demand/provenance.json --output development.jsonl
./result/bin/phase1 smoke --seed 42 --timeout 120 --provenance results/local-agent-20261211/on-demand/provenance.json --output protocol.jsonl
```
