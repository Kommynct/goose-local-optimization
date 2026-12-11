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

**User-provided Vulkan preflight (2026-12-11):** `vulkaninfo --summary` reports physical `GPU0: AMD Radeon RX 6650 XT (RADV NAVI23)`, vendor 0x1002, device 0x73ef, Vulkan API 1.4.363, driver Mesa RADV 26.3.1. `GPU1: llvmpipe (LLVM 21.1.8)` is software fallback and must never be used as evidence of GPU compute. Loader warnings about `vkGetPhysicalDeviceDisplayPropertiesKHR` and `vkGetPhysicalDeviceDisplayPlanePropertiesKHR` do not prevent device enumeration; Vulkan compute/inference kernels have **not** been validated. The prior `rocminfo` attempt produced **no text available to copy**; no exit status was recorded, so HIP remains unknown. Sanitized record: `results/preflight-2026-12-11/vulkan.json`.

**Unverified:** ROCm/HIP runtime execution on gfx1032 and KFD access; actual llama.cpp Vulkan inference kernels; current temperature/power limits; RAM/VRAM under model load; working inference/agent executables. Missing or empty tool output alone is *not* proof of an unavailable backend.

**FOSS policy:** kernel amdgpu and Mesa RADV are preferred; assess any redistributed runtime/firmware license separately from source-code licenses.

**Scope of next diagnostics:** one combined read-only HIP/permissions probe with its exit status, not general CPU diagnostics; no repeat Vulkan probe. Measurements must be collected under both normal desktop workload and controlled low-load conditions. No machine-specific home paths in the public repo.
