# Round 84 and the Round 85 PFP fix

Boot `[REDACTED_UUID]`. [Kernel extract](round84-check.txt) and [full capture](round84-run.log).

PFP, CE and ME returned 0x22 after 19, 18 and 17 polls. RB and HQD active bits cleared and returned to 1. RB, HQD and CE all showed WPTR 0x100 and RPTR 0. Scratch stayed 0xcafedead, the ring timed out and CP idle remained unconfirmed. The test left TCC unchanged and skipped APU reset. The unbound module was removed. Use a fresh cold boot for Round 85.

## Loader defect

The TCC helper confirms PRIME and returns success to the PFP loader. The loader immediately returned that success to its caller, skipping the normal PFP jump table and version writes. This establishes a skipped upload in this invocation. Prior hardware contents are unknown. CE and ME have separate upload paths.

[Round 85 patch](round85.patch) keeps the same ring profile, calls exactly one PRIME path, propagates errors and continues through the normal upload on success. [Mock test results](round85-tests.txt) use the installed Cyan Skillfish2 PFP image. The old path issued zero writes, the fix issued address zero, 128 data writes and version 0x94. The jt85 log counts data words only and cannot verify hardware retention.

## Next run

- Missing jt85 marker or unexpected size, version or halt state means check the loader and build identity first.
- With jt85 present, check ring77 after-first for scratch completion and RPTR motion. If both succeed, check fence results before moving to compute validation.
- If RPTR advances without scratch completion, inspect packet execution and scratch visibility. If RPTR remains zero, compare CP program counters, queue fetch counters and VM faults with Round 84.
- An unconfirmed halt rules out another submission this boot.
