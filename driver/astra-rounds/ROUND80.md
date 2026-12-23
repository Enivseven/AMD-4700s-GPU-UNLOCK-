# Round 80 · Ring fetch activity stayed at zero

[Live log](round80-run.log) · [Key lines](round80-check.txt) · [Earlier probe](round80-before.log) · [Driver patch](round80.patch) · [Cleanup](round80-cleanup.txt)

Boot 3774e178 had a prior module probe and MODE1 request. The Round 80 module and patch passed checksum verification after reboot. The diagnostic ran once. PFP, CE and ME returned 0x22 in 19, 17 and 18 polls respectively. CP unhalted and RB0 was active with the correct 0x649000 base. The first scratch test timed out. WPTR reached 0x100, RPTR stayed zero, scratch retained 0xcafedead and no VM fault appeared. No fence or shader execution was tested.

All four controls counted 1,071,951. The scratch window recorded 107,164,525 cycles and zero CPF ring fetch busy, CSF waiting on MIU, and PFP waiting for ROQ data. Late windows showed no sustained stalls on the sampled events. The final window counted 1,073,728 dynamic and register clock valid cycles out of 1,073,728. These controls demonstrate working counters and clocks but cannot validate every event on this die.

CPF status gained CSF_BUSY and CPF_GFX_BUSY. CP_CSF_STAT and CP_ROQ_RB_STAT stayed zero. CP_ROQ_AVAIL 0x02000080 decodes to 128 ring and 512 IB1 units (gc_10_1_0_sh_mask.h lines 6741–6742). CP_ROQ_THRESHOLDS read zero versus the generic 0x3010 reset value (gc_10_1_0_default.h line 1103). This does not establish a zero capacity. Read the separate ROQ1–3 thresholds before considering a change.

The CP halt request did not reach idle. TCC was left unchanged, MODE1 skipped and the unbound module removed. Use a fresh boot for further live testing.

## Round 81 · Legacy ring configuration

[Patch](round81.patch) · [Build](round81-build.log) · [Simulated tests](round81-tests.txt)

In Round 80 amdgpu_drv.c:223 defaults async_gfx_ring to 1. The 13fd-specific branch in gfx_v10_0_cp_resume calls the legacy resume path unconditionally. gfx_v10_0_cp_gfx_set_doorbell at gfx_v10_0.c:8611 only programs the enable and offset with async_gfx_ring disabled. CP_RB_STATUS was zero on both snapshots. WPTR visibility means missed delivery alone is not established.

The next trial sets async_gfx_ring=0 and prime_rb_mode=1 with the Round 80 profile. It checks the legacy doorbell index and enable before unhalt, then logs queue and threshold state. This setting also affects graphics queue allocation. Mode 2 is a separate comparison using the driver's existing direct MMIO WPTR path with the doorbell disabled. The driver restores the software flag after the halt attempt. No threshold writes are included.
