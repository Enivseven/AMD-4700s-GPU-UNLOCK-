# Rounds 95 and 96 · Scaling compute

Boot [REDACTED_UUID]. [Round 94](ROUND94.md) completed one wave32 dispatch with all 32 words correct, no guard writes and fence 0x9400cafe in seven polls.

## Round 95 hardware result

[Kernel log](round95-run.log) at 976.178–976.612 seconds. A new shader wrote each lane index plus 0x47009500 XOR hardware ID. The 1,024-group dispatch returned 3,328 valid words out of 32,768. The four SE/SA masks were each 0x5, consistent with WGP0 SIMD0 and SIMD2 in each array. No guard writes were seen. The 28,520 inconsistent words include untouched sentinel values. This sample cannot establish total working CU count.

RPTR and WPTR both reached 0x300. The fence stayed at 0x6aff3501 after 100,000 polls. No queue or VM fault was reported. KCQ unmap timed out, both queue active bits remained set, and drm_mm_takedown warned during GTT cleanup. No further work on that boot. Cold power cycle required.

## Round 96 prepared, hardware pending

[Patch from 95](round96.patch) and [combined gfx change from 91](round91-to-96.patch) both replayed byte-for-byte. The module built for 6.19.10-300.fc44.x86_64. [Mock tests](round96-tests.txt) covered packet contents and failure handling. On unconfirmed queue shutdown, defer diagnostic buffer and writeback release to graphics software teardown. Hardware safety and warning resolution remain unverified.

Use the guarded capture only on a fresh prepared boot. Keep the shader and buffer size fixed, dispatch four groups, separate untouched words from inconsistent IDs and check the whole unused region.

- Require 128 valid words, no guard changes, fence 0x9600cafe, clean KCQ unmap, inactive KIQ and no teardown warning. A pass permits gradual increases while tracking WGP coverage.
- If the fence arrives with incorrect output, inspect group IDs, output indexing and memory visibility before scaling.
- If output arrives without a fence, compare wave completion and release ordering. If nothing arrives, compare queue and shader state with Round 94.
- If either queue remains active or teardown warns, stop and cold boot. Do not retry on that boot.
