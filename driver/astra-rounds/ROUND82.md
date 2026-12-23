# Round 82 · Direct WPTR reproduced the doorbell stall

[Earlier probe](round82-before.log) · [Hardware capture](round82-run.log) · [Key lines](round82-check.txt) · [Cleanup](round82-cleanup.txt)

Boot dcdc55cf had a prior probe and MODE1 request. The identical Round 81 module ran once with async_gfx_ring=0 and prime_rb_mode=2. All three caches primed and the command processor unhalted.

| Observation | Round 81 doorbell | Round 82 direct MMIO |
|---|---|---|
| Doorbell control after scratch | 0xc0000458 | 0x458 |
| Hardware WPTR / RPTR | 0x100 / 0 | 0x100 / 0 |
| Scratch | 0xcafedead | 0xcafedead |
| CP_STAT / CPF_STATUS | 0x84008000 / 0x94000003 | 0x84008000 / 0x94000003 |
| Queue active / mapped | 1 / 0 | 1 / 0 |
| CSF ring fetch busy | 0 | 0 |
| VM fault | 0 | 0 |

The direct path ran for 107,457,850 measured cycles. The unchanged timeout with doorbell enable and hit both clear makes doorbell delivery an unlikely explanation. No clear-state stream, fence or shader ran. The command processor failed to report idle after the halt request. TCC was left unchanged and MODE1 was skipped. The idle driver module was removed after verifying unbind and zero references. Use a fresh boot for further live tests.

## Round 83 · Compare queue state

[Patch against Round 81](round83.patch) · [Build](round83-build.log) · [Checks](round83-tests.txt)

The optional prime_queue_trace setting adds read-only snapshots to the Round 82 profile. It samples 45 registers before ring setup, while halted after setup, before scratch and after scratch. It leaves the queue selectors untouched. The full driver still performs the existing initialization and test writes.

Compare GRBM_GFX_CNTL and CP_GFX_QUEUE_INDEX first. Where selection is comparable, check whether legacy RB0 base, control and WPTR appear in the graphics hardware queue descriptor (HQD) and constant-engine view. Check consumed pointers, dequeue and preemption state and interrupt flags. If only legacy WPTR advances, investigate legacy-to-queue routing. If both advance, examine fetch eligibility and the command stream. The separate MAPPED bit has no demonstrated required value on this legacy path.
