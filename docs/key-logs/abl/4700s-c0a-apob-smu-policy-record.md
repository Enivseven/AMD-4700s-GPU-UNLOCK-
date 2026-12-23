# 4700S ABL4 APOB record and SMU DXE consumer

Date: 2026-11-27

## Result

The SMU DXE HOB GUID `30b174f3-7712-4cca-bd13-d0b8a8801997` is the AMD APOB HOB. Coreboot calls PSP directory type `0x61` AGESA PSP Output Block; the CERT parser comment expands APOB as AGESA PSP Output Buffer, a main-memory area for boot-loader output. The public references agree on the APOB family but do not document this GUID's private record ABI. A separate public Cezanne FSP-S debug log reports this exact GUID as a GUID-extension HOB of total length `0x1018`; the payload itself was not decoded.

More importantly, the full 4700S C0A ABL4 image contains its own `Create APOB` path. Ghidra 12.2 analysis of the full extracted body (`extracted/psp/abl-all-full/4700s-c0a-abl4.bin`, 87,984 bytes) shows:

- At VA `0x34c`, the routine logs `Create APOB` and `AGESA MEM - APOB Support (Single Die)` (strings at offsets `0x5e1` and `0x5f0`).
- At `0x3c4–0x3cc`, it sets `r9=1`, loads `r11=0x764`, then takes a conditional branch into the APOB construction block at `0x44c` when the preceding helper returns zero.
- The constructor at `0x452` uses the incoming `r9` as the first dword of a record descriptor and literal `2` as the second dword. Thus on this branch it constructs a group/type `1/2` APOB descriptor, the same group/type pair filtered by the SMU DXE parser at VA `0x4dd5–0x4dde`.
- The descriptor's third field comes from helper `0x330`: it takes the low byte of `0x9bdc` (PhysDieId) and places it in bits 0–7, and the low byte of `0x9c14` (SocketId) in bits 8–15. In the examined C0A ABL4 these helpers log and return constants: PhysDieId=0 and SocketId=0, so this field is zero. The other `0x965c` helpers similarly report SystemSocketCount=1, SystemDieCount=1 and DiesPerSocket DieNum=1. The fourth field is `0x764`. The constructor sends the descriptor/data through helper `0x10248`/`0xf64c`; `0x10248` runs SVC `0x1d` labeled `Copy for Gen HMAC`, then passes the data to the copy helper.
- The DXE parser still makes an additional per-record selection (`dword[row+8] == 0`) and reads the Q2 command value from `row+0xe`. We have not proven that the selected row is this exact descriptor instance or decoded the semantics of the command/data fields.

The BC-250 P5 ABL4 reference has the same visible `Create APOB` / single-die string offsets. Its retained Ghidra decompilation at `sources/community-2026/bc250-notes/smu/ghidra-psp/d00_e12_ABL4_0x34_22.4.6.0_decompiled.c` explicitly stores `1` and `2` in this descriptor. That is supporting cross-platform context; the C0A result above is independently from the 4700S binary, not copied from BC-250.

## What this establishes

The SMU policy inputs are carried in an AGESA/PSP output data path, and the 4700S ABL4 contains code that constructs group/type `1/2` APOB records. This is substantially more specific than calling the HOB an unknown custom configuration blob. It does **not** show that bit 6 is a GPU enable, that the selected Q2 command activates graphics, or that a GPU endpoint/CUs can be recovered. The command remains data-driven; record-to-command-field mapping and the meaning of the fourth descriptor field remain open. The third field is PSP-reported physical-die/socket identity, not a GPU topology or CU mask.

## Reproduction artifacts

- Full-body hash is recorded in `extracted/psp/abl-all-full/manifest.json`.
- Ghidra instruction listing: `disassembly/abl-full-relocated/4700s-c0a-abl4-ghidra.instructions.tsv` (relevant VA `0x34c–0x460`).
- Selected-function decompilation: `disassembly/abl-full-relocated/4700s-c0a-abl4-fn-44c.c`.
- Helper decompilation: `disassembly/abl-full-relocated/4700s-c0a-abl4-helpers.c`.
- Analysis logs: `logs/abl/4700s-c0a-abl4-apob-decompile.log`, `logs/abl/4700s-c0a-abl4-ghidra-export.log`, and `logs/abl/4700s-c0a-abl4-helper-decompile.log`.
- Re-run uses the local Ghidra 12.2 and Java 25, `ARM:LE:32:v7`, on the complete body. No firmware or live system was modified.

## Public references

- Coreboot, [AMD PSP integration: BIOS directory entries](https://doc.coreboot.org/soc/amd/psp_integration.html), calls type `0x61` AGESA PSP Output Block and describes type `0x63` NV-copy replay.
- CMU SEI CERT, [AMD UEFI parser](https://github.com/cmu-sei/cert-uefi-parser/blob/911a54169ec6ea6cbc2c398c3976640b7e9d5261/uefi_parser/amd.py), labels type `0x61` `APOB_DATA` and comments that APOB means AGESA PSP Output Buffer.
- Coreboot mailing-list [Cezanne FSP-S HOB log](https://www.mail-archive.com/coreboot%40coreboot.org/msg59136.html), reporting this GUID and HOB length; it does not decode the HOB content.
