# Round 114 · Compute completion interrupt

[Hardware capture](round114-run.log), boot [REDACTED_UUID]. Four VMID0 vector-add dispatches returned 43,520/43,520 correct sums. A separate interrupt-requesting RELEASE_MEM on queue 1.0.0 wrote 0x1140cafe. The matching gfx_v10_0_eop_irq path completed the wait. The pipe interrupt register transitioned 0 → 0x04000000 → 0 with a balanced interrupt reference. KCQ unmap verified, KIQ stopped, TCC restored and the diagnostic stopped at -125.

[Patch](round114.patch) and [mock tests](round114-tests.txt). This verifies notification delivery to the kernel handler. The vector jobs themselves still use a polled writeback. Normal fence hardware initialization runs after IP initialization in amdgpu_device.c, so this test takes a temporary reference only for the target queue.
