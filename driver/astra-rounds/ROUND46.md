# Round 46 · Firmware graphics initialization

**Finding.** The strongest demonstrated host policy is PCD 0x4b. It controls PCI identity and retention of a graphics memory descriptor. The strongest product difference is in PMFW itself. BC-250 P5 tests applied feature bit 6 before servicing an active-WGP request. The corresponding 4700S queue slot has a null handler in all five examined 4700S builds. No traced input starts the entire PSP, SMU and graphics initialization sequence. No flash candidate is justified by this comparison.

## Image identities and scope

The source map's /home/user tree was absent here. Evidence below uses the local /home/user/ai-projects/amd-4700s-research archive. Its physical stock **4700S** contains 0.46.E.0. C03 contains 0.46.D.0. Stock **BC-250 P5** contains 0.58.7.1. The archived BC-250 2.00 and 3.00 contain 0.58.6.0. No BC-250 0.46.E.0 was identified. P5 is the available comparator, without assuming the running reference board boots that exact dump. A separate BC-250 046E image would need independent provenance.

[Image and firmware hashes](round46-hashes.tsv) · [Variant summary](round46-summary.tsv) · [Executable paths and hashes](round46-bodies.tsv) · [PCD decode](round46-pcd.tsv) · [PSP and BIOS directory map](round46-directory.tsv) · [Component hashes](round46-psp.tsv) · [Referenced literals](round46-literals.tsv)

TE addresses are preferred VAs, DXE addresses are module-relative disassembly offsets, PMFW offsets are in the extracted 256 KiB body, and PCD offsets are database-relative. Only directory positions marked SPI are raw image offsets. The executable inventory gives each file's path. Assembly is under disassembly/<image stem>/ and logs/xtensa/. These offsets are evidence locations.

## Ranked inputs and limits

1. **NBIO and PEI product policy, high confidence for visibility.** C03 PcdPeim raw table +0x1b4 routes UINT8 0x4b to +0x586 in the zero-initialized tail. C06/C07/C0A and physical use +0x58e. BC P5 +0x298 routes UINT8 0x82 to initialized +0x4b4, value 1. The 4700S zero is allocated at runtime. There is no stored default byte at that tail position to change. In AmdNbioBaseARIPei, zero selects the dummy endpoint profile. In AmdNbioGfxARIPei, zero clears the attribute-2 base and size. Nonzero skips both actions. A separate PCIe path is consistent with ACS capability policy. The direct endpoint experiment exposed 1002:13fd, and a separate UMA experiment produced a 256 MiB reservation. Neither demonstrated firmware engine startup. A writable WGP mask also cannot establish CU operation or fuse state.
2. **SMU feature policy and implemented services, strongest lead for the missing functionality.** C03 AmdNbioSmuV10Dxe +0x15c3–0x160d initializes 0x11f/0x120 with 0x5d602c3d and 5. At +0x628–0x664, 0x4b zero conditionally clears bit 6 of the low word. The bit is already clear. Nonzero only preserves the input. C06/C07/C0A and the physical build use 0x120/0x121. P5 +0x187d–0x18c7 initializes 0x152/0x106 with 0xdd602c7d and 1, then +0x7a7–0x7e1 in the callback applies the analogous 0x82 condition. Low words differ in bits 31 and 6, high words in bit 2. These are initializer values. Only the physical 4700S pair was also verified by the saved late PCD capture. No evidence that requesting bit 6 independently initializes the GPU.
3. **Early ABL/APCB and integration data, high confidence for memory and discovery.** CBSG type 0x0d keys 5/6 in APCB +0x460/+0x461 are 0/0 on the four public images and physical stock, 1/8192 MiB on P5. Physical ABL3 +0x4fd8 reads policy, +0xd2c8 computes size, +0x59a0 builds the map. The APU predicate already passes on the physical board. P5 has PSP type 0x20 containing a discovery table that matches the saved live reference. Its absence explains a missing source of topology data. No demonstrated edge connects its presence to a PSP command to start GC. A late PEI/DXE setting cannot by itself change an already completed ABL decision on that boot.
4. **APOB and policy HOB, shared plumbing.** Both AmdPspPeiV2 builds locate BIOS type 0x61, validate APOB and prepare a 0x1000-byte wrapper. The physical GUID 30b174f3-7712-4cca-bd13-d0b8a8801997 payload +8 points to the runtime APOB. The physical row 1/2/0 at +0x428 has +0x44=0x6d6 and +0x4e=5. The latter misses the conditional Set8(0x4b,0) at physical NBIO VA 0x09e30d68–0x09e30d8a. A distinct GUID 03eb1d90-ce14-40d8-a6ba-103a8d7bd32d supplies a selected record's +0x0e access base, zero in the physical capture. Request ID 5 is fixed. No measured C03/P5 runtime row difference establishes a flip. Do not equate the HOBs or transplant their pointers.
5. **Setup, boot mode, mailbox or fuse hypothesis, unproven for full initialization.** The GFX DXE PHIT +0x0c comparison against 0x11 skips ATOM preparation on S3 resume in both families. No D0F0 or mailbox value was traced to an equivalent end-to-end cold-boot branch. The physical ABL3 die-type test at +0x7de8 and +0x5768 accepts 1, as does P5 +0x9c08 and +0x5fb0. The archived physical sample 0x00800001 decodes to 1 in bits 24:23. This predicate does not explain the missing engine startup.

