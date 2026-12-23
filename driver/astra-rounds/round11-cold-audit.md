# Round 11 cold start and address audit

Use [round11-cold.ko](/home/user/.cache/4700s-round4.XBDwQHE5/round11-cold.ko) for kernel 6.19.10-300.fc44.x86_64. The [patch](round11-cold.patch) applies in amdgpu/ on top of the round 11 VM probe and the operator's two workarounds. The [build log](round11-cold-build.log) records the compiler version difference and skipped BTF without vmlinux. The [mock test](round11-cold-test.py) runs from amdgpu/. Patch reapplication matched all three compiled files. The unprepared cd505a95 run reached the FB readback guard and returned -EIO.

## Validity check

The direct cold runner is retired. A fresh boot alone leaves the platform state unverified. Exclude unprepared probes, partial initialization, oopses and stuck modules. Compare warm reloads only after independently confirmed platform initialization in the same boot. Record boot ID, module hash and reset history for every sample. Recheck FB readback on each reload. See [excluded boots](Findings.md).

Expect these messages in order before interpreting PRIME.

1. `sw_init UMA=0x460000000 size=0x10000000 vram=0x460000000..0x46fffffff offset=0x460000000`. Default GART is 0..0x1fffffff.
2. `GART root=` with equal PA and root. The full table and scratch page must fit inside UMA. The observed 0x46fe00000 table location may move.
3. `gfxhub FB verified` with fields 0x460 / 0x46f / 0x460. A mismatch returns -EIO after up to 100 polls spaced 10 µs apart. The check cannot power up GC or recover writes dropped before readiness.

Stop interpretation at the first missing check, rejected PDE, invalid read, skipped probe or flush timeout. Capture the earliest error. The direct semaphore and ACK polls now reject 0xffffffff on 13fd. Their timeout path still logs and can continue. The raw diagnostic vmid0_ack bit alone can be misleading.

## Early reads in this profile

Source paths below are relative to drivers/gpu/drm/amd/amdgpu. Scope is native x86-64 1002:13fd, Cyan2 GC 10.1.3, discovery=2, headless, no ATOM, no virtualization or XGMI.

| Stage and source | Result |
|---|---|
| amdgpu_discovery.c 449, 501, 1857, 2975–3026 and nv.c 638, 977–1014 | File discovery skips memory-based discovery. NBIO revision, firmware handshake and PCI setup do not supply FB geometry. |
| amdgpu_device.c amdgpu_device_ip_init around 3160–3230, gfx_v10_0.c early_init, gfxhub_v2_0.c and mmhub_v2_0.c init | Common runs before GMC. Scratch follows GMC software setup and precedes GMC hardware setup. GFX early setup installs functions and firmware metadata. Hub init builds offsets. GFX software harvest reads occur later. The v2.0 GFXHUB has no utcl2_harvest callback. |
| gmc_v10_0.c 569–590, 701–825, 872 onward and amdgpu_gmc.c 986–1037 | Skip no-ATOM display sizing. NBIO RCC_CONFIG_MEMSIZE is in MiB (nbio_v2_3.c 103). Zero or all ones warns and uses 256 MiB unless ipd_13fd_stop_on_invalid_vram=1 requests a stop. A conflicting size, System RAM overlap or unsupported topology stops setup. Absence of System RAM overlap alone cannot prove a reservation. The fixed range depends on the verified board layout. |
| gfxhub_v2_0.c 105–124 and gmc_v10_0.c 701–825 | Both OFFSET calls and the LOCATION_BASE call are bypassed on 13fd. The old diagnostic walk of a register-derived range is gone. BASE at 0x1720 masks to 24 bits before shifting by 24, yielding 0xffffff000000 on disconnection. Adding the carveout exceeds the 48-bit MC range. OFFSET at 0x170b shifts the raw word by 24, yielding 0xffffffff000000. TOP is 0x1721. See gc_10_1_0_offset.h 3695, 3725–28 and gc_10_1_0_sh_mask.h 13957, 14005–08. |
| amdgpu_gmc.c 213–239, 293–331 and gmc_v10_0.c 721–734, 1033–1098 | Validate placement, offset, aperture and nonoverlapping GART before allocation and before hub programming. GART must be aligned, VRAM-backed, within BO capacity and wholly in range. amdgpu_device.c 1487 restricts scratch to VRAM. A GTT fallback could require an early flush and both hubs use mc2pa for scratch. |
| gfxhub_v2_0.c 359–405 and gmc_v10_0.c 310–352 | First FB writes use known fields. Confirm all three before dependent hub programming. No additional pre-hub GC geometry source found in BO, TTM or GART setup. Virtual migration refresh in amdgpu_device.c around 5435 is outside this path. |

