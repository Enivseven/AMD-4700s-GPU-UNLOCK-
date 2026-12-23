# Round 74 · Both link-busy bits clear, PFP PRIME times out

[Patch against Round 73](round74.patch) · [Hardware log](round74-run.log) · [Build](round74-build.log) · [Tests](round74-tests.txt) · [Source reads](round74-source.txt) · [Post-probe reads](round74-state.txt) · [Cleanup](round74-cleanup.txt)

One warm test on boot afdcb1f3 used the requested memory-path list, identity layout, runpm=0 and ppfeaturemask=0xfff73fff. The driver masked GFXOFF. Firmware power behavior was not independently measured. GRBM reset 0x2f0005 preceded programming. EA 0x277b and credits were already 1 and 0x3f3f3f4f before reset and survived it. No second reset tested retention of the newly written fields.

All 34 unindexed readbacks matched. The driver verified bank 0x3cf and all 16 UMC rows in each of 16 indexed views. Views may alias. SLOT1 and lower TOM2 changed from 0x70000000/0x70000001 to live 0x80000000/0x80000001. Both hubs used FB and local bounds 0x460–0x46f and system bounds 0x11800–0x11bff. All 64 indexed EA samples retained MISC, burst, 0x277b and credits.

| Phase | STATUS2 | STATUS3 | EA / GUS link busy |
|---|---|---|---|
| After reset and before EA | 0x108008 | 0x30000000 | 1 / 1 |
| After EA | 0x8008 | 0x30000000 | 0 / 1 |
| After GUS | 0x8008 | 0 | 0 / 0 |
| Before PRIME | 0x10008008 | 0 | 0 / 0 |
| After PRIME | 0x50008008 | 0xc000 | 0 / 0 |

GUS enable was last. The five 0xcc45–49 words changed from zero to 0x20204000, 0x2a000010, 0x20200000, 0x2b000010, 0x4040 and were unchanged at the post-PRIME sample. This does not establish a completed fabric transfer. GC10.1 masks identify persistent UTCL2_BUSY, new CPG_BUSY and new CH_BUSY and GL2CC_BUSY. Four CPG TCIU sends, zero CPG GUS sends, zero sampled GL2A destinations 0–3. IC op 2, primed 0, 50000 polls, probe −110 before CP unhalt. No shader execution test was possible.

The listed sequence differs from the [ROM disassembly](round55-atom.tsv). At 0xa854–0xa878 and 0xa94e–0xa954 the ROM has address normalization operations. All four sampled GC normalization words were zero. Round 25 previously derived local base 0x1f, limit 0x47000 and hole 0x8001. At 0xa8c9–0xa8d5 the ROM also populates the MM-side decoder. At 0xa8fc–0xa90d it masks both bank words. The requested live mirror retained 0x3cf versus BC 0x23cf. Prioritize a matched local range comparison with both links clear, then isolate bank configuration. Check the TCC mask separately since the driver still reports 0xffffff. No MM-side decoder edits were made.

The failed-probe reset guard fired. No MODE1 appeared. All three passive GC reads after unbind returned all ones despite readable MMHUB, so collect future diagnostics before teardown. The idle experimental module was removed. No installation or firmware change.
