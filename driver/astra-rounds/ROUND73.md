# Round 73 · EA busy clears, link busy remains

[Round 72 comparison](ROUND72.md) · [Patch against Round 68](round73.patch) · [Build](round73-build.log) · [Simulated tests](round73-tests.txt) · [Live log](round73-run.log) · [Comparison](round73-check.txt) · [After unload](round73-post.txt)

One approved trial ran on boot afdcb1f3. The MMHUB base was already 0x460 after the previous test. The driver verified the Round 72 state twice after golden programming, then issued one write of 1 at absolute dword 0x277b (GC 0x151b). Before that write GRBM_STATUS2 was 0x118008. The first, delayed and final readbacks were all 1 with status 0x108008. The difference is EA_BUSY bit 16. EA_LINK_BUSY bit 20 remained set. The requested delay intervals are not measured wall-clock timings.

All 64 indexed reads across four phases showed 1. Their views may alias. Compared with Round 72, status2 changed by exactly 0x10000 in every phase. This establishes that the register affects EA state. No specific undocumented field name or link-ready polarity is established.

Both runs recorded four CPG TCIU requests and ended PRIME with op 2 after 50,000 iterations. Round 73 returned −110 at PRIME and skipped CP unhalt. Normal cleanup logged a PSP Mode 1 reset request. The idle test module was removed after capture. No attempt was made to write the bit back while requests might still be outstanding. Its state after cleanup is unknown. The NVIDIA display remained bound. No permanent driver installation or firmware edit occurred.

GCEA_MISC was 0x0de03ff0 versus BC 0x0de8bff0. The XOR 0x88000 spans LINKMGR_DYNAMIC_MODE and LINKMGR_RECONNECT_DELAY. Both fields decode as 0 locally versus 1 on BC under the GC10.1.0 header. The reference ATOM command programs MISC before 0x277b. This remains a separate hypothesis. No additional write was tested.
