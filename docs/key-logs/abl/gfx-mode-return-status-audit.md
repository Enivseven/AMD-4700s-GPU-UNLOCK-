# ABL GFX-mode call return-status audit

**Correction to graphics-mode error handling.** The ChangeGfxModeCAR helper checks the supervisor-call status before it returns. On nonzero status it loads error tag 0xae6b0611 and calls an error handler. If the preceding diagnostic calls return, that handler calls a routine that sets r1 to 0xffffffff, adds one into r0 with flags, and branches on zero back to the same addition. Nothing in the loop changes r1. Ordinary execution therefore stalls on this failure path before the caller can continue. Zero status skips the error handler. The caller does discard the eventual return value, but that observation applies only if the helper returns. All nine full ABL1 bodies have this failure loop. This does not establish that a failed board reached this call or that zero status means functional graphics. See logs/abl/gfx-mode-failure-loop.tsv for offsets.


Date: 2026-11-27

## Result

All nine sampled ABL1 payloads contain the same conditional call pattern to `GnbSmuRequestChangeGfxModeCAR`, and in each body the instruction immediately after the `BL` loads a new value into `r0`. No branch or status test consumes the helper's returned `r0` before it is overwritten. Thus this call's return status does not gate the caller's subsequent initialization flow in any sampled build.

| ABL1 body | Call instruction | First instruction after return |
|---|---:|---|
| 4700S C03 | `0x6cb8` | `0x6cbc: ldr r0,[r4,#4]` |
| 4700S C06 | `0x6cb8` | `0x6cbc: ldr r0,[r4,#4]` |
| 4700S C07 | `0x6cb8` | `0x6cbc: ldr r0,[r4,#4]` |
| 4700S C08 | `0x6cb8` | `0x6cbc: ldr r0,[r4,#4]` |
| 4700S C09 | `0x6d40` | `0x6d44: ldr r0,[r4,#4]` |
| 4700S C0A | `0x6dec` | `0x6df0: ldr r0,[r4,#4]` |
| BC-250 P2 | `0x74c4` | `0x74c8: ldr r0,[r4,#4]` |
| BC-250 P3 | `0x74c4` | `0x74c8: ldr r0,[r4,#4]` |
| BC-250 P5 | `0x7664` | `0x7668: ldr r0,[r4,#4]` |

The broader caller *does* gate entry to the GFX-mode helper: prior status must be zero and its local state field must equal six; it passes `mode=0`. That precondition is separate from the helper's return. In C0A, the helper tests the service status at 0x58ce–0x58d0. Nonzero enters the assertion path. On zero it passes the output word to the logger, then returns. The instructions after the logger do not explicitly restore the saved status to r0. The direct caller discards r0 regardless. The graphics effect of mode zero and actual invocation remain unresolved.

## Reproduction and bounds

The original table was extracted from `logs/abl/abl-gfx-all-builds.txt`, generated over the truncated first-pass bodies. The same nine results were rerun on complete decompressed bodies; the complete output is `logs/abl/gfx-mode-full-all-builds.txt`, and it still finds exactly one direct BL candidate to the helper in each image with the same following instruction sequence. Extraction limitations and corrected body hashes are documented in `logs/abl/full-body-extraction-correction.md`. The complete-body helper listing is `logs/abl/gfx-mode-full-body-recheck.txt`.

This is static control-flow evidence only. It does not prove the helper was reached on a retail unit, that the service call succeeds or fails, that mode zero means enable/disable, or that later GFX initialization exists. No service was invoked and no hardware was modified.

C0A completion diagnostic: the pointer loaded at 0x58dc is 0x6987c. Its format is 'PSPSMC_MSG_ChangeGfxMode returns 0x%x, SmuMessageResponse = 0x%x\n'. The logger receives saved SVC r0 in r3 for the first substitution and the output word from [sp+4] as its stacked argument for the second. Look for an actual rendered line on a matching early boot trace; the entry and send lines precede SVC and cannot establish completion. Firmware string presence alone provides no runtime result.

C0A diagnostic availability: the helper calls logger 0x130c with class 0x100000. That wrapper passes this class through to 0x1354. Before formatting, it calls 0x1332, which walks a null-terminated pointer list and returns one if any first-method callback returns nonzero. At 0x137a a zero return branches past the formatting and output loop. A boot can therefore execute the successful service path without emitting the completion line. The selected output device and runtime callback values are unmeasured.
