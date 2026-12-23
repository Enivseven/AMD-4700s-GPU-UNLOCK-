# Round 12 · Does UTCL2 activity precede PRIME?

## What the journal resolves

[Filtered kernel journal](round11-abc-extract.log), lines 9–37, 38–66 and 67–95. The earlier uninstrumented attempt is separate. All three instrumented PRIME attempts timed out at 50,000 polls. VMID0 depth was zero and PFP 0xa4d000 was in the GART. All had XACK=1, XNACK=0 and no measured GCR UTCL2 request or return.

| Mode | Busy / count during preparation | Busy / count during PRIME | GCVM 90 / 0 during PRIME |
|---|---:|---:|---:|
| A | 137 / 137 | 53,550,152 / 53,550,152 | 0 / 53,550,152 |
| B | 137 / 137 | 54,373,374 / 54,373,374 | 0 / 54,373,374 |
| C | 972 / 972 | 54,075,897 / 54,075,897 | 0 / 54,075,897 |

GCVM_L2_STATUS was 1 before preparation, after preparation and after PRIME. CHC_STATUS was 0 / 0 / 0x800 each time, so CHC counted two additional pending requests during the PRIME interval. The short A sample already shows busy before PRIME. A full idle comparison is needed to assess persistence. Only GL2C slot 0 had a live cycle control. Slots 1–15 cannot exclude traffic. These GL2A samples cover destinations 0–3. No positive control establishes GL2A or GCR sensitivity.

The native APU HDP helper returns early (amdgpu_device.c 7468–7476). All runs show hdp_skip_condition=1. B tests a store barrier and timing. C also invokes the GFXHUB engine 17 callback. Its ACK is 0x10001 before and after, without a recorded timeout. The preparation counter for 90 is zero. This weakens a simple missing invalidate explanation. It leaves actual visibility and fresh invalidation completion unresolved.

## Measurement protocol

[Patch against round-11 gfx_v10_0.c](round12-idle.patch). The existing probe gate applies. Mode 0 has no new windows. Keep the existing initialized platform and other variables fixed. Use mode 1 for the idle comparison. Repeat with mode 3 for the invalidate comparison. Swap prime_vm_event0=0 and prime_vm_event1=90 on a matched repeat of each if needed. No GL2 replay or TCC trial. No additional PRIME is issued.

1. With the monitor available, run 1,000 one-microsecond polling iterations with GCVM 0/0, GRBM COUNT/COUNT and CPG0 ALWAYS_COUNT. Both GCVM and GRBM control selects should read zero. Compare both lanes to their peer and to CPG. Reset and restore CPG XACK. The calibration adds delay before the pre snapshot.
2. Collect pre and after-prepare snapshots around the existing A/B/C preparation. Confirm requested GCVM selectors and GCR 0x59/0x5a, GRBM 0/0x22 readbacks.
3. Reset and count 50,000 reads of CP_PFP_IC_OP_CNTL with the normal one-microsecond delay and no PRIME write. Freeze, read every selected instance and reset. This is a no-PRIME polling baseline after IC invalidation. It includes MMIO activity and cannot establish quiescence earlier in init.
4. Issue the original single PRIME. Stop on success or the same iteration limit. Compare busy/count and per-cycle rates since actual wall time includes MMIO and successful PRIME can finish early. Group idle slots follow the existing PRIME order. GL2C uses request, cycle, DRAM credit stall and return. GL2A uses the selected bank's four consecutive destinations. Read pre, prepare, idle and prime phase lines in order. Discard all-ones status and failed or skipped captures.

## Selector evidence

