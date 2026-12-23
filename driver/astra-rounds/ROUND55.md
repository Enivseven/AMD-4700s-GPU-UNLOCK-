# Round 55 · Memory timing and BIOS scratch 13

**The literal 0x8db00301 is shared across all ten samples.** Its traced use programs a channel-dependent memory register. There is no evidence for a board-specific firmware edit at that literal. How the running reference comes to have the same value in scratch 13 remains open.

[4700S sample](round55-local.txt) · [Running P3 sample](round55-bc250.txt) · [Read-only sampler](round55-read.py)

The local 13fd remains unbound after discovery failure on boot afdcb1f3. Scratch 7, 11, 12 and 13 are zero. Bound 13fe on boot 16dfe7ac shows 0x200, 0x40023, 0x14 and 0x8db00301. The observations are from different stages. BAR5 offsets 0x50110, 0x50114 and 0x50118 read all ones on both. Firmware address space and BAR5 are distinct. These readings cannot establish the UMC contents or a failed memory channel.

## Producer search

The [ATOM traversal](round55-atom.py) checked all 38 populated P3 command bodies against the archived live VFCT and decoded 2,379 instructions across branches and switch targets. In the [listing](round55-atom.tsv), slot 22 reads scratch 11 at ROM +0xa8e2, +0xa9c6 and +0xaa91, scratch 12 at +0xa985 and scratch 13 at +0xaa12. No decoded direct write to those three appears. Explicit register block settings are zero. Slot 0 tests scratch 7 at +0xa53a and updates it at +0xa54f. This leaves indirect access, other firmware and host-side setup open.

The [literal scan](round55-scan.txt) covered 218 C03 and 232 P3 extracted PE32/TE bodies, eight SMU bodies and eleven ABL files. Only ABL1 matched the selected words. Split immediates, indexed access and computed addresses are invisible to this test. No direct numbered scratch 11–13 write was identified in the local amdgpu C sources.

## ABL1 data flow

[Ten-image comparison](round55-abl.tsv) · [Verifier](round55-abl.py). All offsets below are decompressed file offsets in extracted/psp/abl-full/bc250-p3.bin unless otherwise indicated. The physical stock sample is extracted/psp/abl-all-full/live-4700s-stock.bin.

* P3 +0x8386 loads a pointer from context +0xc and tests its word at +0x28. Zero skips the following group at +0x838c. The analogous C03 branch is +0x736e. Keys 0x625 through 0x628 receive 0x020d1000, 0x01081018, 0x8db00301 and 0x007d0072 in every sample. Runtime branch direction is unknown.
* P3 +0x83a6 loads the literal from +0x8748 and +0x83ae calls +0x107a8. The wrapper dispatches through context +0x660 with write flag 1. At +0xaf12–0xaf14 the Thumb pointer 0x5fa29 resolves to +0x9928 with image base 0x56100. C03 uses +0x7388, +0x773c and wrapper +0xf824 with context +0x640.
* P3 +0xb0ba–0xb0c4 installs the descriptor table at context +0x44. Temporary pointer adjustments cancel, including +0x70 at +0xb150 undone by the post-index store at +0xb176. Stores +0xb7f2 and +0xb812 set table[0x683] to 0x08000114 and table[0x627] to 0x6837c0. C03 stores are +0xa926 and +0xa946. The accessor at +0x9968–0x99a4 extracts backing index 0x683 and bits 31 through 0.
* On the full-width write path +0x9bb8–0x9c0c, type 1 selects base 0x50000 plus offset 0x114. For channel byte c at context +0x49 the address is 0x50114 | ((c >> 1) << 20) | ((c & 1) << 13). Descriptor bit 30 is clear. The normal store path at +0x9be6 calls +0x6cf4 with width code 3 and reaches a 32-bit store at +0x6d6c. This resolves the register class independently of the BAR5 samples.

## Next decision

Prioritize the reference platform's pre-ATOM inputs. Look for an indexed copy of trained memory data into the scratch array or a firmware interface supplying those inputs. A capture before the reference driver binds would distinguish Linux-time changes from earlier firmware output. If scratch 7 is already set then, the capture still postdates the completion marker. If scratch 11–13 are populated with bit 9 clear, the values precede that marker. If all four are zero, bracket the first transition before assigning ownership. Avoid inferring the state of the CUs from the scratch values. No flash, reload, reboot or configuration write was performed.
