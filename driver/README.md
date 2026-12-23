# Patched `amdgpu` Driver, WGP Wake & Round History (`driver/`)

Everything from the first IC `PRIME` breakthrough (Rounds 74–75) through the first compute shader (Round 94), persistent `VMID 7` DRM scheduler queue (Rounds 109–130), the RLC WGP wake unlock (`target 902`), and **all 20 WGP locations verified** (Round 133).

## Layout

| Directory | Contents |
|---|---|
| [`rlc-wgp-wake/`](rlc-wgp-wake/HANDOFF_FOR_ASTRA.md) | The initial `target 902` RLC WGP wake unlock: `rlc-wgp-wake.patch` (129 lines vs Round 129), `HANDOFF_FOR_ASTRA.md`, `run902.log`, `map20.log`, `vec-single-wgp.log`, and sweep logs. |
| [`astra-rounds/`](astra-rounds/Findings.md) | Complete Round 1–133 history (1,620 text files): `ROUND*.md`, `Findings.md`, patches, shaders, test/audit scripts, CSVs, and verification logs. |
| [`latest-amdgpu-source/`](latest-amdgpu-source/) | The 17 modified `amdgpu` source files from Round 133 (no `.o`/`.ko` binaries) plus `round133-vs-cyan2-base.patch` (3,854 lines vs the `cyan2` base). |
| [`kernel-modules/smn-access/`](kernel-modules/smn-access/) | Auxiliary SMN access kernel module (`smn_access.c`, `smn_access.h`, `Makefile`). |

## Key Round Checkpoints

- **Rounds 74–75:** Both fabric link-busy bits cleared (`0`); PFP IC `PRIME` succeeded (`CP_PFP_IC_OP_CNTL=0x22`).
- **Rounds 92–94:** KIQ `0xDEADBEEF`, compute queue `0x9300CAFE`, first 32-lane compute shader PASS.
- **Rounds 105–107:** Both SE0 and SE1 passing repeatedly (`896/896` results).
- **Rounds 109–130:** Persistent compute-only binding (`prime_compute_bind`), DRM scheduler, `VMID 7`, `1,088,000` sums on WGP0; WGP1/WGP2 still stuck at `SPI_BUSY`.
- **`target 902` (`rlc-wgp-wake/`):** Host `WREG32_SOC15` RLC/SPI wake unlocked non-WGP0 WGPs (`348,160` single-WGP sums + 20/20 scalar math).
- **Round 132 (`ROUND132.md`):** Formalized `wake132` (`910–913`) and safe parallel ramp (`304–320`), disabling `target 41`.
- **Round 133 (`ROUND133.md`):** Switched to contiguous 20-bit per-engine selection mask `GENMASK(19, 0)` -> **20/20 distinct WGP locations verified**, **880,000/880,000** verified vector sums (`870,400` individual + `9,600` ramp up to 20 WGPs simultaneously).

## Build & Load Notes

- Tested kernel: **Fedora 44 `6.19.10-300.fc44.x86_64`**.
- Overlay the 17 files in `latest-amdgpu-source/` into your matching `drivers/gpu/drm/amd/amdgpu/` source tree and build `amdgpu.ko`.
- Always run `sync` immediately after building `amdgpu.ko` and check `modinfo -F vermagic amdgpu.ko`.
- Typical diagnostic load parameters:
  ```bash
  discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 \
  async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 \
  prime_compute_bind=1 prime_wide_mqd=1
  ```
- **Do NOT** re-enable `target 41` (1,024 workgroups across all 20 WGPs simultaneously) on idle voltage without GPU voltage/clock control.
- **Userspace render nodes:** Still gated behind early returns in `amdgpu_drv.c:2458–2470` and `amdgpu_device.c` lines `3076`, `3352`, `5011` until GPUVM/scheduler/IRQ/reset lifetime is hardened.