## Direct PMFW check

P5 Q2 request 5 at +0x1dc58 ORs two words into requested state, then calls the reconciler +0x1db20 at +0x1dc86. Literal +0x1739c contains 0xccb0. P5 Q0 slot 0x18 at +0x7128 points via +0x712c to +0x2b510. At +0x2b513–0x2b518 it tests index 6 using +0x1dd34, which reads the applied bitmap at state+8. A clear bit takes the +0x2b557 response path with 0xff. The allowed path also checks the argument before calling +0x2b564 at +0x2b533. That helper references literal +0x1734c at +0x2b57c. Q0 0x1e reads back a state byte at +0x2b690. This establishes a dependency for a firmware service. It does not show that PSP invokes it at boot, or that a successful response proves instruction execution.

The archived physical callback note starts its arrays one word too late. In live-smu046e-body.instructions.tsv +0x1d2ea loads +0x172b4 containing 0xcb50. +0x1d32f and +0x1d38c use offsets +0x10 and +0x110, with a four-byte stride at +0x1d359. Correct starts are 0xcb60/0xcc60. Index 6 still resolves to 0x1d2c8 in both directions. The verifier derives the starts independently per image.

## Delta map

| Item | 4700S C03 | BC-250 P5 | Implication |
|---|---|---|---|
| AmdNbioBaseARIPei | 0x09e308ec, profile body +0x53b4 | 0x09e55630, +0x18b90 | Same 163-byte profile, different default selection |
| AmdNbioGfxARIPei | 6,720 bytes, 0x09e2a2d2–0x09e2a2ed | 87,048 bytes, 0x09e3d04e–0x09e3d062 | Clear versus preserve UMA. P5 also serializes keys 0x115c/0x115d at 0x09e45f30/62. Final consumer unresolved |
| AmdNbioPcieARIPei | 0x09e376c0, token 0x4b | 0x09e6fc55, token 0x82 | Shared conditional PCIe configuration |
| AmdPspPeiV2 | 0x09e40ab9–0x09e40b5c | 0x09ea02be–0x09ea0361 | Shared APOB producer pattern |
| AmdMemoryHobInfoPeim, AmdNbioSmuV10Pei | Both present | Both present | Runtime payloads need separate evidence |
| AmdNbioGfxARIDxe | +0xdc8, +0xdd7 Get64(0x4c) | +0xda4, +0xdb3 Get64(0xe6) | Both UINT64, zero before runtime publication |
| AmdNbioSmuV10Dxe | Row +0x5a6/5aa, request +0x6ca–6e1 | Row +0x726/72a, request +0x856–85b | Both use request 5 |
| Setup and CbsSetupDxe | Main form 0x274c, zero questions, no named CBS module | CBS form 0x7010, nine QuestionId records | Different user interface and integration paths |
| PSP directory at SPI 0x8e0000 | 12 entries, no 0x20 | 19 entries, 0x20 at SPI 0x8e0070, length 0x650 | P5 discovery payload at SPI 0x981a00 |
| BIOS directory at SPI 0xab0000 | Types 60–63 hex | Same four types | Presence alone cannot distinguish startup |
| PMFW Q0 handler words +0x70dc/712c/715c | All zero | 0x2b400/2b510/2b690 | P5 graphics clock and WGP service slots |
| PMFW Q2 request 5 | +0x72d0 → 0x1d408 | +0x7308 → 0x1dc58 | Shared service slot |
| Feature-6 disable/enable | 0x1d2c8 both, returns 1 | 0x2aec8/0x2af14 | Distinct P5 transition code |
| WGP-related literal 0x0113ae00 | No aligned match | +0x1734c, 15 L32R sites | Bounded scan. Computed addresses remain possible |

