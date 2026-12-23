# Vendor PCD table correction

This supersedes earlier token widths, defaults and inferred failures based on decoding offset 0x28 as the local table pointer. C0A PcdPeim at 0x09e6aae1 and 0x09e6b045 indexes from header +0x24 with token minus one. At 0x09e6b34b it adds +0x20 to +0x14 for allocation. PcdDxe 0xcf0 reads +0x24 at 0xd13. The old decoder started eight bytes early on the tested PEI images. The corrected four distinct PEI databases each have zero out-of-range scalars and zero null entries (logs/pcd-revised-layout.tsv). Do not apply a blanket token shift to other layouts.

Run .venv/bin/python scripts/pcd_native_lookup.py. All 35 actual vendor lookup results matched the corrected parser in isolated emulation, with database pointers and counts supplied, zero-filled tails and no runtime writers. See logs/pcd-native-lookup.txt.

| Role | 4700S C03 and C06–C0A | BC P5 |
|---|---|---|
| Spread spectrum default | 0x4a UINT16 375 | 0xe4 UINT16 375 |
| Graphics policy | 0x4b UINT8 0 | 0x82 UINT8 1 |
| Table destination | 0x4c UINT64 0 | 0xe6 UINT64 0 |
| SMU DXE word pair | C03 0x11f/120, later 0x120/121 both UINT32 zero | 0x152/106 both UINT32 zero |

The old Set64 rejection and invalid default pointer claims are withdrawn. The width is correct. Zero skips the DXE destination path if unchanged. No live setter success has been demonstrated. Earlier BC comparisons using SMU token numbers from the 4700S are also withdrawn. The paired Get32 calls are at P5 0x7ac and 0x7bd, C03 0x62d and 0x63e.

P5 GFX DXE clears 2048 bytes at the destination (0xe3f), builds integratedsysteminfo 1.11 and copies 1024 bytes (0xebb), leaving the second half zero at this point. C03 uses the same pattern (0xe61 and following builder). This matches the GOP two-table transfer shape and the empty live PowerPlay payload. A runtime physical address match remains unproven. Nothing here implements the missing SMU operations or demonstrates working CUs. Historical logs are preserved for provenance. Recompute other token-dependent conclusions before relying on them.

## Verified PEI to DXE handoff in emulation

Run .venv/bin/python scripts/pcd_uma_handoff.py. The C0A GFX PEI descriptor fragment at 0x09e2a468 calls real PcdPeim Get8 and Set64 via 0x09e6bc10. The simulation supplies one attribute-2 descriptor, an empty callback list, mocked HOB lookup and PPI locator, and a synthetic policy byte in the runtime database. It copies that database to an isolated x64 instance with mocked TPL services. GFX DXE at 0x10c6 requests 11b34006-d85b-4d0a-a290-d5a571310ef7. PcdDxe installs this GUID at 0x25f0 with interface 0x2690, whose +0x20 is Get64 RVA 0x4b0. Earlier notes cited 0x2790 and 0x570, the separate GUID-based Ex interface.

All 16 cases passed. Policy zero cleared the descriptor and never called Set64. Values 1, 2 and 3 behaved identically here. All 12 Set64 calls returned zero and DXE recovered the complete 64-bit address. For the archived 256 MiB and 512 MiB high UMA shapes the address was 0x46ffff800 in both cases. This is exactly the last 2048 bytes, consistent with GOP selectors after subtracting the framebuffer base and setting the indirect access bit. This arithmetic assumes aligned descriptors. For a 2048 MiB input the fragment reduced size to 2032 MiB. See logs/pcd-uma-handoff.txt.

This rules out address truncation in this particular handoff. Other consumers may distinguish policy values. The SSD notes already record 256 and 512 MiB tests without proven shader access. No hardware run or confirmation of destination contents is implied.

## Graphics policy identity and consumer tests

