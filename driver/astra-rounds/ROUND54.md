# Round 54 · BC-250 ASIC initialization and memory routing

**Correction.** The older archive's display-only interpretation of ASIC_Init is wrong. The terminal table 61 is empty, but slot 22 performs memory and link configuration. The root sets scratch 7 bit 9 only after the calls return. This is a software completion marker. It does not test a PFP fetch or prove successful shader execution.

[Cold 4700S](round54-4700s.txt) · [Running P3 reference](round54-bc250.txt) · [Offline checks](round54-check.txt) · [Verifier](round54-verify.py)

| Register | 4700S post-discovery | BC-250 post-bind |
|---|---|---|
| BIOS scratch 7 | 0 | 0x200 |
| BIOS scratch 11 | 0 | 0x40023 |
| BIOS scratch 12 | 0 | 0x14 |
| BIOS scratch 13 | 0 | 0x8db00301 |

The 4700S remained on boot afdcb1f3 and BC on 16dfe7ac. The sampler uses BAR5 0x130 + 4 × index from the reference FirmwareInfo and the NBIO scratch layout. These are passive observations at different boot stages. The reference's pre-POST inputs were not observed directly.

## Command flow and validation

The archived BC-250 P3 ROM and captured VFCT have byte-identical complete command tables 0, 26, 25, 22, 6, 24 and 61. ROM offsets here are relative to the PCI image. See scripts/disassemble_atom_command.py and logs/bc250-asic-init-disassembly-2026-12-04.txt under the research root. Root +0xa533 checks parameter bit 26, +0xa53a tests scratch 7, +0xa545 through +0xa54d call 26/25/22/24/61 and +0xa54f ORs in 0x200. Slot 22 calls 6 for memory size and uses board-specific framebuffer constants at +0xa688 onward. The reference 0xf400 base is incompatible with local 0x460.

The running reference matched the immediate GCEA credit value at +0xa7e6 and all six GUS values at +0xaab5–0xaadd, including both combine-flush controls, MISC2, credits, MISC and enable. The last of those precedes slot 22's EOT. This supports a common initialization sequence. It does not identify whether GOP, another firmware agent or Linux ran it. Rounds 42 and 45 did not establish the entire sequence in one attempt.

Three scratch-derived results independently matched the live reference. In the GC10.1 header layout, GCEA_DRAM_BANK_ARB request limit is 20, GCEA_DRAM_WR_LAZY accumulation threshold is 16, and GCEA_SDP_ARB_DRAM burst data is 32. The additional observed cycle limit 91 and timeout 30 are consistent with one underlying divided input in 1991–2009, assuming the captured scratch values, no overflow and unchanged output fields. The source at +0xa9a6 uses index 0x17e72, within the CLKB range in the donor discovery table. Its actual value and units remain unverified.

## Why this matters

At +0xa9c6–0xa9dd and +0xaa91–0xaaa4 the denominator is 50 × (scratch11 & 127). It is 1750 on the running BC and would be zero with the sampled 4700S inputs. Linux atom.c:686–701 returns zero quotient and remainder for division by zero. The scratch13 subtractions at +0xaa26 and +0xaa43 would also underflow on zero input. See atom.c:783–798,817–827 and atom.h:89–95 for mask and workspace semantics. No equivalent behavior is assumed for a different firmware interpreter. Replaying a donor ROM or setting the completion flag is unjustified.

Next identify where the native platform produces scratch 11–13, especially whether they exist before the reference GOP runs. Compare against the normal 4700S platform inputs and distinguish absent setup from a different register map. No driver reload, firmware execution, selector writes or configuration writes this round.
