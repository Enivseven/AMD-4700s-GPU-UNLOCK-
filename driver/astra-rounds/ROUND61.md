# Round 61 · Reference firmware uses the next dword

The working BC-250 reads 1 at GC offset `0x151b` and 0 at `0x151a` in three consecutive samples. The 4700S returned all ones across GC on boot afdcb1f3. Its powered value remains unknown. **The earlier comparison at 0x151a cannot rule out a missing EA link setting.** No firmware changes, module loads or MMIO writes were made in this round.

[Reference](round61-bc250.txt) · [Local](round61-local.txt) · [Reader](round61-read.py) · [Offline checks](round61-check.py) · [Results](round61-check.txt)

## Evidence

GC 10.1.3 on the reference uses segment 0 base 0x1260 in dwords. The Linux gc_10_1_0_offset.h line 3069 names 0x151a as GCEA_SDP_ENABLE and leaves 0x151b unnamed. [Round 43](round43-comparison.csv) sampled 0x151a in 16 views and omitted 0x151b. The reference samples here use the existing selector, so banking remains unknown.

The four consecutive immediate moves in [ATOM command 22](round55-atom.tsv) agree across P2, P3, P5 and the saved ACPI VFCT. The sampled BC values match all four.

| ROM offset | GC dword | Absolute dword | Value | GC 10.1.0 name |
|---|---|---|---|---|
| 0xa7e6 | 0x189a | 0x2afa | 0x3f3f3f4f | GCEA_SDP_CREDITS |
| 0xa7ee | 0x14a2 | 0x2702 | 0x0de8bff0 | GCEA_MISC |
| 0xa7f6 | 0x151b | 0x277b | 1 | Unnamed |
| 0xa7fe | 0x17aa | 0x2a0a | 0x20081607 | GCEA_DRAM_PAGE_BURST |

In the research tree, logs/xtensa/bc250-smu0587-body.instructions.tsv at P5 body +0x20130–0x20155 tests GRBM_STATUS2 bit 20 (EA_LINK_BUSY in gc_10_1_0_sh_mask.h). The status address is 0x01107e00 + 0x208, absolute dword 0x2002. When set, the routine reads 0x01109a00 + 0x3ec, masks the word with 0xfe and stores it back. This is absolute dword 0x277b, BAR byte 0x9dec. The mask retains only bits 7 through 1. The next test checks EA_BUSY, bit 16. The same instruction sequences and literals appear in P3 at a displacement of −0x1e0. P5 also saves and restores this address around +0x2a746 and +0x2a49d.

This links the address to EA state handling. The direction of that operation differs from the ATOM initialization write. Neither the phase of the PMFW call nor a safe standalone write sequence on 13fd is established. This finding does not identify a firmware policy gate.

## Next powered observation

With GC already readable and the 4700S unbound, run `sudo python3 -I /home/user/4700s-astra-brief/round61-read.py`. The reader uses a read-only BAR mapping and leaves the selector alone. Keep the three samples. The current native probe stops before GFX, so repeating it would miss the trace.

[Round 57 incremental patch](round61.patch) adds an opt-in `prime_atom_trace=1` for 1002:13fd. It adds reads around reset and golden settings and reuses the existing 16 views in baseline, armed, post and late phases when that path executes. Pair atom61 lines with link and ea44 status2 from the same phase. The base research driver still performs active experiments. [Build](round61-build.log) and [checksums](round61.sha256) verified for 6.19.10-300.fc44.x86_64. BTF was skipped without vmlinux. Hardware execution is pending.

| Observation | Interpretation and follow-up |
|---|---|
| GC controls all ones | Discard the sample. PCI D0 alone is insufficient. |
| Valid GC, 0x277b zero throughout, EA_LINK_BUSY set | Prioritize the missing ATOM sequence hypothesis. Compare MISC and burst in the same views and check for a firmware transition before reset. |
| 1 before reset then 0 | Locate the first transition relative to reset, golden programming and EA busy. |
| 1 throughout, EA_LINK_BUSY set | Deprioritize a missing steady-state bit. Compare link timing and fabric readiness. |
| Values differ by view | Confirm selector dependence with repeat samples before inferring which instances exist. |
| EA busy clears and PRIME still fails | Separate link readiness from instruction delivery. Recheck CHC pending and validated per-instance counters. |
| PRIME completes | Require ring and compute result verification before claiming CU operation. |
