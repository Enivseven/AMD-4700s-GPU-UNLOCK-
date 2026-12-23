# Round 101 hardware result and Round 102 memory preparation

[Round 101 capture](round101-run.log) on boot [REDACTED_UUID] at 184.084–184.600 seconds. Explicit queue and shader masks requested the first CU pair on SA0. Both engines again produced 32 correct results on WGP0 SIMD0 with distinct completion fences in seven polls. The midpoint fence completed in four polls. The third launch left all 32 words unchanged at pointer 0x600. SE0 status 0x0a000016 and SE1 status 0x6 reproduced Round 100. No VM or queue fault was logged. Both queues remained active, KCQ unmap failed and deferred cleanup ran. Stop on this boot.

The mask change gave no measurable improvement. Two distinct CUs have demonstrated shader execution. No hardware ID identifies the failed wave.

## Round 102

[Driver patch](round102.patch) keeps the shader, masks, serial job order and midpoint control. Initialize the code page and four output areas up front. Each has 32768 words plus a guard page, spaced 0x21000 bytes apart with 4 KiB pages. Perform the shader helper's HDP and TLB preparation once. Verify the destination sentinel before each submission. Only the fence slot is reset between jobs within the diagnostic data buffers.

[Mock tests](round102-tests.txt) check all four addresses, one preparation, premature writes, queue failures and cleanup. This experiment groups several changes. A pass would justify isolating the effects of buffer reuse, repeated preparation and allocation placement. It would not identify one cause by itself. A repeat stall at job three would weaken that family of explanations. If a new address fails earlier, compare actual placement and guard results. Stop on failed queue shutdown.