Correction to the initial comparison. P5 token 0xe5 defaults to 3 but was incorrectly paired by adjacency. All four corresponding graphics policy calls actually read 0x82, default 1. The corrected native lookup and scripts/pcd_policy_consumers.py agree. See logs/pcd-policy-consumers.txt. Across C03, C06–C0A and P5 the test identifies the token from each call site and runs the decision instructions with AL set to 0, 1, 2, 3 or 255. All 140 outcomes matched the zero/nonzero rule. GFX preserves the descriptor for nonzero, NBIO Base contributes a zero flag, PCIe takes the two-write path and SMU DXE preserves bit 6 if present. The SMU test uses a synthetic word 0x141 to expose the branch. Both actual default SMU words were zero. Full runtime policy is unknown.

The high-256 recovery image comparison (logs/stock-prewrite-peim-code.tsv) identifies local GFX and NBIO Base edits, leaving PCIe unchanged. It cannot establish a global nonzero policy. No evidence that a different nonzero value improves these four decisions. C0A NBIO Base at disassembly 0x10b7 also conditionally requests Set8(0x4b,0) at 0x10c6 when the returned object's word +0x4e equals 6. This merits checking against archived configuration. No live write or change is recommended.

## Conditional policy reset

C0A AmdNbioBaseARIPei 0x3797 calls 0x360d, walking APOB records of group 1 type 2 at 0x3734, then selecting instance 0 at 0x37fe. SMU DXE independently names record +0x4e PSP Boot Mode and +0x44 Memory Clock Freq (0x5a6, strings 0x6230/6250). C0A Base PEI requests zero for 0x4b, 0x57 and 0x58 when mode equals 6. P5 Base TE file offset 0xd05 has the same comparison followed by zero-setting calls for 0x82, 0xe9 and 0x91. This shared condition cannot by itself explain platform differences.

scripts/apob_policy_gate.py tested C0A selection and caller with synthetic records for APOB header versions 4 and 5, mode 0 through 8 and missing instance zero. Only mode 6 in the selected row issued the three requests. Mocked normal boot HOB lookup, debug and PCD calls. All six 4700S SMU DXE releases and P5 also clear feature word bit 5 if mode is 6 OR memory clock differs from 1750. 189 synthetic cases passed. This is separate from the policy-based bit 6 clear. The test seeds bits, and no activation role is established. The 8192 bytes at 0xab3000 were erased in all five retained 16 MiB recovery images. The actual runtime mode remains unknown. See logs/apob-policy-gate.txt.

## BC-250 P5 controller setup writer
scripts/p5_setup_pcd.py emulates fallback initialization at 0x09e3e923 through the return from 0x09e51070 and repeats with supplied setup buffers. PCD service lookup and setters are mocked, recording requests. At 0x09e51123 the Integrated Graphics Controller byte +0x25d selects a Set8 request through 0x09e3d5c2 for token 0x82. Disabled requests zero, Forces requests two and Auto (15) leaves the prior value untouched. Fallback and six archived 2229-byte setup payloads have 15 at this offset. The nominal default 1 therefore survives Auto in isolation. This cannot establish the live setting or exclude other writers.

Individually inverting the UMA mode, framebuffer size, CU control and inactive CU fields left the complete sequence of setter requests unchanged for each controller choice. This only tests the direct PCD writer, not subsequent setup dispatch or $INV consumers. The specific P5 getter encoding occurred seven times in P5 executable sections (the earlier count of 14 included seven nested copies in a volume container) and zero times across six 4700S releases. An equivalent routine with different encoding remains possible. See logs/p5-setup-pcd.txt.

## Shared PEI signal
The P5 CbsBasePei entry calls 0x9eba69c, which attempts InstallPpi and then NotifyPpi regardless of the first status. The notify descriptor at 0x9ecdf6c points to 0x9eba55c. AmdSocBl5AriPei installs the corresponding 60db76a0-5d55-47bb-970f-34d8d0be369e interface in both P5 and C03 (calls 0x9ea2283 and 0x9e42a96). CpuSetAgesaPcd also subscribes. All six 4700S images contain the SoC install descriptor and CPU notification descriptor. Thus the signal itself is shared. Only P5 shows the separate CBS setup subscriber in this comparison. None of this establishes runtime dispatch order or GPU readiness. See logs/p5-notify-path.txt.

