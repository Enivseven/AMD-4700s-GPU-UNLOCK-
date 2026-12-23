# Round 85 · PFP upload executed, first scratch packet timed out

[Boot log](round85-before.log) · [Capture](round85-run.log) · [Key lines](round85-check.txt) · [Cleanup](round85-cleanup.txt)

Boot [REDACTED_UUID]. The earlier driver requested MODE1. Round 85 ran once. PFP primed in 19 polls, CE and ME in 18 each. The driver issued 128 PFP table data writes and version 0x94 with CP_ME_CNTL 0x15000000. Both active views cycled. The driver verified 65 GART pages for each firmware image and two for the ring.

Scratch remained 0xcafedead and WPTR/RPTR were 0x100/0. CP_STAT was 0x84008000, CPF status 0x94000003 and all three PCs sampled at 2. Across 107,795,260 cycles the selected fetch, MIU wait and PFP ROQ stall counters stayed zero. The VM fault register read zero. The upload fix alone did not resolve the timeout. No fence or shader test ran.

CP idle was unconfirmed after the halt request. The test left TCC unchanged and skipped APU reset. The unbound module was removed. Use a fresh cold boot for Round 86.

## Round 86 · Check the hardware side of the upload

[Patch](round86.patch) · [Tests](round86-tests.txt) · [Build](round86-build.log)

Same trial settings. Additional reads bracket the three firmware loaders, then sample while halted, before the first packet and after it. The pre-upload sample precedes PFP PRIME. A change across this interval cannot solely be attributed to the table writes.

GC 10.1 offsets are relative dwords from gc_10_1_0_offset.h. Field masks come from gc_10_1_0_sh_mask.h.

| Register | Segment and offset | Interpretation |
|---|---|---|
| CP_PFP_JT_STAT, CP_CE_JT_STAT | 0, 0x1ed3 and 0x1ed4 | JT_LOADED bits 1–0, WR_MASK bits 17–16. Compare transitions and retention. |
| CP_GFX_ERROR | 0, 0x1ddb | Bit 25 flags RB_FETCHER_UTCL1_ERROR. Bit 24 flags RDPTR_RPT_UTCL1_ERROR. |
| CP_FATAL_ERROR | 0, 0x1df0 | Bits 0 and 1 flag CPF and CPG fatal errors. Bit 2 is GFX_HALT_PROC. Bits 3 and 4 are controls. |
| CP_PFP_COMPLETION_STATUS, CP_CE_COMPLETION_STATUS | 1, 0x20ec and 0x20ed | Low two bits are STATUS. Record transitions without assigning undocumented meanings. |

Reject all-ones samples. If a fatal indication appears, identify the first phase and stop further submissions. If bit 25 rises on submission, investigate the ring translation path. If only bit 24 rises, inspect read-pointer writeback separately. If loaded fields clear, locate the transition before further queue changes. A persistent zero needs comparison with a healthy direct-load configuration. The headers alone do not prove which loaded bits should be set. If the fields persist and errors stay clear, compare fetch scheduling and queue eligibility with a working legacy ring before changing thresholds. If scratch succeeds, check fence completion before testing shader dispatch.
