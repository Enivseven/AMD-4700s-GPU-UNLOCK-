# Round 109 · Large compute dispatch passed

[Kernel log](round109-run.log), [decoded placement](round109-coverage.txt), [source delta](round109.patch). Boot [REDACTED_UUID], warm test after Round 108. Queue and command masks were 1/1. Engine 0 and engine 1 each reported SA0 WGP0 SIMD0 and SIMD2 in every dispatch.

| Groups | Valid lanes | Completion polls |
|---:|---:|---:|
| 16 | 512/512 | 7 |
| 64 | 2048/2048 | 7 |
| 256 | 8192/8192 | 9 |
| 1024 | 32768/32768 | 17 |

All 43,520 output words passed validation with unchanged guard regions. The midpoint fence completed in six polls. KCQ unmap verified, KIQ stopped, CPC idle and TCC restored. The deliberate -125 diagnostic stop left the driver unbound. The largest dispatch matches the group count of the Round 95 timeout, with changed masks and buffer preparation. This does not isolate a single cause or confirm every CU.