## Dispatch dependencies and CPU callback
scripts/agesa_notify.py writes logs/agesa-notify.txt and disassembly/*-cpu-callback.txt. Among seven P5 TE copies of the 04126c85-5c4e-458f-abc1-29f1f7da365e install descriptor, only CbsBasePei has a literal reference to its own descriptor. This resolves the likely provider behind the previously noted SMU and GFX copies. Its entry attempts publication before subscribing to 60db76a0. Eight modules reference the first GUID in dependency expressions. SoC, GFX and NBIO Base explicitly require it via AND, unlike C03. Thus ordinary P5 dispatch requires the CBS interface before those modules can run. This does not order GFX against SoC on its own or prove the callback executed.

The two direct Set8 calls through [eax+0x3c] in CpuSetAgesaPcd use tokens 3 and 2 on all six 4700S builds and 0xdc and 0x1b on P5. Neither pair includes controller policy. This limited linear scan does not exclude indirect setters or other modules.

## 4800S PROX correction
scripts/prox_native_lookup.py emulates each extracted PcdDxe selector against its corresponding initialized PEI database and zero tail. All six results agree with the corrected directory pointer at header +0x24. See logs/prox-native-lookup.txt.

|Token|Offset|Type|Initial value|Role|
|---|---|---|---|---|
|0xcb|0x790|UINT8|0|Main graphics gate|
|0xe7|0x7bf|Boolean|0|Optional 12 operations|
|0xc2|0x652|UINT8|1|Call GfxCuDownConfig if reached|

The first two lie in the zero tail. The third lies inside the initialized 0x680 bytes. The old three-zero interpretation was wrong. At 0x9e33092 Get8 feeds a zero test and nonzero permits the call at 0x9e3309c. The routine checks an existing mask before selectively applying further disable operations. A value of one neither marks one CU active nor awakens the GPU. The earlier bounded writer scans found no direct setter for 0xe7. No shared setup selector established. Actual runtime overrides remain possible.

### Cross-family defaults and archived handoff replay
scripts/pcd_family_policy.py checks initialized database length against the raw section and reads the operand at each of four consumer signatures. logs/pcd-family-policy.txt shows all six 4700S images default to zero (0x4b), all twelve BC images including derivatives to one (0x82). These are archive counts, not independent boards. The two 4800S images fail the same module/signature search and remain unclassified. Defaults may change at runtime.

scripts/pcd_uma_handoff.py and logs/pcd-archive-handoff.txt cover 16 baseline cases and 20 archive replays. The stock 288-byte window matches C0A. Each of four modified copies differs only at relative byte 82. With the same C0A PCD services and policy zero, stock skips Set64 and DXE reads zero. All four modified windows successfully publish token 0x4c at 0x46ffff800 for high 256 or 0x70fff800 for low 512, exactly matching stock with policy one. Both layouts were supplied to each window as controls. This rules out a missing handoff in this isolated path under the supplied conditions. The edit can mimic one consumer while leaving the shared flag zero. No actual boot, other consumers, or GPU activity is inferred.

### Archived Base and PCIe policy replay
scripts/pcd_archive_pair.py, logs/pcd-archive-pair.txt. The five recovery images yielded 30 paired runs through C0A PcdPeim Get8 with synthetic shared values 0 and 1 and three incoming ESI patterns. External table and PCIe calls were intercepted before execution. The archived Base edit removes SETE CL at text +0x992 (TE +0xa32). It prevents adding bit 0 to all three table arguments, though it cannot clear an existing one. Independent execution of Base text +0x8ba through +0x945 on each image produced 512 distinct masks over every Boolean combination of nine input bytes, none setting bit 0. This assumes BL zero as established in the prologue and intervening calls preserving ESI. Seed 1 was a stress control.

With policy zero all four edited copies therefore model the policy-one Base and GFX decisions while PCIe still skips both calls. Policy one requests masks at 0x1012349c and 0x101234d0 in all copies. Related Linux maps suggest PCIe capability controls. No evidence that either starts shaders, that the shared byte stayed zero live, or that hardware accepted any request. This narrows the difference between local edits and the shared policy without assigning a cause to the black screen.
