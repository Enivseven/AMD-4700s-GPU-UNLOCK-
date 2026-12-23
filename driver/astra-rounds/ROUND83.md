# Round 83 · Three write pointers moved together, no read pointer advanced

[Earlier probe](round83-before.log) · [Hardware capture](round83-run.log) · [45-field comparison](round83-diff.txt) · [Cleanup](round83-cleanup.txt)

On boot 7af33b43 the earlier driver tried to unhalt CP with RB0 base 0x6490 and requested MODE1. Round 83 used the same direct write-pointer profile as Round 82. PRIME completed in 19, 17 and 18 polls for PFP, CE and ME. The scratch packet timed out. No clear state, fence or CU test ran.

All 45 sampled fields were identical before ring setup, after setup while halted, and before the first scratch command. Only four changed afterward.

| Register | Before | After |
|---|---|---|
| CP_RB0_WPTR | 0 | 0x100 |
| CP_GFX_HQD_WPTR | 0 | 0x100 |
| CP_GFX_HQD_CE_WPTR | 0 | 0x100 |
| CP_GFX_HQD_HQ_STATUS0 | 0x40000000 | 0 |

Bit 30 is QUEUE_IDLE in the GC10.1 mask header. Both selectors were zero and all three views reported base 0x6490, control 0x80a and zero read pointers. Both consumed pointers stayed zero. The views can alias. This shows the queue noticed work but does not establish a fetch. No VM fault appeared. The measured ring-fetch event stayed zero through 107,848,535 cycles.

CP did not reach idle after the halt request. TCC was left unchanged and MODE1 was skipped. The module was removed after verifying unbind and zero references. Cold boot before another live trial.

## Round 84 · Test the previously active ring

[Patch](round84.patch) · [Build](round84-build.log) · [Mock tests](round84-tests.txt)

RB_ACTIVE and GFX_HQD_ACTIVE were already 1 before this driver's ring setup, with the same base as the earlier probe. The GC10.1 default is zero. In Round 83 gfx_v10_0.c:8799 only writes 1 after setting up the ring. An activation transition may matter, although the header does not establish that it is required.

The opt-in test checks that CP is halted and idle, the selected queue is idle and unmapped, all sampled pointers are empty, and no fault or dequeue is pending. It clears the legacy active bit once if set, verifies both active views go to zero, then lets the normal driver initialize and activate the ring. It verifies both views before unhalt. A failed guard or readback ends the test. No MAPPED or threshold writes are added.
