# Round 13 · PFP fetch and translation

[Module](/home/user/.cache/4700s-round4.XBDwQHE5/round13.ko) · [Patch against round 12](round13-walker.patch) · [Build](round13-build.log) · [Counter mocks](round13-test.py) · [Placement mocks](round13-local-test.py)

Kernel 6.19.10-300.fc44.x86_64. Build ID fb29e675992631309c165543a75ce5895d281b16. SHA-256 29c33261bf93b5b453b6b2807a2a28a61aa6c4c289c8ae82d4cad56a5deaadc5. The module was compiled and tested offline. Kbuild warned about the GCC version and skipped BTF without vmlinux. The patch reproduces the compiled input byte for byte.

## Evidence check

[Boot 6cb9c3ed journal extract](round13-input.log), lines 183–188, contains mode 1, 136/136 busy, a prepare and PRIME pair, and CHC pending 0/0/2. There is no matched idle interval, control line or four-phase report. The live module build ID at inspection was 1f34123e97371232ad20546c2f9f4cdafcd33fce. The archived round12.ko is f40066ec840cfc42078947781481781f99639a94. The current module identity cannot establish which binary emitted an earlier line, but the observed format lacks the round-12 measurement. Treat this as pre-PRIME activity only. The healthy reference also reports GCVM_L2_STATUS=1. The ACK was high on both sides and this mode issued no extra invalidate. Earlier mode 3 lowered the priority of stale translation without proving a fresh walk. The native APU HDP helper returned early.

## Functional trial

Use matched initialized runs with prime_vm_mode=1, prime_gl2_mode=1, prime_tcc_trial=0, prime_gl2a_upper=0 and prime_utcl1_pair=0. Require round=13 probe=1, control, window=idle and window=prime. Preserve the full journal and check the actual module build ID. No invalid addresses or second PRIME after a timeout.

| prime_local_fw | Placement and expected evidence |
|---|---|
| 0 | Existing GTT control. Expect in_gart=1 and normal GART validation. |
| 1 | PFP alone in pinned local VRAM. Require local PFP verified, a matching actual IC base and in_gart=0. CE, ME and ring remain GTT. |
| 2 | PFP, CE and ME local. Require three local verifications. Ring remains GTT. Check gfx ring test and RPTR progress. |

The allocation is constrained to the verified 256 MiB carveout and checked for VRAM placement, alignment, MC-to-PA identity and GART nonoverlap. CPU readback checks every firmware byte before programming. This changes the source aperture and allocation timing. It avoids dependence on the original GART leaf for that image. It cannot prove the hardware bypasses all translation logic. In mode 1 a later CE or ME failure is distinct from a PFP failure. The graphics ring still has to work and a known-answer compute dispatch is needed to validate CUs.

## XACK and path

navi10_enum.h 15877–15900 names separate CPG TCIU read (0x32), UTCL1 stall (0x30), UTCL2IU busy/stall (0x39/0x3b) and XACK/XNACK (0x41/0x42). One XACK records an interface event. It contains no VA, VMID, source of translation, page-walk completion or returned data. The older utcl1_stall channel is CPF. CP_STAT bit 14 and CP_STALLED_STAT3 bits 18/19 are CP-specific busy and free/tag waits (gc_10_1_0_sh_mask.h 6420–21, 6584). Read CPG_UTCL1_CNTL 0x1ddc bits 24–26 for drop, bypass and invalidate and check CPG_UTCL1_ERROR 0x1dfe. Compare CP_PFP_IC_BASE_LO/HI/CNTL in segment 1 at 0x5840–42 against the reported BO, VMID and clamp.

A valid GART miss at depth zero needs a leaf PTE fetch. There is no intermediate PDE chain. For VA 0xa4d000 with GART start zero the entry index is 0xa4d, byte offset 0x5268, expected address 0x46fe05268 with the captured root. To distinguish an actual memory walk from cached state, correlate a cold valid mapping with a read of that PTE cache line (0x46fe05240 for a 64-byte line) tagged to UTCL2, then compare a warm same-page control and a fresh valid firmware alias on another PTE line. Require independently established trace coverage and account for prefetch. A failed PRIME can leave outstanding requests, so use independent reset-equivalent attempts. An invalid base can trigger clamp or fault handling, and a repeated XACK alone does not distinguish the cases. No tagged memory trace is implemented by this patch.

