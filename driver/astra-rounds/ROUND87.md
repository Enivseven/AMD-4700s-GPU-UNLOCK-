# Round 87 · All twelve sampled jump-table entries matched

[Earlier probe](round87-before.log) · [Capture](round87-run.log) · [Key lines](round87-check.txt) · [Cleanup](round87-cleanup.txt)

Boot [REDACTED_UUID]. The earlier setup driver requested MODE1. Round 87 ran once. Each of PFP, CE and ME returned the expected four nonzero table entries. All three address registers restored to their original versions (0x94, 0x25 and 0x63). This confirms the sampled contents only. Zero JT_LOADED fields are compatible with readable data.

PFP, CE and ME primed in 19, 17 and 18 polls. Ring and HQD active bits cycled. The first command timed out with scratch 0xcafedead, WPTR 0x100, RPTR zero, PCs 2/2/2 and no reported CP or VM fault. The measured ring-fetch event stayed zero through 108,065,186 cycles. No fence or CU test ran. CP idle was unconfirmed and the unbound module was removed. Use a fresh cold boot for the next trial.

## Round 88 · Test the availability fields

[Patch](round88.patch) · [Mock tests](round88-tests.txt) · [Build](round88-build.log)

The legacy RB0 path builds its control word from zero. The graphics MQD builder reads the current HQD control word before replacing the size fields. In gc_10_1_0_sh_mask.h lines 17598–17599 and 17609–17610, MIN_AVAILSZ and MIN_IB_AVAILSZ occupy bits 21:20 and 23:22. Both encode 2 in gc_10_1_0_default.h line 2377. The generic default is a test candidate. The headers do not define its effect on fetch eligibility for this die.

The opt-in prime_rb_avail test keeps Round 87 settings and changes RB0 control from 0x80a to 0xa0080a while the empty queue is inactive. It checks both RB0 and HQD readback, CP halt and idle, and CP_PWR_CNTL bit 0 before activation.

- If the guard stops, inspect ring88 target, rb, hqd and pwr. No submission should follow a failed guard.
- If scratch completes, check the writeback fence and then compute separately.
- If fetch activity appears without scratch, check pointers and local translation errors.
- If all measurements stay unchanged, deprioritize these fields and compare the graphics pipe startup and scheduler state against a healthy legacy ring.
- If CP idle remains unconfirmed, stop submissions for that boot.
