# Rounds 115–116 · Native AMDGPU compute submission

The [Round 115 capture](round115-run.log) shows the built-in AMDGPU indirect buffer test advancing the compute queue fence from 0 to 1. [Round 116](round116-check.txt) repeated that test and submitted the four vector additions through amdgpu_ib_schedule on queue 1.0.0. Each job waited on its Linux DMA fence with a 500 ms timeout. All returned successful status and the expected sequence.

| Dispatch | Correct sums | Completed fence |
|---|---:|---:|
| 1 | 512 | 2 |
| 2 | 2,048 | 3 |
| 3 | 8,192 | 4 |
| 4 | 32,768 | 5 |

All 43,520 sums matched. No guard changed. [Placement](round116-coverage.txt) shows WGP0 on SA0 of each shader engine, SIMD0 and SIMD2. Individual CU health and the other 18 WGPs remain unverified by this run. The separate interrupt test verified the handler and writeback. Fence completion alone does not identify which notification woke each wait.

The interrupt mask returned to zero, KCQ unmapped, KIQ stopped with active and CPC zero, and TCC returned to 0xffffff00. Probe deliberately returned -ECANCELED (-125). The device remains unbound. These are kernel-owned VMID0 submissions. The next step is to validate the scheduler submission path with a bounded kernel job and explicit teardown before attempting persistent binding or user queues.

[Full log](round116-run.log) · [Combined patch from R113](round113-to-116.patch) · [Tests](round116-tests.txt). Applying the combined patch to R113 reproduced the compiled source byte for byte. Build ID bda36c58f2428590c105f4a6a8adb1012927a08f on kernel 6.19.10-300.fc44.x86_64.
