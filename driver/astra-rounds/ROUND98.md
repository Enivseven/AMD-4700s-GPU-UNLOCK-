# Round 97 result and Round 98 serial dispatch

[Round 97 hardware capture](round97-run.log) on boot [REDACTED_UUID] at 200.406–200.924 seconds. The diagnostic queue descriptor read back 0x30003 for both engines. Scratch and the pre-dispatch fence passed. Exactly 32 of 128 results validated, 96 were untouched and the guard remained intact. The only observed ID mask was 0x1 on SE0 SA0. RPTR and WPTR reached 0x300. The fence remained at the sentinel 0x68ff3501. KCQ unmap failed and KIQ stayed active. Deferred cleanup ran with no memory-manager warning in the capture. Stop until a cold boot.

The requested mask made no observed difference to Round 96. This leaves both actual scheduler placement and the health of the missing CUs unresolved. Even a single group has yet to complete with this exact shader. Round 94 used simpler code.

## Round 98

[Patch](round98.patch) keeps the shader, queue mask and buffer size. Each dispatch launches one group of 32 lanes. Verify fresh output, bounds, queue health and a distinct completion fence before reusing the buffer. Stop on first failure. [Mock checks](round98-tests.txt) include a stale second fence and no subsequent submission.

- Four passes show repeatable serial execution. Compare two groups per dispatch with the same shader and mask next.
- If the first dispatch fails, compare the Round 94 shader on the same queue and mask. Check HW_ID access and group ID setup separately.
- If a later submission fails, inspect the last completed hardware IDs, packet pointers and whether subsequent dispatches use different arrays.
- A clean result requires successful unmap and idle KIQ. If queues stay active or kernel teardown warns, stop until a cold power cycle.
