# Round 133 · All 20 WGP locations verified

Boot [REDACTED_UUID]. Warm reload after the clean Round 132 queue stop. Full wake mode 913 read back successfully. The RLC helper reported safe=0, so safe-mode entry is unconfirmed. This run cannot separate the effects of individual power settings.

Using contiguous per-engine selection bits 0 through 19 in both the queue descriptor and dispatch produces ten distinct raw locations per engine. Even bits 0,2,4,6,8,10,12,14,16,18 selected raw SA × 16 + WGP values 0,1,2,8,9,16,17,18,24,25 respectively on both engines. Low three bits alone collapse distinct locations. The generic GC 10.1 field layout did not predict these observed selections. See round133.patch relative to Round 132 and round133-audit.py for the independent raw ID count.

Each location passed vector addition with 16, 64, 256 and 1,024 groups on its own. 20 × 43,520 = 870,400 correct results. All five ramp widths passed 4, 8, 16 and 32 groups, a further 9,600 sums. The last 32-group dispatch at each width used exactly the requested number of distinct locations. Target 320 trial 4 returned 0x03070307 on each engine, 1,024 valid sums, no errors and fence 209. The tally of 880,000 excludes the probe baseline. All individual tests selected one bit per WGP. This does not certify both CU halves, simultaneous occupancy, sustained full load, or an electrical limit.

Device left bound to the private diagnostic compute queue. Standard DRM render access was not enabled. The old 1,024-group full-die test remains disabled. CPU Tctl briefly reached 103.125 C during the module build with the GPU unbound. The test runner waited for cooling before submissions. No VRM sensor was available. Check CPU cooler seating and fan operation before sustained stress.
