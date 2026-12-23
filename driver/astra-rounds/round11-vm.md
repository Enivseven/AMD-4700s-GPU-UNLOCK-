# Round 11 · VMID0 translation and PRIME

Use the [cold-boot preflight and hardened module](round11-cold-audit.md) before this experiment.

## Evidence and corrected offsets

The operator confirmed the zero GL2C configuration was truncated output. GL2C[0], GL2A configuration and clock windows match the reference. Retire configuration replay. The observed traffic signature is CPG sent 4, XACK 1, XNACK 0, GL2C request counts zero on 0–15 and GL2A destination counts zero on 0–7. There is no request identifier tying these events together. Interpret zero counts only in domains with valid positive controls.

All offsets below are DWORD indices relative to the indicated GC base. The [archived 4700S capture](round8-20261221-013604-bank0.log) has an unambiguous segment-1 row layout. In the 2d90 row the fifth value is 3. In the 2dc0 row the second value is 0x800 and the third is 0xff.

| Segment 1 | Header identity | Decode |
|---|---|---|
| 0x2d98 | Unnamed in GC10.1 | Archived zero. The supplied 3 cannot be decoded at this literal address. |
| 0x2d94 | CH_VC5_ENABLE | Archived 3. Bit 1 UTCL2_VC5_ENABLE is set. Bit 0 has no name in this header. This is a control. |
| 0x2dc1 | CHC_STATUS | Archived 0x800. NUM_REQ_PENDING_FROM_L2 = (word & 0x000ffc00) >> 10 = 2. All other documented flags clear. This is instantaneous occupancy, without a client tag or timestamps. |
| 0x2dc2 | CHCG_CTRL | BUFFER_DEPTH_MAX bits 3:0, VC0_BUFFER_DEPTH_MAX bits 7:4. Archived 0xff sets both to 15. Literal 0x800 sets neither. Bit 11 is unspecified. |

See gc_10_1_0_offset.h:8117–8124 and gc_10_1_0_sh_mask.h:29676–29715. No attempt is made to write these registers. The timing of changes matters more than a single occupancy reading.

**Base 0 0x15d8–0x15dd is unnamed in GC10.1.** L2_CNTL starts at 0x15e0. The supplied 0x01ff00ff, 0x11 and 0x10 have no verified meanings at those offsets. The [4700S raw file](4700s-l2win-dump.txt) contains all ones at those slots in the unusable first pass, and its second block starts at 0x15e0. No valid saved pair corroborates the three new values. Do not select or reset counters through those offsets.

## Actual GCVM counters

[AMD PAL GFX10 McVmL2](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L819-L839) describes one global scope with two direct modules and eight legacy CFG counters. Local gc_10_1_0_offset.h:8735–8742,9267–9278 and gc_10_1_0_sh_mask.h:33074–33150 define the direct pair. All use GC segment **1**.

| Module | SELECT | SELECT1 | MODE | LO | HI |
|---|---|---|---|---|---|
| GCVML2_PERFCOUNTER2_0 | 0x3d3c | 0x3d3e | 0x3d40 | 0x34f8 | 0x34fa |
| GCVML2_PERFCOUNTER2_1 | 0x3d3d | 0x3d3f | 0x3d41 | 0x34f9 | 0x34fb |

SELECT has PERF_SEL at 9:0, PERF_SEL1 at 19:10, CNTR_MODE at 23:20, PERF_MODE1 at 27:24 and PERF_MODE at 31:28. The probe uses the primary selector with accumulation mode zero. SELECT1 has PERF_SEL2 at 9:0, PERF_SEL3 at 19:10 and modes 3/2 at 27:24 and 31:28. It is set to the header default 0x000fffff. MODE has four 2-bit compare modes in 7:0 and four 4-bit compare values in 23:8, set to zero. Read the frozen direct count as (HI << 32) | LO. The patch saves and restores all touched selects and auxiliary words.

