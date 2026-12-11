# Verified local hardware — user diagnostic record (2026-12-11)

Facts below were **supplied by the user** from earlier diagnostics, not measured by this repository.

| Resource | Reported configuration | Implication |
|---|---|---|
| CPU | AMD Ryzen 9 3900XT; 12 cores / 24 threads, AVX2 + FMA | CPU fallback, prompt/decode threading optimization |
| CPU power | amd-pstate-epp active, performance EPP/profile, boost enabled, observed ~4.24 GHz; reported max ~4.78 GHz | Previously resolved. Do not reopen without benchmark evidence |
| GPU | AMD Navi 23 PCI 1002:73ef, PowerColor subsystem 148c:2418; 8 GiB VRAM; kernel amdgpu; PCIe 16 GT/s x16 | AMD RDNA2 **gfx1032** candidate; verify backend, not assume supported |
| GPU occupation | ~2.43 GiB VRAM occupied during one snapshot | Dynamic free VRAM is below nominal 8 GiB; do not force model residency |
| System RAM | ~23 GiB usable, ~8.4 GiB available in one snapshot | Combined model, file cache, browser and runtime must be accounted for |
| Swap | 25.7 GiB; ~11 GiB occupied during snapshot | Swap occupation alone does not prove ongoing thrash; inspect si/so and major faults |
| Storage | Samsung 970 EVO 1 TB NVMe; ~95 GiB free in latest snapshot | Avoid several giant quantizations simultaneously |
| OS | NixOS 27.05 (build 20261206.f13cc22); Linux 7.3.7-zen1; Hyprland/Wayland; fish | Prefer Nix dev/build shell; no FHS or global pip/npm |

**Unverified:** Vulkan ICD/device enumeration and actual Vulkan inference kernels; ROCm/HIP runtime support for gfx1032; current temperature/power limits; actual available RAM/VRAM at test time; current built executables (Goose/llama.cpp last absent). Missing diagnostic binaries (`vulkaninfo`, `rocminfo`, `hipcc`, `clinfo`) are *not* evidence of unavailable GPU backends.

**FOSS policy:** kernel amdgpu and Mesa RADV are preferred; assess any redistributed runtime/firmware license separately from source-code licenses.

**Scope of next diagnostics:** backend capability only, not general CPU troubleshooting. Measurements must be collected under both normal desktop workload and controlled low-load conditions. No machine-specific home paths in the public repo.
