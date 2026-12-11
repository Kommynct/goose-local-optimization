# Model selection and native-modification research

**Status, 2026-12-11:** no weights downloaded or modified by this project, no model-run numbers. User will handle GGUF installation and service model path. Our work is release selection, quantization trade-offs, memory and runtime design, and training specification.

## Exact model parent and release

**Primary parent:** nokeepai/Qwen4-35B-A3B-Unbound **v1.2**, announced Dec 9, 2026, Apache-2.0. Use its [GGUF release](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF), not a random fork or older v1.0/v1.1 checkpoint. The author also provides a [v1.2 Strata pack](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Strata) for a same-parent checkpoint comparison. The source [BF16 checkpoint](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound) is the correct reference for any training or learned adapter, not the lossy GGUF.

**Immutable provenance gate:** resolve the v1.2 tag to a full Hugging Face commit hash and verify the selected main/PLE files against the manifest at that *same* revision. Publicly indexed model-card and MANIFEST pages have shown different revisions; **do not trust shortened hashes or simply assume main always equals the v1.2 tag**. Full file SHA-256 can be checked locally by the user after download; no need to re-download any files for this project. Preserve original files unchanged.

Main GGUF is shard 00001-of-00002, including embedded 1207 MTP; shard 00002-of-00002 is the very large PLE/Engram hashed lookup table. Standalone mmproj and MTP files are optional for text coding baseline. The author states that PLE is unchanged from stock Qwen4, but verify compatibility before substitution.

## Quantization options (author-published disk sizes, GiB)

| Main quant | Main shard | IQ4_NL PLE | Combined | Evaluation |
|---|---:|---:|---:|---|
| IQ2_M | 13.04 | 10.73 | 23.77 | Memory emergency; elevated reasoning-quality risk |
| RCO-IQ3_XXS | 14.47 | 10.73 | 25.20 | Custom allocation; validation needed |
| IQ3_XXS | 15.27 | 10.73 | 26.00 | **First standard-quant candidate**, only if host/VRAM fit |
| Q3_K_S | 15.92 | 10.73 | 26.65 | Alternative standard quant |
| IQ3_M | 18.57 | 10.73 | 29.30 | Higher fidelity if memory headroom exists |
| IQ4_XS | 19.28 | 10.73 | 30.01 | Higher fidelity, larger hot main weights |

Source: [official Unbound GGUF card](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF). Disk bytes are not resident host RAM. With only ~8.4 GiB available host RAM and ~5.6 GiB available VRAM during an earlier snapshot, **none can be declared a practical fit** yet. Most PLE bytes may remain on SSD if supported lazy loading works; main weights, page cache, KV/Gated DeltaNet state, ROCm buffers, swapping and browser memory still control performance. One model version at a time; no multi-variant download without evidence.

### Selection policy

Try v1.2 IQ3_XXS + matching IQ4_NL PLE first *if the installed llama.cpp implements Qwen4Exp and lazy PLE, and memory budget permits*. Test minimal 8K context; baseline reasoning and valid tool calls. If host memory or desktop responsiveness fails, fall back to IQ2_M and explicitly evaluate any quality degradation. If IQ3_XXS runs but makes wrong edits and memory permits, try IQ3_M. RCO should not be declared superior merely because its file is smaller. Select from **correctly completed coding tasks per wall-clock time**, not next-token agreement or token/s.

### Loading and execution checks

- Keep split numbered shard names and PLE compatibility intact. Test default split load before trying a separate PLE override. Do not remove necessary PLE because it is large.
- Confirm actual installed llama.cpp version/backend: Qwen4Exp graph, lazy-mode support, tool Jinja chat template, reasoning controls and MTP. [Upstream Qwen4Exp code](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/src/models/qwen4exp.cpp) and [server manual](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/tools/server/README.md) are **not** evidence those flags exist in the user's installed build.
- Begin with one server slot, no extra mmproj or standalone MTP model, bounded RAM prompt cache, explicit 8K context and normal desktop workload. Measure major faults/SSD reads, swap-in/out, actual CPU/GPU residency and task latency.
- Verify Qwen4 native structured tool calls; generic Jinja fallback can cost tokens and fail parsing. Use a text-action harness only if native calls fail independently.
- Re-test the Unbound source claim of improved coding quality using actual tasks; the model card's quality numbers are not measurements on our hardware.

## Native Titans/MIRAS model modifications: separate deliverable

**A GGUF is tensor storage and metadata, not executable logic.** Adding memory tensor names is insufficient. [llama.cpp architecture guide](https://github.com/ggml-org/llama.cpp/blob/d3178706c44cca43ac5f4c37b60715f9aa254938/docs/development/HOWTO-add-model.md) calls for (1) converter/schema/metadata, (2) loader and architecture definitions, and (3) a modified GGML forward graph and supported backend kernels.

Preferred experimental packaging: **immutable base v1.2 main + PLE GGUF**, versioned **trained memory adapter weights** and **per-project mutable neural-memory state** as separate files. This is a genuinely modified *model computation* once the runtime reads the adapter. Separating them avoids regenerating 26+ GiB files every online memory update, permits exact rollback and prevents corrupting the pretrained weights. A fused derived GGUF can be evaluated only after training and runtime correctness succeed.

Potential native approach: a new gated memory read interface at selected QSA/hyperconnection boundary, with an online associative memory update. Do not inject into PLE's fixed hashed embedding table and claim it is Titans. Do not assume a standard Transformer adapter works unchanged on Qwen4's mixed QSA + Gated DeltaNet + hyper-connection graph. The gate must have an exact no-memory baseline, and adapter parameters need offline training before online adaptation can help.

**Training constraint:** full BF16 Qwen4 is ~56B stored parameters; an 8 GiB GPU with ~23 GiB RAM is not a credible budget for unrestricted full-model gradient training. First investigate smaller separately trained memory modules, feature distillation or narrow frozen-base adapters, with measured resources. An untrained adapter is a negative control, not a product feature.

**Stage gates:** M0 model/quant quality baseline; M1 source-backed persistent retrieval; M2 trained external memory; M3 tiny synthetic native adapter and graph equivalence; M4 feasible frozen-base integration/training; M5 new GGML/HIP implementation and modified-model benchmark. Never call it native Titans without trained weights, online memory updates, integrated read/write graph, source and independent tests.