[AMD PAL numeric enum, lines 2528–2621](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/chip/gfx9_plus_merged_enum.h#L2528-L2621) enumerates every decimal ID 0–90. [GFX10 block setup, lines 818–839](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L818-L839) lists a global UTCL2 with two direct and eight legacy modules and associates the maximum ID 90 with L2 invalidations. Only that comment supplies a semantic label here. It does not certify Cyan implementation. No defensible GCVM numeric IDs for walk request, walk return, fill or ALWAYS_COUNT were found. GCVM 0 is an empirical timing candidate. PERFMON enable mode ALWAYS_COUNT controls gating, separate from event selection.

The named alternatives in navi10_enum.h 20003–20006 are GCR UTCL2 request 0x59, return 0x5a, out of credit 0x5b and inflight 0x5c. Only the first pair is programmed. These monitor GCR traffic and cannot stand in for page-walk events. GRBM COUNT and UTCL2_BUSY are 0 and 0x22 (15602, 15636). CPG ALWAYS_COUNT is 0 (15833). For GCVM, swap lanes and require the cycle-like response to follow 0 and any invalidate response to follow 90 specifically during C preparation. A responsive zero control validates counting on a lane without proving event 90 works.

## Status decoder

GC DWORD offsets use base 0 except CHC at base 1. See gc_10_1_0_offset.h 2041, 3203, 3221, 4019 and 8121 and gc_10_1_0_sh_mask.h 5545–5575, 12058–12071, 12153–12162 and 29681–29710.

| Register | Interpretation |
|---|---|
| GRBM_STATUS2 0x0da2 | Bit 15 UTCL2_BUSY (0x8000), bit 18 UTCL2_RQ_PENDING (0x40000). Aggregate activity and pending indications. No source attribution to walker, UTCL1 interface or UTCL2IU, and no documented exact equivalence to the GRBM perf event. |
| GCVM_L2_STATUS 0x15e3 | Busy bit 0, context-domain bitmap bits 16–1, PTE/PDE parity bits 21–17. Value 1 has no asserted context or parity bits. |
| GCVM_L2_PROTECTION_FAULT_STATUS 0x15ec | Walker error 3–1, permission 7–4, mapping 8, client 17–9, VMID 23–20. Compare new bits against preexisting faults. A clear word cannot prove a walk finished. |
| CPG_UTCL1_STATUS 0x1f54 and TCI_STATUS 0x1901 | Client fault, retry and PRT bits 0–2, plus TCI busy bit 0 respectively. |
| CHC_STATUS 0x2dc1 | Bits 19–10 count requests pending from L2. No client or VC attribution. |

## Decision tree

| Observation | Next action |
|---|---|
| Control dead, selector mismatch or count pinned to a lane after swapping | Quarantine that lane. Verify indexing and reset, then repeat with both selectors zero. |
| Both busy fractions near one and status busy before PRIME | Move the first sample earlier, around GART enable, engine 17 flush and PFP IC invalidate. Locate the first transition before naming the walker. |
| Busy throughout idle, CHC 0 through idle then 2 | Separate persistent busy from PRIME-correlated backlog. Prioritize return path and outstanding request tracking. Check pending and context transitions. |
| Busy begins during PRIME with new request pending or domains | Correlate with XACK, TCI, client retry and new fault bits. Trace VMID0/PFP DMA target before assigning a sub-block. |
| CHC rises during idle or preparation | Isolate background or preparation traffic with mode 1. A fixed count can conceal turnover. |
| Busy count saturated but both raw busy indicators consistently clear | Check GRBM selector sensitivity and sample intermediate status in a separate experiment. Endpoint samples can miss pulses. |
| Fault or parity first appears | Decode client, VMID and error fields and inspect the corresponding entry. Avoid inferring a silent drop. |
| 90 counts only during C preparation on either lane | Stronger invalidate evidence. If PRIME still fails, deprioritize stale translation and inspect request completion. |
| 90 silent on both live lanes | Leave event support and invalidate observability unresolved. Check ACK transitions independently. |
| PRIME succeeds after extra delay or outcomes vary | Compare to round 11 at matched reset history. Separate calibration delay from the added idle delay before attributing cause. |
