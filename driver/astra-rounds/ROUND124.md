# Round 124 · Multi-WGP survey

Boot [REDACTED_UUID]. The [baseline](round124-run.log) verified 43,520 sums in VMID 7 with the wide queue mask. SA0 WGP0 on each engine returned SIMD0 and SIMD2. No individual CU count is established.

[Target 41](round124-target-41.log) was the first post-probe submission. It selected 0x01550155 on each engine, permitting one bit per WGP position. Sequence 10 completed, 11 timed out. The pre-cancellation sample saw 32,768 sentinel IDs and zero matched sums. Incomplete GPU writes can be invisible to the CPU, so this cannot establish that every selected WGP failed. Both SEs reported 0x08000006 (SPI busy, CB and DB clean), with zero sampled active waves, zero queue error and zero fault. No new WGP was confirmed. This reproduces a stall without three prior post-probe batches. The fullscreen power profile warning also occurred on successful baselines.

The in-driver load-balancing and static gating masks were 0xffff in all four banks. Later [passive reads](round124-passive.log) returned implausible all-ones values for many known registers and are excluded. [Unbind](round124-stop.log) reported both queues active despite the halt request. The device was detached and disabled. No reload on this boot.

## Round 125

[Patch](round125.patch) keeps the original shader and adds a second entry at 0x40000400 containing s_endpgm. It dispatches one 32-lane workgroup without shader data loads or stores. Target 42 is the known bit 0 control. Target 43 changes only the selection to bit 1 of SE0 SA0. Target 44 selects bit 2. Run the control first and stop after any failure. A successful fence with untouched output is evidence of command completion only. Use the corresponding vector target for placement and arithmetic checks. The patch also samples RLC masks and banked SPI active state. [Checker tests](round125-tests.txt) distinguish synthetic fixtures from hardware results.
