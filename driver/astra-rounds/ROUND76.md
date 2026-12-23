# Round 76 · CP unhalted, graphics ring stalled

[Patch against Round 75](round76.patch) · [Hardware log](round76-run.log) · [Build](round76-build.log) · [Tests](round76-tests.txt) · [Cleanup](round76-cleanup.txt)

On boot afdcb1f3 the driver held TCC at 0xff00 through CP startup. PFP PRIME repeated at 0x22 after 19 polls with 256 CPG TCIU read sends. GART checks passed for 65 pages each of PFP, ME and CE firmware and two graphics ring pages. CP_ME_CNTL went to zero and CP_STAT reached zero after one poll. PFP and ME instruction pointers both read 2.

The normal driver emitted the clear-state stream followed by the scratch test. Both the software and hardware write pointer were 0x500, with the read pointer still zero. Scratch remained at the CPU sentinel 0xcafedead. The GPU did not produce 0xdeadbeef before timeout. The release-memory writeback test was gated on scratch success and never issued. No CU test ran.

GC10.1 CP_STAT 0x84008000 has CP_BUSY, CE_BUSY and PFP_BUSY set. CP_CPF_STATUS 0x94000003 includes POST_WPTR_GFX_BUSY, CSF_BUSY, CPF_GFX_BUSY and CPF_BUSY. The TCIU and UTCL2IU busy bits in that word were clear at the snapshot. GCVM protection fault was zero. Both link-busy flags stayed clear. The power-profile callback also reported unsupported operation (−95). Its impact is unknown.

After the ring timeout (−110), the halt bits read back as 0x15000000 but CP_STAT stayed busy for 100,000 polls. The diagnostic returned −5 and left TCC unchanged at its last observed value of 0xff00. MODE1 was skipped. The module was unbound with zero references and removed. Device idle was unconfirmed. Use a fresh cold boot before further live testing.

## Round 77 · Prepared first-packet test

[Patch against Round 76](round77.patch) · [Build](round77-build.log) · [Checks](round77-tests.txt)

The optional prime_scratch_first test requires the Round 76 profile. It verifies empty pointers and TCC state after CP unhalt, then submits a single scratch test before allocating the normal clear-state stream. Snapshots include PFP, ME and CE program counters and IC operation words. A failure stops the sequence before clear state. A pass continues through clear state, another scratch test and the writeback fence.

- First scratch times out with RPTR zero. Examine the initial ring fetch, the CP front end and CE readiness.
- First scratch passes and second fails. Isolate the clear-state stream and CE partition setup.
- Both pass and the fence fails. Investigate release-memory execution and writeback visibility.
- Fence returns the expected value. Graphics command execution and memory writeback are demonstrated. Shader execution still needs its own test.
