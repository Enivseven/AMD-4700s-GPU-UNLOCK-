# Round 127 · Second WGP selection timed out

Boot [REDACTED_UUID]. Baseline 43,520/43,520 correct. Targets 122, 123, 142, 143 repeated the four correct results with IDs 0x200, 0x100, 0x40000, 0x40300. Target 144 requested SE1 SA0 bit 2 (expected WGP1). Fence 18 completed, fence 19 timed out. Both output words remained 0xcafedead. Ignore the decoded location from that sentinel.

SE1 status rose from 0x6 to 0x08000006 (SPI_BUSY). No sampled TCP, UTCL0 or GL1C change across eight indexed views. This does not exclude transient activity or an unsampled instance. No placement was confirmed for target 144. The earlier vector-load timeout on WGP0 is a separate observation. No subsequent submissions. Queue unmap timed out, hardware stop unconfirmed, PCI function unbound.

Round 128 reuses the verified Round 127 module. Target 62 is the empty control on SE1 SA0 bit 0, target 64 requests bit 2 with only s_endpgm. If both finish, test register arithmetic 104 then scalar report 144. Stop on first failure. Failure at 64 makes shader data access unnecessary for the hang. Check scheduling and eligibility next. Passing 64 alone cannot prove placement. Passing 144 with a valid ID would establish arithmetic and indicate order sensitivity.
