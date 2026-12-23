# Round 81 · Legacy doorbell hit confirmed, first ring command timed out

[Earlier probe](round81-before.log) · [Hardware log](round81-run.log) · [Key lines](round81-check.txt) · [Patch](round81.patch) · [Cleanup](round81-cleanup.txt)

Boot d3845945 had a previous driver probe and MODE1 request. The verified Round 81 module ran once with async_gfx_ring=0 and prime_rb_mode=1. The driver created one graphics ring. PFP, CE and ME returned 0x22 in 19, 18 and 16 polls. The CP unhalted immediately.

CP_RB_DOORBELL_CONTROL changed from 0x40000458 to 0xc0000458. GC10.1 DOORBELL_HIT is bit 31, DOORBELL_EN bit 30 and DOORBELL_OFFSET bits 27:2. The decoded index 0x116 matched the ring and BIF_DROP remained clear. CP_RB_STATUS stayed zero even with a confirmed hit. The graphics queue showed ACTIVE=1 and MAPPED=0 throughout. The header defines the latter bit without stating whether the legacy path requires it. ROQ1–3 thresholds matched the GC10.1 defaults.

The first scratch command left WPTR at 0x100, RPTR at zero and scratch at 0xcafedead. No observed VM fault. CSF ring fetch, MIU wait and PFP waiting for ROQ data were zero over 108,094,137 cycles. CPF clock controls matched 1,071,840 cycles in the last sample. Neither clear state nor the fence was submitted. No shader ran.

CP did not reach idle after halt. The test left the TCC mask unchanged and skipped MODE1. Probe ended with −5 following scratch timeout −110. The unbound module was removed. Use another cold boot before further live testing.

## Round 82 · Prepared direct WPTR comparison

Use the identical verified module with prime_rb_mode=2 and async_gfx_ring=0. The guarded runner rejects the previous boot. Only the submission path changes. Verify doorbell enable clear, check hardware WPTR and compare RPTR, scratch and fetch activity. If unchanged, deprioritize doorbell delivery and inspect queue selection, mapping and fetch eligibility. Do not infer a required MAPPED write from the status bit alone.
