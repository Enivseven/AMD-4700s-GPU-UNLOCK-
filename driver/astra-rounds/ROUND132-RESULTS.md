# Round 132 hardware run

Boot [REDACTED_UUID]. After framebuffer verification, the new module completed the 43,520-element baseline. Mode 913 changed PG_CNTL from 0x800000 to 0x800008, changed SPI static and always-on masks to 0x1f on all four views and read back LB 0x1f and MAX 20. The safe-mode helper reported safe=0 and command 0. The sequence worked without confirmed safe-mode entry. Dynamic status and static status both read all ones before and after the change. They cannot establish actual power state here.

14 individual requests returned 609,280 checked sums across 14 raw locations. Both engines passed raw codes 0, 1, 2, 8, 9, 24 and 25. The final target 15 requested bit 20 on SE0. Fence 123 completed and all 512 lanes returned correct sums and intact guards. However, 480 failed placement checks. Both SEs reported raw bitmaps 0x03070007, including previously unseen SA1 codes 16, 17 and 18. The driver stopped the run. Both queues stopped cleanly, VM released, unmap and stop returned 0. No parallel test ran.

This suggests a selection outside the implemented mask can distribute work broadly. The earlier single-wave placement table is unreliable for such requests. Round 133 changes the MQD and dispatch masks to cover bits 0 through 19 per SE and checks a specific raw location for each even bit. This is a hardware hypothesis for 13fd only. Warm replay of 913 allows the same previously validated PG and SPI values. Independent wake-policy comparisons still require cold starts.

The temperature trace contains CPU Tctl and the discrete card only. Neither measures the 4700S VRMs. No electrical safe limit can be inferred from these numbers.
