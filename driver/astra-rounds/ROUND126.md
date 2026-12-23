# Round 126 · Arithmetic and vector memory isolated

Boot `[REDACTED_UUID]`. The bound compute diagnostic verified 43,520 sums through fence 9. The baseline uses the private test VM and queue. Desktop graphics and unrestricted userspace jobs remain untested.

| Targets | Result |
|---|---|
| 82, 83 | Register-only arithmetic completed at fences 11 and 13. No readback. |
| 122, 123 | SE0 SA0 WGP0, SIMD2 and SIMD1. Scalar reports returned the expected first-lane sum 0x12600011 and HW IDs 0x200 and 0x100. |
| 142, 143 | SE1 SA0 WGP0, SIMD0 and SIMD3. Both sums matched. HW IDs 0x40000 and 0x40300. |
| 162 | First selection completed the vector load and wait at fence 23. No value readback. |
| 202 | First selection passed all 32 vector-store tag checks at fence 25. |
| 163 | Second selection on SE0 timed out with no vector store in the program. Hardware reached 26 of 27. SE0 status 0x0a000016. The printed zero ID is a placeholder for this variant. |
| 203 | Skipped after timeout. |

Four requested mask positions produced checked arithmetic across two WGPs. These observations cannot certify four independently working physical CUs or all 40. The load test isolates a failure without a vector store. A run-order effect remains possible.

Queue unmap timed out and KIQ still reported active. The device was unbound. A new cold boot is required before another load. Evidence is in round126-run.log, round126-target-*.log and round126-stop.log.

## Round 127 plan

Compare 122/123 and 142/143, then sample scalar reports on additional WGPs (144, 124, 145, 125) before the riskier memory tests. If successful, compare 202/203, then 162/163. Stop on the first failure. Each single-wave job now samples eight indexed views before and after the submission, including the error path. Instance numbers are raw selector values. They have no confirmed one-to-one relationship with physical CUs.

Use gc_10_1_0_sh_mask.h to interpret changes from the pre-dispatch sample. TCP_STATUS VM_BUSY (0x100) together with TCP_UTCL0_STATUS fault or retry (1 or 2) points to translation. TCP_STATUS MEMIF_BUSY (0x400) with GL1C_STATUS GL2_REQ_VC0_STALL (8) supports downstream backpressure. READ_BUSY (0x40) alone leaves the cause open. Zero deltas may mean an unobserved instance or a transient condition. If scalar reports fail on a new WGP, investigate placement and shared execution prerequisites before blaming vector memory.
