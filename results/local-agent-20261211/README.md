# Phase 1 validation

The Nix package and the model-independent checks ran on NixOS x86_64. The test HTTP/SSE service in `verify` was a deterministic fixture. Its token counts and elapsed times describe the fixture exchange. The dry run inventories the scheduled development and protocol cases and confirms that the independent Python and Rust graders accept positive controls and reject the known failing baselines.

The Pi release and all 122 entries in its upstream runtime install lock declare FOSS licenses. Pi and the installed llama.cpp build declare MIT. The pinned v1.2 GGUF manifest and Git LFS tree agree on both SHA-256 values in [provenance.json](provenance.json). These are provenance and server settings for a local model trial.

```sh
nix build --print-out-paths --out-link ../phase1-result path:.#phase1
../phase1-result/bin/phase1 verify --output integration.jsonl
../phase1-result/bin/phase1 dry-run --output benchmark-dry-run.jsonl
../phase1-result/bin/phase1 models
```

The installed Unbound v1.2 IQ3_XXS and IQ4_NL PLE shards passed SHA-256 verification. The existing ROCm service loaded the pair at 8K context with one slot, automatic placement and a 256 MiB RAM prompt cache. Both preliminary live checks passed. The text-only check took 96.7 s. The read-only check took 56.4 s, issued one valid read call, and returned the fixture token after receiving the tool result.

The remaining ten protocol checks and all eight development trials have explicit not-run records. The two live checks showed sustained host swap-in and nearly full GPU VRAM. These readings apply to the sampled desktop session and are not a comparative result. Shell-start p95 and aggregate host counters are in [runtime-report.json](runtime-report.json). The [live results](live-preliminary.jsonl) retain per-request timings and tool outcomes. [BENCHMARKS.md](../../BENCHMARKS.md) defines the held-out evaluation.

The earlier checkout-free installation and follow-up suites are in [tuning/](tuning/README.md). The current launcher, which starts and stops inference with Pi, is covered in [on-demand/](on-demand/README.md).
