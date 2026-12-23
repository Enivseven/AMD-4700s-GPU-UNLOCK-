# Four serial shader completions on engine 0

[Round 105 log](round105-run.log), boot [REDACTED_UUID]. Same 1/0 engine mask as [Round 104](ROUND104.md), with all SIMD IDs allowed within SE0 SA0 WGP0. All four jobs passed with 32/32 words each, unchanged guards, seven polls per fence and alternating SIMD0/2/0/2. Midpoint fence passed. KCQ unmap verified, KIQ stopped, CPC idle and TCC restored. The -125 probe result is a deliberate diagnostic stop. No production driver bound.

The 0x1 mask permits at least two observed SIMD IDs. Individual CU affinity remains unproven. Gating register values remained unchanged at every sample. Reusing the same WGP and the same SIMD IDs worked without new power or clock changes. The failing dual-engine configuration used 3/3, so both engine selection and mask width need separate controls.
