# Round 132 · RLC wake and bounded vector tests

The separate handoff branch ran on boot [REDACTED_UUID]. The kernel journal subsequently recorded unmap=0 check=0 stop=0, then an older Round 42 probe with -110. The function is unbound. This boot has already seen the complete policy. Start from a fresh boot for an independent measurement.

## Evidence

round132-audit.py checks the supplied run902.log, map20.log and vec-single-wgp.log. All seven submissions after 902 completed. Static PG changed 0x800000 to 0x800008, SPI static changed 0xffff to 0x1f, always-on and LB always-active became 0x1f, maximum became 20. Both dynamic status and request read 0xffffffff on either side. The reference source implements 901 as a dump only in this revision. The earlier failed 901 control is reported in the handoff and needs an independent reproduction.

20 of 20 scalar results matched. Ten had outside=1 and the reference code excluded that flag from error handling. The full vector log verifies 348,160 sums across eight requests. Raw codes below use SA times 16 plus the four-bit WGP_ID within each SE. Each row applies to both engines.

| Requested SA | WGP0 | WGP1 | WGP2 | WGP3 | WGP4 |
|---|---|---|---|---|---|
| 0 | 0 | 1 | 2 | 8 | 9 |
| 1 | 24 | 25 | 0 | 9 | 16 |

There are eight distinct codes per engine. Aliases prevent distinct physical CU counting. The full code is checked against this empirical table independently of the legacy low-three-bit SIMD summary. A new combination stops the run for review. A matching alias does not prove that the expected physical WGP executed.

## Experiment

round132.patch is relative to Round 131. gfx_v10_0.c implements the policy at gfx10_wake132 after probe on the idle diagnostic queue. It preserves the safe-mode helper calls, reports whether the helper entered, checks command completion, restores the exact GRBM index, waits 50 ms and checks all banks. A helper may decline entry when clock-gating capability flags are clear. A safe=0 log does not establish safe-mode entry. Writes are opt-in. The module permits one policy per binding.

| Target | Static PG bit | SPI write |
|---|---|---|
| 910 | unchanged | omitted |
| 911 | set | omitted |
| 912 | unchanged | 0x1f |
| 913 | set | 0x1f |

All four repeat the CC write and set both always-on masks and MAX. Run 913 first, then compare 911, 912 and 910 on separate fresh boots with the same WGP1 vector control. Require verified readbacks before interpreting differences. If both single changes fail and 913 passes, that supports a joint requirement within this recipe. If one passes, it is sufficient with the shared writes. If 910 also passes, revisit the repeated CC write or boot state.

The first runner checks the salted baseline and 913, then requests one bit per WGP on both engines, 43,520 sums per request. Stop on any mismatched arithmetic, guard, location, timeout or queue failure. The independent ramp uses 304, 308, 312, 316 and 320 in order after all individual tests. Each width runs 4, 8, 16 and 32 workgroups. The runner persists the start marker and log before continuing. Target 41 is disabled. Collect the raw placement masks, host stability and thermal evidence between stages. Eligible positions are not simultaneous activity. These tests can bound the tested workload only. Network loss does not prove rail droop.

## Userspace dependency

The diagnostic path returns before drm_dev_register at amdgpu_drv.c:2458–2470. amdgpu_device.c also short-circuits initialization at 3076, 3352 and 5011. Keep the private kernel queue separate until stable masks, scheduler lifetime, normal GPUVM isolation, IRQ teardown and reset behavior have been verified. A render node alone cannot provide functional compute.
