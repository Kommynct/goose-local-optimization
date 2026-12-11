# Verified local hardware — user diagnostic record (2026-12-11)

Facts below were **supplied by the user** from earlier diagnostics, not measured by this repository.

| Resource | Reported configuration | Implication |
|---|---|---|
| CPU | AMD Ryzen 9 3900XT; 12 cores / 24 threads, AVX2 + FMA | CPU fallback, prompt/decode threading optimization |
| CPU power | amd-pstate-epp active, performance EPP/profile, boost enabled, observed ~4.24 GHz; reported max ~4.78 GHz | Previously resolved. Do not reopen without benchmark evidence |
| GPU | **AMD Radeon RX 6650 XT**, Navi 23 PCI 1002:73ef; PowerColor subsystem 148c:2418; 8 GiB VRAM; kernel amdgpu; PCIe 16 GT/s x16 | RDNA2 **gfx1032**. GPU is now *enumerated by Mesa RADV Vulkan*; inference kernel/quant performance untested |
| GPU occupation | ~2.43 GiB VRAM occupied during one snapshot | Dynamic free VRAM is below nominal 8 GiB; do not force model residency |
| System RAM | ~23 GiB usable, ~8.4 GiB available in one snapshot | Combined model, file cache, browser and runtime must be accounted for |
| Swap | 25.7 GiB; ~11 GiB occupied during snapshot | Swap occupation alone does not prove ongoing thrash; inspect si/so and major faults |
| Storage | Samsung 970 EVO 1 TB NVMe; ~95 GiB free in latest snapshot | Avoid several giant quantizations simultaneously |
| OS | NixOS 27.05 (build 20261206.f13cc22); Linux 7.3.7-zen1; Hyprland/Wayland; fish | Prefer Nix dev/build shell; no FHS or global pip/npm |

**User-provided Vulkan preflight (2026-12-11):** `vulkaninfo --summary` reports physical `GPU0: AMD Radeon RX 6650 XT (RADV NAVI23)`, vendor 0x1002, device 0x73ef, Vulkan API 1.4.363, driver Mesa RADV 26.3.1. `GPU1: llvmpipe (LLVM 21.1.8)` is software fallback and must never be used as evidence of GPU compute. Loader warnings about `vkGetPhysicalDeviceDisplayPropertiesKHR` and `vkGetPhysicalDeviceDisplayPlanePropertiesKHR` do not prevent device enumeration; Vulkan compute/inference kernels have **not** been validated. A later combined `rocminfo`/permissions check succeeded (see next paragraph). Sanitized record: `results/preflight-2026-12-11/vulkan.json`.

**User-provided ROCm preflight (2026-12-11):** `/dev/kfd` exists and is accessible, `/dev/dri/renderD128` exists and is accessible; the ROCm HSA `rocminfo` command returned **exit 0**, reported `ROCk module is loaded`, HSA runtime 1.18 / ext 1.15, GPU agent `gfx1032` (RX 6650 XT, 0x73ef), `KERNEL_DISPATCH`, wavefront 32, 32 compute units, fast F16, and GPU global memory pool 8,372,224 KB (~7.98 GiB). CPU HSA memory pool 24,507,300 KB (~23.37 GiB). This establishes working HSA device enumeration/dispatch capability, **not** a successful compiled HIP kernel or llama.cpp/Strata inference. Sanitized record: [`results/preflight-2026-12-11/rocm.json`](results/preflight-2026-12-11/rocm.json).

**Unverified:** actual llama.cpp CPU/Vulkan/HIP build and kernel execution, tool-chain and architecture-specific HIP libraries, Qwen4 correctness, current thermal behavior, RAM/VRAM under model load, and coding throughput. GPU access is already established—no need to repeat preflight.

**FOSS policy:** kernel amdgpu and Mesa RADV are preferred; assess any redistributed runtime/firmware license separately from source-code licenses.

**Scope of next task:** build and smoke-test pinned llama.cpp Vulkan output (no model download). Record exact results; don't repeat Vulkan/HSA enumeration or CPU boost diagnostics. Later measurements must include normal desktop workload and low-load controls. No machine-specific home paths in the public repo.

**Existing user-configured inference service (runtime unverified):** NixOS `services.llama-cpp.enable=true`, `package=pkgs.llama-cpp-rocm`, localhost port 11434, 8K context, `n-gpu-layers=-1`, and `model` commented out. Upstream maps `-1` to automatic offload, **not** forced full VRAM residency. NixOS systemd unit uses `DynamicUser=true`, `ProtectHome=true`, `WorkingDirectory=/var/lib/llama-cpp`, `LLAMA_CACHE=/var/cache/llama-cpp`; models in the interactive user's home may not be readable. Check actual service before any alternative build.

**User runtime confirmation (2026-12-11):** `systemctl is-active llama-cpp.service` returned `active`, process PID nonzero (not retained in public evidence), `GET http://127.0.0.1:11434/health` returned HTTP 200 `{"status":"ok"}`, and `GET /v1/models` returned HTTP 200 `{"data":[],"object":"list"}`. Therefore the service's API is responsive but **no model is advertised**. The user's `/proc/<pid>/exe --version` and `--list-devices` checks produced no visible text and no individual exit statuses, so version and backend remain **unverified**. Do not infer GPU inference from this API health alone. [Sanitized result](results/preflight-2026-12-11/service.json).