## Address consumers

- amdgpu_gmc.c 111–149 and 1126, amdgpu_ttm.c 1319–1360, gmc_v10_0.c 489–510. A normal local PDE uses MC address minus vram_start plus vram_base_offset. Fixing only the offset left the placement source unsafe. Both bases now agree. A SYSTEM PDE takes the supplied DMA address directly. The patch rejects malformed alignment, bits above 47 or SYSTEM addresses above the configured 44-bit DMA mask. The void callback clears address and flags and logs the rejection. The GART root is checked independently before either hub uses it.
- amdgpu_vm_pt.c 412, 647, 690 and amdgpu_vm.c 1176–1211, 1312–1332. PDE_PTE leaf addresses skip conversion. Local mappings use the VRAM base and resource cursor. SYSTEM mappings use contiguous DMA or per-page DMA data. gmc_v10_0_get_vm_pte adjusts flags. amdgpu_gart.c 320–424 and amdgpu_gmc.c 162 write DMA or dummy pages. No FB getter feeds those SYSTEM addresses. This does not validate the contents of every DMA mapping.
- Other base users include VRAM moves (amdgpu_ttm.c 257), PDB0, physical addresses and partitions (amdgpu_gmc.c 1097, 1140, 1387–91), later KFD SVM and display setup. aper_base supplies CPU mappings, PFNs, WC, P2P and exports in amdgpu_object.c 1062–1098, amdgpu_ttm.c 619, 654, 1973–81, amdgpu_vram_mgr.c 714, amdgpu_device.c 5037, 7072, amdgpu_amdkfd.c 500 and ../amdkfd/kfd_migrate.c 1042. A wrong aperture can corrupt where CPU stores land even though SYSTEM PTE arithmetic uses DMA.

## A/B/C interpretation

Hold prime_gl2_mode=1, prime_tcc_trial=0 and prime_gl2a_upper=0 fixed. See the [full matrix](round11-vm.md).

| Outcome | Interpretation and next check |
|---|---|
| A (1) succeeds or repeats vary | Repeat baseline under matched power history. The original stall may be timing-sensitive. |
| A fails, B (2) succeeds | Repeat A/B and inspect hdp_skip_condition. If HDP skipped, B tests the barrier and timing. |
| Only C (3) succeeds | Validate engine 17 range, ACK, no timeout, live GRBM count and selector 90 prepare response. At depth zero investigate stale leaf translations and ordering. |
| C fails with validated invalidate | Check PFP range, GPU-visible PTE and DMA target, permissions and return traffic. |
| ACK already set and calibration silent | Repeat with event selectors swapped as in D. Counts remain inconclusive until calibrated. |

GC segment 1 CHC_STATUS 0x2dc1 has NUM_REQ_PENDING_FROM_L2 at bits 19–10. 0x800 means CHC reports two pending from L2. Named tracker, buffer and VC0/1 stall bits are clear. CH_VC5_ENABLE 0x2d94 value 3 sets UTCL2_VC5_ENABLE at bit 1. Bit 0 is unnamed here. No client, VC tag or physical queue location follows from those fields (gc_10_1_0_sh_mask.h 29675–29715). 0x2dc2 is CHCG_CTRL.

Read pending as pre / after preparation / after PRIME. 0/0/2 correlates with PRIME. 2/2/2 predates PRIME and may hide turnover. 0/2/2 starts during preparation. 0/2/0 drains by the last sample. 0/0/0 allows transient traffic. For other patterns compare adjacent samples for net change. Discard raw all ones even if decoded as 1023. For reproducible growth correlate CHC cycle/request 0x05/0x06 with CHA inflight 0x21 and return stalls 0x22–0x26 before assigning ownership.
