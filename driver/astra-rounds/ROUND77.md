# Round 77 · The first scratch packet stalls before clear state

[Pre-existing boot log](round77-before.log) · [Hardware capture](round77-run.log) · [Key lines](round77-check.txt) · [Driver patch](round77.patch) · [Cleanup](round77-cleanup.txt)

Boot 98f1e70b had an earlier probe that timed out on PRIME and requested MODE1. Round 77 ran once after that driver was unbound. This confirms reproducibility on another boot with prior setup. It does not establish a first-probe cold start.

The combined profile again produced 256 CPG TCIU sends, op 0x22 in 19 polls, TCC 0xff00 and CP unhalt in one poll. The GART check covered all three firmware buffers and both graphics ring pages. The scratch packet and ring padding were the only submission.

| Observation | Before submission | After timeout |
|---|---|---|
| HW WPTR / RPTR | 0 / 0 | 0x100 / 0 |
| CP_STAT | 0 | 0x84008000 |
| CP_CPF_STATUS | 0x90000001 | 0x94000003 |
| PFP / ME / CE instruction pointers | 2 / 2 / 2 | 2 / 2 / 2 |
| PFP / ME / CE IC operation words | 0x22 / 2 / 2 | 0x22 / 2 / 2 |
| VM protection fault | 0 | 0 |

Scratch retained the CPU sentinel 0xcafedead. The clear-state stream, second scratch and writeback fence were never submitted. The same busy pattern as Round 76 occurred without clear state. CPF gained CSF_BUSY and CPF_GFX_BUSY. WPTR visibility does not prove a packet fetch. No shader execution was tested.

The halt bits read back as 0x15000000 but CP_STAT stayed busy. The driver left TCC unchanged and skipped MODE1. Probe returned −5 after the −110 scratch timeout. The unbound module was removed. Use another cold boot before further live testing.

## Round 78 · Test CE and ME separately

[Patch against Round 77](round78.patch) · [Build](round78-build.log) · [Tests](round78-tests.txt)

In Round 77 gfx_v10_0.c lines 8037–8045 and 8124–8132 compute CE and ME IC_BASE_CNTL without writing it. Both reset defaults in gc_10_1_0_default.h lines 5172 and 5176 are 0x10, already the intended field values. Read the actual starting state before drawing a conclusion. In gc_10_1_0_sh_mask.h bit 1 means invalidate complete, bit 4 requests PRIME and bit 5 reports primed on all three engines. No explicit ME or CE PRIME was requested in Round 77, so 0x2 alone does not establish a failed fetch.

The optional prime_aux_ic mode 1 writes and verifies controls. Mode 2 also primes CE and ME sequentially after GART verification while halted, before unhalt. A failed operation stops the test. If both succeed but scratch stalls, instrument CPF ring fetch and TCIU sends during the scratch window. The existing 256 sends measure PFP PRIME only.
