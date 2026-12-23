# Round 99 hardware result and Round 100 queue control

[Round 99 log](round99-run.log) on boot [REDACTED_UUID] at 203.538–204.060 seconds. The descriptor read back 0x3 per engine. SE0 and SE1 each completed one 32-lane shader on SA0 WGP0 SIMD0 in seven polls, with distinct fences and unchanged guards. The third submission left all 32 words unchanged and never signaled. Both pointers reached 0x500, with no reported HQD or VM fault. KCQ unmap failed and KIQ stayed active. Deferred cleanup ran. Stop on this boot.

This reproduced the [Round 98](ROUND99.md) result across two boots. Restricting the requested mask to SA0 did not rescue the third dispatch. The failed wave produced no hardware ID, so its placement remains unknown.

## Round 100

[Driver patch](round100.patch) retains Round 99 placement, serial dispatch and shader code. After two verified completions, submit just RELEASE_MEM with a fresh 0xa0f0cafe value. Check the actual pointer in the midpoint line. Only proceed on a matching fence and healthy queue. [Mock tests](round100-tests.txt) cover timeouts, allocation failure and queue errors.

- If the midpoint stalls at 0x500, failure can occur without a third shader. Check the queue, ring page boundary, prior work draining and fence writeback.
- If it passes at 0x500 but the third shader stalls at 0x600, the queue crossed that boundary. Inspect shader state and per-engine scheduling. This does not isolate a particular CU.
- If all four pass, check clean teardown and repeat before attributing success to the extra fence. The status sampling also changes timing.
- The GC10.1 header defines SPI_CSQ_WF_ACTIVE_STATUS as a single 32-bit ACTIVE field. Do not infer individual CU IDs from its bits. Compare GRBM_STATUS_SE0/1 SPI_BUSY (bit 27) and UTCL1/TCP/GL1CC busy (bits 3/4/5) across trials.
- Do not retry after an unconfirmed stop.
