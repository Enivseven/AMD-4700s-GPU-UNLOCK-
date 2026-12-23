# Round 75 · PFP instruction cache primed on the 4700S

[Hardware log](round75-run.log) · [Verification](round75-check.txt) · [Patch against Round 74](round75.patch) · [Build](round75-build.log) · [Simulated tests](round75-tests.txt) · [Before](round75-source.txt) · [After](round75-state.txt) · [Cleanup](round75-cleanup.txt)

One warm run on boot afdcb1f3 produced `op=0x22 primed=1 waited=19`. In gc_10_1_0_sh_mask.h the ICACHE_PRIMED mask is 0x20. The PFP address 0xa66000 was inside the GART. The halted diagnostic intentionally returned −ECANCELED (−125) after success. No CP unhalt, ring submission or shader execution was attempted.

| Measurement | Round 74 | Round 75 |
|---|---|---|
| PFP op | 0x2 after 50,000 polls | 0x22 after 19 polls |
| CPG TCIU read sends | 4 | 256 |
| STATUS3 after PRIME | 0xc000 | 0 |
| EA and GUS link busy after PRIME | 0 / 0 | 0 / 0 |
| TCC hardware word at PRIME | 0xffffff00 | 0xff00 |

Round 74 link state survived the warm reload and GRBM reset. The driver reapplied the memory profile and checked 54 unindexed writes plus 21 per GCEA view across 16 views. The local DF read confirmed base 0x1f, limit 0x47000 and hole source 0x80000001. GC and MMEA0 used hole control 0x8001 and bank 0x23cf. All 16 UMC rows were mirrored to MMEA0. GC offset 1 was zero. The MM-side settings persisted after probe. GUS enable was the last profile write. Runtime PM was off and the GFXOFF feature bit was masked.

TCC readback was 0xff00 immediately, after delay and after PRIME. All 16 eligible slots were enabled and the user mask was zero. The driver restored 0xffffff00 and confirmed it again after delay. No MODE1 occurred. The unbound test module was removed. No firmware change or permanent installation.

Idle CPG TCIU was zero. GL2CC busy rose from zero at idle to 11,865 of 21,497 PRIME cycles and was clear at the final snapshot. CHC pending was zero at the end. GCVM protection fault stayed zero, all 64 EA error snapshots were 0x300, and the five GUS credit words were unchanged at sample boundaries. These are status samples, not a count of transient errors. UTCL2_BUSY remained set through successful PRIME, so that bit alone cannot diagnose a wedged walker.

All 16 GL2C views passed selector tag and cycle checks. The Navi10 selectors 0x03, 0x23, 0x51 and 0x7c counted zero requests, misses, memory reads and returns in both windows, including slices 0 and 2. Zero counts alone cannot establish that the fetch stalled. The precise route remains unresolved.

The combined run cannot separate TCC, normalization, bank and MM decoder effects. Cold-start reproducibility remains open. Next test should preserve the configuration through CP unhalt and verify a graphics ring fence before testing compute.
