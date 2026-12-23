# Round 100 queue control and Round 101 dispatch masks

[Hardware capture](round100-run.log) on boot [REDACTED_UUID] at 198.043–198.566 seconds. The first two 32-lane launches completed on SE0 and SE1 respectively, both SA0 WGP0 SIMD0. The independent midpoint RELEASE_MEM returned 0xa0f0cafe in six polls with both pointers at 0x500. The third launch timed out at 0x600 with all 32 words untouched, no VM/HQD fault, and an unchanged fence sentinel. KCQ unmap failed, KIQ remained active and deferred cleanup ran. Stop on this boot.

The queue can advance past 0x500. The stall follows the third shader dispatch. No hardware ID was returned for that dispatch.

| GC10.1 status | After jobs 1 and 2 | After timeout | Newly asserted fields |
|---|---|---|---|
| CP_CPC_STATUS | 0 | 0x80000001 | CPC_BUSY and MEC1_BUSY |
| GRBM_STATUS | 0xa0003028 | 0xa0407028 | SPI_BUSY and TA_BUSY |
| GRBM_STATUS_SE0 | 0x6 | 0x0a000016 | SPI_BUSY, TA_BUSY and TCP_BUSY |
| GRBM_STATUS_SE1 | 0x6 | 0x6 | None |
| SPI_CSQ_WF_ACTIVE_STATUS | 0 | 0 | None |

Fields from gc_10_1_0_sh_mask.h. This is a snapshot of engine 0 activity. It cannot identify a dead CU or establish where a wave stalled.

## Round 101

[Patch](round101.patch) retains the descriptor masks and midpoint control and adds a compute SET_SH_REG packet before each DISPATCH_DIRECT. The adjacent COMPUTE_STATIC_THREAD_MGMT_SE0/1 register offsets are 0x1bb6 and 0x1bb7 in GC segment 0. The packet offset is 0x1260 + 0x1bb6 - 0x2c00 = 0x216. Both values are 3. This requests SA0 CU0/1 on both engines in the dispatch context. The mask readback line verifies only descriptor memory. Hardware IDs provide the placement evidence.

[Mock tests](round101-tests.txt) check the packet, both masks, fence order and error paths. A pass requires four correct output sets, matching fences, clean unmap and idle KIQ. If the third job still fails, isolate repeated buffer preparation by initializing immutable shader code and translations once and using fresh output slots. If a new queue error appears, remove the extra packet and review register access and indexing. Stop on an unconfirmed shutdown.
