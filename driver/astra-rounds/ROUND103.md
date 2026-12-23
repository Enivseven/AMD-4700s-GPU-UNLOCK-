# Round 102 hardware result and Round 103 store control

[Round 102 capture](round102-run.log) on boot [REDACTED_UUID] at 245.663–246.190 seconds. One shader upload, distinct output addresses 0xb2a000, 0xb4b000 and 0xb6c000. The first two jobs completed on SE0 and SE1 SA0 WGP0 SIMD0 in seven polls each. The midpoint fence completed in six. Job three returned no output or fence at pointer 0x600. SE0 status 0x0a000016 and SE1 status 0x6 matched rounds 100 and 101. Neither queue stopped cleanly. Deferred cleanup ran. No further attempts on this boot.

This weakens the repeated upload, translation flush and output reuse hypotheses. The number of functional CUs remains unknown beyond the two confirmed execution locations.

## Round 103

[Driver patch](round103.patch) retains the four regions. Job three selects a second entry 1024 bytes into the same code page. [LLVM disassembly](round103-asm.txt) and [mock tests](round103-tests.txt) verify that two s_nop instructions replace the global store and the rest of the fourteen code words match. Job four uses the original shader only after all previous checks pass.

- For job three, valid=0/32 is expected. Require 32 untouched words, unchanged guards, a clean queue check and fence 0xa300cb01. No placement ID can be recovered for this job.
- A timeout without the store shows that a store in the third shader is unnecessary for the stall. Earlier stores, launch, instruction fetch and wave completion remain candidates.
- If three passes and four stalls, compare a sequence of no-store jobs with a late first store. The different code address is also a variable.
- If all four pass, check clean teardown and repeat before attributing the result to the store. A failed queue shutdown requires a cold power cycle.