## Variant decision and next evidence

C03, C06, C07 and C0A contain PMFW 0.46.D.0, 0.46.10.0, 0.46.11.0 and 0.46.12.0 respectively. C03 uses Setup form 0x274c and the others 0x274f. Each has zero questions in that form, the same zero product default and UMA policy, the same two SMU initializer words, no primary PSP type 0x20, null Q0 graphics slots in the comparison and a feature-6 constant-success callback. C0A moves the stub to 0x1d430. This targeted scan found no preferred official release for a graphics-init trial. It does not claim that all boot behavior is identical.

**Flash decision.** No image proposed or modified. A PCD-only change would leave the low word's bit 6 clear on the observed path and would not populate the absent handlers. No signature rejection has been observed or located for a specific candidate. The current constraint is missing causal evidence. There is no demonstrated data-only substitute for an absent handler. A socket and a previously bootable change do not guarantee recovery.

**Next discriminator.** Establish the working board's actual firmware identity and the time of first successful graphics initialization. Compare reference snapshots before driver bind and after normal driver initialization for discovery availability, the working GC configuration and microcode readiness. If GC becomes ready only during bind, trace the reference driver's normal firmware-loading path before attributing the operation to PSP boot policy. If ready earlier, compare matched APOB 1/2/0 rows, policy HOB records and applied feature state from that stage. A verified BC-250 dump genuinely using 0.46.E.0 would be particularly valuable. No more C06/C07/C0A UEFIExtract or IFR work is needed for this round.

## Reproduction and evidence

Run the following from the research root. Only generated tables and text go to the brief folder.

```sh
python3 ~/4700s-astra-brief/round46-inventory.py
python3 ~/4700s-astra-brief/round46-ifr.py
python3 ~/4700s-astra-brief/round46-verify.py
```

Local sources under the research root include the following.

- logs/live-bios/nbio-profile-gate-instruction-excerpts-2026-12-04.md and nbio-base-token4b-dummy-endpoint-trace-2026-12-04.md document the preferred addresses and module-relative table offsets.
- logs/live-bios/pcd-cross-platform-corrected-2026-12-03.md supersedes the older UINT32 claim for token 0x4b. See also token4b-actual-pei-writer-2026-12-01.md and smu-policy-mask-runtime-correlation-2026-12-03.md.
- logs/live-bios/abl3-cbsg-uma-policy-root-cause-2026-12-05.md, abl3-dietype-gate-cross-platform-2026-12-05.md, abl3-dietype-smn-live-read-2026-12-05.md and uma256-postboot-result-2026-12-05.md distinguish map policy from execution.
- logs/live-bios/smu-policy-hob-capture-v2-result-2026-12-03.md, physical-stock-gfx-policy-boundary-2026-12-06.md and bc250-firmware-discovery-table-variants.tsv cover the captured HOB, setup path and discovery table.
- logs/xtensa/bc250-q2-firmware-handlers.instructions.tsv, bc250-smu0587-body.instructions.tsv, live-smu046e-body.instructions.tsv, c03-smu046d-body.instructions.tsv and the per-build queue JSON files anchor the PMFW trace. The Q0 names use the P5 mapping in logs/xtensa/smu-queue-gfx-comparison.md. Identical message numbers in unrelated firmware need not imply equivalent services.
