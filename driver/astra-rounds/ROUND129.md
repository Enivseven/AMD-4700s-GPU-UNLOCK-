# Round 129 · Paired WGP1 still stalls

Boot [REDACTED_UUID]. The compute-only baseline verified all 43,520 sums. SE1 SA0 paired mask 0x3 completed the empty shader at fence 11. Paired mask 0xc reached 12 of 13 with SPI_BUSY on SE1 and no HQD or VM error. No scalar report was attempted. The two masks are submitted values. An empty program cannot report placement.

All four sampled arrays reported CC 0xffe00000, USER 0 and zero SPI resource reservation enables for CU0 through CU3. The eight sampled TCP views showed no change on timeout. Pairing alone did not fix the issue. The samples do not establish whether WGP1 was available to the scheduler. Unmap timed out, hardware stop was unconfirmed and the PCI function was detached and disabled. No reload on this boot.

Evidence is in round129-run.log, round129-target-62.log, round129-target-64.log and round129-stop.log.

## Round 130 plan

Reuse the same module. Run 24 additional batches of the baseline on the working selections, with 96 dispatches and 1,044,480 checked sums expected. Check each batch and fence continuity before proceeding. Recheck SE1 paired WGP0, then request SE1 SA0 WGP2 mask 0x30 with an empty wave. If that completes, require valid arithmetic and WGP2 IDs on SE1 then SE0. A failure at WGP2 cannot establish the state of WGP3 or WGP4. Stop on first failure.
