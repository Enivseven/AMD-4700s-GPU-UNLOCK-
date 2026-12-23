# Architecture & Timeline (Stock 4700S → All 20 WGP Locations Verified)

This document summarizes **how** the AMD 4700S integrated RDNA1 GPU (`1002:13fd`) went from completely hidden/inactive to **20/20 verified WGP locations executing compute shaders**.

```text
[Stage 1: C03 BIOS Mod]         7 bytes changed -> PCI 1002:13fd + 256 MiB high UMA
          │
          ▼
[Stage 2: C03 SMU Wake]         Volatile SMN gate -> Q3 0x1B -> handshake -> TSC -> credits 0..15
          │                     Result: EA_LINK_BUSY=0, GUS_LINK_BUSY=0, GUS=0x3f3fff, GCEA=0x3f3f3f4f
          ▼
[Stage 3: amdgpu Rounds 1–130]  Donor ip_discovery.bin -> IC PRIME (0x22) -> KIQ -> MEC -> VMID 7
          │                     Result: 1,088,000 sums on WGP0, but WGP1/WGP2 stalled at SPI_BUSY
          ▼
[Stage 4a: target 902 Unlock]   Host WREG32_SOC15 RLC_PG_CNTL|=0x8, SPI_PG_ENABLE_STATIC_WGP_MASK=0x1f,
          │                     RLC_PG_ALWAYS_ON=0x1f, RLC_LB_ALWAYS_ACTIVE=0x1f, RLC_MAX_PG_WGP=0x14
          │                     Result: Sleeping WGPs woke! 20/20 scalar + 348,160 single-WGP sums
          ▼
[Stage 4b: Round 133]           Contiguous 20-bit per-engine selection mask GENMASK(19, 0)
          │                     Result: ALL 20 distinct (SE, raw_code) locations verified!
          │                             870,400 individual + 9,600 parallel ramp = 880,000 sums
          ▼
[Stage 5: Open Work]            40-CU dual-half cert · C03 GPU volt/clk ramp · GFX 3D ring ·
                                /dev/dri/renderD* · PRIME offload (DRI_PRIME=1)
```

## Phase 1 — Exposing the GPU & Memory Window (BIOS)
- Stock AMD 4700S firmware masked the integrated Cyan Skillfish GPU behind a dummy PCI ID and reserved 0 MiB UMA.
- Four bytes in NBIO PEI (`0xe2a2da`, `0xe308f6–0xe308f8`) exposed **`1002:13fd`**.
- Three bytes in APCB (`0xab1010`, `0xab1460`, `0xab1462`) enabled **256 MiB high UMA** (`0x10000000`) while avoiding low-UMA GRUB issues.
- Reproducible script: [`bios/patch_c03_uma256.py`](../bios/patch_c03_uma256.py).

## Phase 2 — Runtime SMU Wake & Fabric Credits
- With the GPU visible on PCI, IP discovery initially returned `0xFF` and fabric links remained busy.
- Rather than flashing SMU/PSP firmware, `smu-wake/wake_credits_driver.py` opens the volatile C03 secure SMN gate, sends stock `Q3 0x1B [3]`, completes the `0x0900B00C` / `0x0900B034` handshake (checking `ack & 2`), programs golden TSC, and sets fabric credits for targets `0..15`.
- Rounds 74–75 confirmed `EA_LINK_BUSY` and `GUS_LINK_BUSY` both dropped from `1 -> 0` and stayed clear throughout instruction-cache `PRIME`.

## Phase 3 — `amdgpu` Compute Bring-Up (Rounds 1–130)
- **Rounds 74–75:** With fabric links clear and a temporary TCC window during `PRIME`, `CP_PFP_IC_OP_CNTL` reached `0x22` (**IC PRIME succeeded**).
- **Rounds 92–94:** KIQ executed `0xDEADBEEF`, a kernel compute queue wrote `0x9300CAFE` to system memory, and the **first real compute shader** passed 32/32 lanes with zero faults.
- **Rounds 105–107:** Narrow `0x1/0x1` scheduling masks passed repeatedly on both SE0 and SE1 (`896/896` results).
- **Rounds 109–130:** Added persistent compute-only `amdgpu` binding (`prime_compute_bind`), DRM scheduler integration, separate `VMID 7` page tables, and `compute_test` sysfs control. Over **1,088,000** vector sums passed on WGP0, **but WGP1 and WGP2 stalled at `SPI_BUSY` with zero waves**.

## Phase 4 — RLC WGP Wake & All 20 WGP Locations (target 902 → Rounds 132–133)
- **Root cause:** RLC/SPI static power-gating registers were still holding non-WGP0 WGPs gated (`RLC_PG_CNTL=0x800000`, `SPI_PG_ENABLE_STATIC_WGP_MASK=0xffff`, `RLC_PG_ALWAYS_ON_WGP_MASK=0x3`, `RLC_LB_ALWAYS_ACTIVE_WGP_MASK=0x1`, `RLC_MAX_PG_WGP=0xa`).
- **Breakthrough (`target 902`):** Writing these registers via **host `WREG32_SOC15`** inside `amdgpu` (no SMU exploit needed!) immediately unlocked WGP1/WGP2 and all other WGPs (`run902.log`, `map20.log`, `vec-single-wgp.log`).
- **Control check (`target 901`):** Leaving `RLC_PG_CNTL` and `SPI_PG_ENABLE_STATIC_WGP_MASK` unchanged while updating the other masks still timed out at `SPI_BUSY` (`rc=-110`).
- **Contiguous mask discovery (Round 133):** Earlier tests used `GENMASK(9, 0) | GENMASK(25, 16)`, which caused `SA1` aliasing. Switching both the MQD and dispatch mask to **contiguous per-engine bits `0..19`** (`GENMASK(19, 0)`) mapped **all 10 distinct raw `(SA << 4) | WGP_ID` locations per engine**: `0, 1, 2, 8, 9, 16, 17, 18, 24, 25`.
- **Verified Round 133 tally:**
  - 20 individual single-WGP vector-add sweeps (`16/64/256/1024` groups): **870,400 / 870,400**
  - 5 parallel ramp steps (`4 -> 8 -> 12 -> 16 -> 20` WGPs, `4/8/16/32` groups): **9,600 / 9,600**
  - Total: **880,000 / 880,000** verified sums, zero errors.

## Phase 5 — Remaining Engineering Challenges
1. **Minimal wake ablation:** Run Round 132 modes `910`, `911`, and `912` on fresh boots vs `913` to determine whether `RLC_PG_CNTL |= 0x8`, `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f`, or both are strictly required.
2. **Physical CU certification (all 40 CUs):** Test both CU halves per WGP safely.
3. **GPU voltage & clock scaling (SMU/DPM):** `Q3 0x37` (GPU voltage) returns `0xfe`, `Q0 0x0C` (`query_gfxclk`) returns `0`, and `TP_APU_VDDCR_GFX_RUN_B` sits around `0.7–0.8 V` at boot even though VRM power stages (`NCP302045` + `NCP81022`) are populated on the PCB.
4. **Userspace compute & 3D GFX:** Remove the diagnostic early returns (`amdgpu_drv.c:2458–2470`, `amdgpu_device.c:3076, 3352, 5011`) only after validating GPUVM isolation, scheduler lifetime, IRQ teardown, and reset handling. Then bring up the GFX ring to unlock Mesa/RADV/Vulkan and **PRIME render offload** (`DRI_PRIME=1`).