The unused legacy GCMC_VM_L2_PERFCOUNTER0–7_CFG words are 0x3d2c–33. PERF_SEL is 7:0, PERF_SEL_END 15:8, PERF_MODE 27:24, ENABLE 28, CLEAR 29. RSLT_CNTL 0x3d34 selects the result in bits 3:0. Shared LO/HI are 0x34e8/0x34e9, with only HI bits 15:0 contributing to the 48-bit result. The upper half is a compare value.

### Which events can be trusted

The [PAL enum](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/chip/gfx9_plus_merged_enum.h#L2528-L2621) numbers selectors 0 through 90 inclusive. PAL's [block definition](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L826) identifies decimal 90 (0x5a) as L2 invalidations. Neither this table nor the local navi10_enum.h supplies defensible direct GCVML2 request, walk, PDE/PTE hit, fill or return IDs. Selectors 0–89 remain raw. Event 0 is an exploratory channel. Never label it as cycles, requests or misses. A numeric sweep alone cannot establish event names.

| Scope | Events used | Meaning and limit |
|---|---|---|
| GCVML2 direct | 90 / 0 by default | Calibration during explicit invalidation, plus an unlabeled raw event. Override separately with prime_vm_event0 and prime_vm_event1, decimal 0–90. |
| GCR | 0x59 / 0x5a | UTCL2_REQ / UTCL2_RET on the GCR path. Not a total of page-table reads or CP returns. Other GCR IDs 0x5b/5c/5d cover out-of-credit, inflight and filtered returns. |
| GRBM | 0x00 / 0x22 | COUNT as a timing/liveness control and UTCL2_BUSY as a block activity signal. |
| CPG and CPF | 0x41 / 0x42 and 0x13 | CPG XACK/XNACK and CPF translation stall as in earlier passes. No address attribution. |

GCR and GRBM definitions are in navi10_enum.h:20003–20007 and 15602,15636. The value 0x5a has different meanings in GCR and GCVML2. Keep the block name with every ID.

## Invalidate path and hypothesis

VMID0 is enabled with PAGE_TABLE_DEPTH=0 in gfxhub_v2_0.c:273–282. The saved 0x1620=0x007ffe01 confirms that bits 2:1 are zero. PFP is a GTT BO in gfx_v10_0.c:6753 and the PFP instruction base selects VMID0. A normal flat GART lookup has no intermediate PDE chain. Prioritize a stale leaf translation, page visibility or wrong GART mapping over stale intermediate PDEs. A successful XACK does not establish a correct physical address. The existing CP GART verification calls amdgpu_gart_invalidate_tlb at gfx_v10_0.c:7019,7067 during CP start, after the earlier PRIME. CPU readback from the verified UMA aperture and historical all-ones BAR0 reads must be distinguished.

| Register | 4700S | BC-250 | Interpretation |
|---|---|---|---|
| ENG0_REQ 0x1643 | 0x02f80000 | 0x00f80001 | 4700S matches mmGCVM_INVALIDATE_ENG0_REQ_DEFAULT (gc_10_1_0_default.h:1686). Bit 25 is unnamed. Only the reference sets request bit 0. |
| ENG0_ACK 0x1655 | 0x00010000 | 0x00010001 | Both have semaphore bit 16. Only the reference has VMID0 ACK bit 0. |
| ENG17_REQ / ACK 0x1654 / 0x1666 | 0x00f80001 / 0x00010001 | same | Both already show a VMID0 request and ACK on the GART engine. |
| ENG17 range LO / HI 0x1689 / 0x168a | 0xffffffff / 0x1f | same | Full programmed range in both captures. |

Sources are [4700S](4700s-l2win-dump.txt) lines 437,454–455,472,507–508 and [BC-250](bc250-l2win-dump.txt) lines 35,52–53,70,105–106. See gc_10_1_0_sh_mask.h:13075–13083,13410–13411. A snapshot of an ACK already high cannot independently establish completion of a fresh flush.

1. gfxhub_v2_0.c:350–362 programs the full range on all 18 engines at hub setup. The patch logs engine 17's range instead of rewriting it.
2. Before PRIME, mode 3 orders CPU stores with wmb() and calls the existing GC10 GMC flush callback exactly as the GFXHUB init path does. gmc_v10_0.c:259–343,1034–1044 uses engine 17 and calls amdgpu_device_flush_hdp once. amdgpu_device.c:7467–7483 returns early on a native x86-64 APU or CPU-connected XGMI. hdp_skip_condition=1 records this condition. Mode 2 then tests the barrier and timing only. The patch does not force an HDP register write on such hardware.
3. With KIQ not ready the callback takes invalidate_lock, writes 0x00f80001 to ENG17_REQ, performs the GC10.1 dummy request read and waits for ACK bit 0 with the driver's timeout. The semaphore workaround applies to MMHUB only. A timeout is logged by the existing callback, which returns void. Preserve its error line. The diagnostic continues to collect PRIME data even if the invalidation failed.
4. gfxhub_v2_0.c:55–74 sets VMID0 bit 0, flush type 0, L2 PTE bit 19, PDE0/1/2 bits 20–22 and L1 PTE bit 23. Fault clearing and 4K-only mode remain clear. This targets VM translation caches, not a graphics GL2C data-cache writeback or global reset.

## Experiment and interpretation

Exclude every run lacking prior platform initialization. Both cd505a95 and cfa2e72e are excluded. Compare matched warm reloads within one initialized boot, with verified FB readback, identical module hash, unchanged firmware and prime_gl2_mode=1 prime_tcc_trial=0 prime_gl2a_upper=0 on every run. Mode 1 of the older GL2 survey includes masked slots and changes no GL2 configuration. Use prime_gl2_mode=0 instead throughout if the masked-slot survey is unstable. Do not combine with replay. The diagnostic is off by default. Keep the entire kernel log, especially any “Timeout waiting for VM flush” line.

| Run | Extra option | Preparation |
|---|---|---|
| A | prime_vm_mode=1 | Matched counter plumbing with no new flush |
| B | prime_vm_mode=2 | CPU store barrier and HDP helper |
| C | prime_vm_mode=3 | CPU barrier, HDP helper and full GFXHUB VMID0 translation invalidate |
| D | prime_vm_mode=3 prime_vm_event0=0 prime_vm_event1=90 | Optional selector swap if calibration is inconclusive |

The prepare sample ends before the counter reset and normal single PRIME. The prepare intervals vary in length. Compare changes against their own timing control, not absolute counts across intervals. CHC and VM L2 triplets mean before preparation, after preparation, after PRIME. The first GCVML2 lane should show a mode-C prepare response for event 90 if supported. Check select_rb=0x5a,0, a live GRBM control during PRIME, and all skip messages. Selector readback alone cannot validate a counter.

| Result | Next decision |
|---|---|
| Wrong range, VM flush timeout, invalid all-ones reads or missing ACK | Treat mode C as unvalidated. Investigate hub readiness, range, active engine and timeout first. |
| VMID0_ACK already high and event 90 silent | ACK may predate the attempt. Swap selectors in D and check control liveness. Avoid treating a raw zero as proof of no walks. |
| A fails and B succeeds | Repeat matched A/B. Check visibility and ordering. If the HDP helper skipped, distinguish the barrier from incidental timing. |
| A and B fail, C succeeds reproducibly | Strong support for stale VM translation or ordering at this stage. At depth zero, focus on leaf PTE timing. Check PFP address and DMA mapping, then ring/fence completion. |
| C fails despite a validated invalidate | Deprioritize stale translation. Check PFP page range, actual GPU-visible PTE, execution permissions and fabric response. A flush cannot fix incorrect bytes or addresses. |
| A succeeds, results alternate, or only C regresses | Restore mode 0 and repeat under matched initialization and reset history. Check timing, active engines and reset history before attributing cause. |
| pending changes 0→0→2 with live counters | PRIME correlates with two outstanding CHC requests. Trace response and credits. A 2→2→2 pattern predates PRIME. Neither identifies the originating client. |
| GCR requests without returns, or UTCL2 busy persists | Compare against the no-flush control, add GCR 0x5b/5c and check translation fault/retry flags. A zero GCR pair does not exclude other clients. |
| Raw event responds | Keep its numeric name. Validate with a controlled workload and a source-backed mapping before assigning a specific walk, fill or return meaning. |
