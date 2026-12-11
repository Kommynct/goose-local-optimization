# Phase 1 validation

The Nix package and the model-independent checks ran on NixOS x86_64. The test HTTP/SSE service in `verify` was a deterministic fixture. Its token counts and elapsed times describe the fixture exchange. The dry run inventories the scheduled development and protocol cases and confirms that the independent Python and Rust graders accept positive controls and reject the known failing baselines.

The Pi release and all 122 entries in its upstream runtime install lock declare FOSS licenses. Pi and the installed llama.cpp build declare MIT. The pinned v1.2 GGUF manifest and Git LFS tree agree on both SHA-256 values in [provenance.json](provenance.json). These are provenance and server settings for a local model trial.

```sh
nix build --print-out-paths --out-link ../phase1-result path:.#phase1
../phase1-result/bin/phase1 verify --output integration.jsonl
../phase1-result/bin/phase1 dry-run --output benchmark-dry-run.jsonl
../phase1-result/bin/phase1 models
```