navi10_enum.h 12598–12600 gives distinct GL2_EA_CID_CP=4 and GL2_EA_CID_UTCL2=6. GCVM_L2_CNTL4 has separate VMC_TAP_PDE/PTE_REQUEST_PHYSICAL fields and both are clear on both boards (gfxhub_v2_0.c 258–261). The evidence supports different request origins with possible shared downstream arbitration. It does not specify whether a walker read traverses GL2C tags, bypasses cache, or shares a particular TCIU link. CHC and GCR counts do not identify walker traffic.

The auxiliary UTCL1 pair is per shader array according to [AMD PAL](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L1131-L1140). SE0/SA0 counts are corroboration only. Coverage of CPG is unknown. prime_utcl1_pair=0 selects hits/misses 2/3, 1 requests/to-L2 1/8, 2 outstanding accumulation/credit stalls 9/10 (navi10_enum.h 20019–29). Segment 1 SELECT 0x3d63/64, LO/HI 0x351c–1f. Compare with idle and require positive activity before interpreting zeros. An L1 miss still allows an L2 hit.

## Register comparison

[CSV](round13-diff.csv) · [Reproducer](round13-diff.py). Run from amdgpu/ with optional 4700S and reference log paths. The original L2WIN loop suppresses zeros (gfx_v10_0.c 6201–05). Use the final powered scan, preserve explicit all-ones values and keep omissions unknown. The reference lacks the new segment 1 windows. New walker snapshots preserve explicit zeros. Of 24 directly comparable registers 22 agree.

- 0x15e9 differs by bit 19 ENABLE_RETRY_FAULT_INTERRUPT (0x000e0000 vs 0x00060000). Low priority unless a retry is recorded. 0x15ef is the allocation-dependent default fault page (0x7e3c1 vs 0x7e3ff). Never copy the reference pointer.
- 0x15e0/2/3, 0x15f8, 0x15ff, 0x1601, 0x1620, engine 17, VMID0 root and MX L1 control agree. The two fault MM masks now agree too. CNTL5=0x3fe0 decodes to priority client 0x1ff. No special meaning for that value is assumed.
- Macro throttle time/limit 0x1603/4 and micro 0x1605/6 are absent in both sparse scans. Header defaults are zero. TIME uses bits 23–0 and LIMIT bits 15–1 (gc_10_1_0_sh_mask.h 12331–50, gc_10_1_0_default.h 1644–47). Highest-value missing comparisons are these four fields, CP-specific controls and GCUTCL2_CGTT_CLK_CTRL segment 1 0x5adc. RLC_RLCS_UTCL2_CNTL 0x4ee6 is RLC-specific. The RLC UTCL1 prewalker 0x4ccd–4cd2 is separate. No replay or trigger writes.
- Extra observations include GRBM_STATUS3 bit 6 interrupt credit pending, GCR_CMD_STATUS bits 29–28 and 31 NACK status/error, and GRBM invalidate range 0xdc6/7. None individually establishes a blocked PTE read.

## Decision tree

1. Missing marker, no idle window, wrong IC address or failed local verification → exclude the run and resolve build identity or placement.
2. Idle XACK present → establish background traffic. PRIME-only XACK and CHC growth support correlation. XACK unchanged on local and GTT weakens its value as a GART-walk indicator.
3. Idle busy near 100% with no pending, domain, fault or stall signal → compare a matched healthy idle window first. If abnormal pending, context or IU stalls persist from idle, bracket GART enable, engine 17 flush and IC invalidation to find the first transition. This is the init-wedge branch.
4. CHC rises only at PRIME → prioritize the outstanding response path. Check CP free/tag waits, NACK, requester identity and return traffic. A count of two cannot identify two particular CP reads.
5. Local PFP succeeds while GTT fails → repeat the control, then test mode 2. Inspect the GART leaf and system-memory return path. If local firmware runs but ring fails, focus on ring memory and doorbells.
6. Both placements fail with matching IC readback → prioritize shared CP fetch, arbitration and return handling. If busy begins only at PRIME, deprioritize an init wedge. If a new walker fault appears decode CID, VMID and fault address first.
7. Ring passes → establish fence completion, then validate actual compute separately. PRIME success alone does not establish working CUs.
