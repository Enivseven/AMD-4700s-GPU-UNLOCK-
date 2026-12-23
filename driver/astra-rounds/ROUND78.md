# Round 78 · All three caches prime, first ring command stalls

[Prior probe](round78-before.log) · [Hardware log](round78-run.log) · [Key lines](round78-check.txt) · [Patch](round78.patch) · [Cleanup](round78-cleanup.txt)

Boot a762621c had an earlier probe that timed out on PFP PRIME and requested MODE1. Round 78 ran once with prime_aux_ic=2 after unloading that unbound module. The 16 eligible TCC slots were unmasked. Both ME and CE cache control registers already read 0x10 before the write and read back 0x10 afterward.

| Engine | IC operation after PRIME | Polls |
|---|---|---|
| PFP | 0x22 | 19 |
| CE | 0x22 | 17 |
| ME | 0x22 | 18 |

CP unhalt completed on the first status read. The first scratch test timed out with WPTR 0x100, RPTR 0, scratch 0xcafedead, CP_STAT 0x84008000, CPF 0x94000003 and VM fault zero. All three instruction pointers read 2 before and after submission. All IC operation words remained 0x22. The matching Round 77 failure shows that explicit CE and ME priming is insufficient. Neither the clear-state stream nor the fence was submitted. No shader ran.

CP did not report idle after the halt request. Probe returned −5 after the −110 scratch timeout. TCC was left unchanged, MODE1 skipped and the unbound module removed. Cold boot before another live test.

## Round 79 · First command read requests

[Patch against Round 78](round79.patch) · [Build](round79-build.log) · [Simulated tests](round79-tests.txt)

The optional prime_ring_perf test compares the programmed RB0 base in 256-byte units with the graphics ring GPU address. It uses four navi10_enum.h counters for CPF TCIU (0x17), CPF GUS (0x10), CPG TCIU (0x32) and CPG GUS (0x23). It samples an always-count control, a short idle baseline and the first scratch command through completion or timeout. Windows differ in length. The 256 CPG TCIU sends in Round 78 belong to PFP PRIME only.

- If the control is silent, do not interpret zero requests on that slot.
- If the base mismatches, stop before submission and inspect ring programming and pipe selection.
- If the controls work but all four read events are silent, investigate CPF fetch scheduling and ring activation. Event coverage on this die is uncertain.
- If reads appear but scratch stays unchanged, compare fetch returns, stalls and CPU packet visibility. A request count alone does not establish a completed ring read.
- If scratch passes, check the following clear-state test and release-memory fence separately.
