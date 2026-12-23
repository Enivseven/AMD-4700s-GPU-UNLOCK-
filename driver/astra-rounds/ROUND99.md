# Two confirmed execution locations on the 4700S

[Round 98 log](round98-run.log) on boot [REDACTED_UUID] at 173.855–174.368 seconds. The diagnostic queue mask was 0x30003 per engine. All guard words stayed unchanged. [Decoded IDs](round98-coverage.txt) are derived from shader output, so a failed submission with no stores has no known destination.

| Trial | Observed location | Correct lanes | Fence | Read/write pointer |
|---|---|---:|---|---|
| 1 | SE0 SA0 WGP0 SIMD0 | 32/32 | 0x9800caff in 7 polls | 0x300 |
| 2 | SE1 SA0 WGP0 SIMD0 | 32/32 | 0x9800cb00 in 7 polls | 0x400 |
| 3 | Unknown | 0/32 | Sentinel 0x67ff34fe after 100000 polls | 0x500 |
| 4 | Skipped after timeout | — | — | — |

Two distinct engines executed the same hardware-ID shader to completion. This proves execution on at least two CUs. It leaves the total working count open. No VM or queue fault was reported. Both queues remained active, KCQ unmap failed, and deferred cleanup ran. Stop on this boot.

## Round 99

[Patch](round99.patch) keeps four separately fenced dispatches. Only the diagnostic KCQ requests 0x3 per SE, restricting placement to the first pair on SA0. Record outputs outside that request separately. [Mock tests](round99-tests.txt) check both engines, reject SA1 and WGP1 results and verify that a stale fence stops the sequence.

- Four passes with clean teardown make this mask a candidate for repeatable compute. Compare a longer run and then a complementary SA1 mask to test placement dependence.
- Another third-job timeout leaves a submission-order issue plausible. Capture queue state at the second completion and compare a single-engine mask.
- Nonzero outside counts require investigation of actual placement and logical remapping before assigning CU health.
- No new submissions on a boot with unconfirmed queue shutdown.
