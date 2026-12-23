# Round 60 · The 4700S already has the reference board data

Both 1 KiB regions at the top of the current 4700S UMA reservation match the corresponding regions published by the working BC-250 in ACPI. This resolves the CPU-side question from Round 59. The first is a populated IntegratedSystemInfo 1.11 table. The other is entirely zero, including the header. The latter is not a usable PowerPlay table.

[Local measurements](round60-compare.txt) · [Reader](round60-read.py) · [Verification](round60-check.txt) · [Offline comparison](round60-check.py) · [BC VFCT digest](round59-vfct.txt)

| CPU physical address | 4700S result | Reference or control |
|---|---|---|
| 0x46ffff800 | 14 nonzero bytes, header 00 04 01 0b | Exact SHA-256 match to VFCT ROM +0x992e and archived 4700S boot 64d5f970 |
| 0x46ffffc00 | 1,024 zero bytes | Exact match to VFCT ROM +0x9dce |
| 0x46fff0000 | Starts 3f ff ff ff, no 07 14 21 28 or IPDS anywhere in 10 KiB | Earlier direct BAR0 experiment with reads enabled also returned 3f ff ff ff |

Boot afdcb1f3, unbound 13fd, D0, PCI command 3. The reader verified the 256 MiB reserved range through sysfs. A direct pread returned EFAULT. Read-only mapping of the same reserved memory succeeded. Two reads per region agreed. Only hashes, counts and discovery metadata were saved. The CPU-side result is later than the native driver probe. The sequence cannot establish what bytes existed before probe.

## What created the match

In the research archive disassembly, AmdNbioGfxARIDxe-fa70afcc-3715-4d15-8699-f0df4cafc6d3-1.asm for C03 sets the clear length at +0xe1b, clears the destination at +0xe61, writes type 6 and 16 channels at +0xe78/+0xe7d, and copies 1 KiB at +0xed4–0xedd. P3 uses +0xdf9, +0xe56/+0xe5b and +0xeb2–0xebb for the corresponding size, fields and copy. These memory descriptors are fixed inputs in those routines. They do not measure physical channel width. The hash match is strong evidence for the same handoff format. It cannot identify the exact running firmware image or confirm graphics execution.

## What obscured the data

The current BAR5 BIF_FB_EN value is 0. BC NBIF segment 2 is 0xd20 dwords. The nbio_2_3_offset.h offset 0xff gives register 0xe1f, BAR5 byte 0x387c. nbio_2_3_sh_mask.h:1663–1664 assigns bits 0 and 1 to host framebuffer read and write enable. [Reference ATOM slot 26](round55-atom.tsv) ORs 3 at ROM +0xa57e, before the root calls slot 22. In the archived c03-direct-header-pair-once.jsonl, enabling only reads changed BAR0's ATOM header from all ones to the expected value. Restoring the register restored all ones. The matched discovery prefix in that experiment was already invalid. This round performed no such register change.

The driver has nbio_v2_3_mc_access_enable at nbio_v2_3.c:93–100, registered at line 571. No call to that callback surfaced on the local GC10 initialization path. Native discovery occurs before the NBIO implementation is selected. Its indexed MM_DATA path differs from direct BAR0 access. An all-ones indexed read cannot by itself diagnose the BAR0 read bit.

## Consequence for bring-up

Retire a missing IntegratedSystemInfo payload as the explanation for the current failure. Restoring BAR0 visibility alone cannot create a valid discovery table at the sampled CPU location. The headless path already uses CPU UMA at gmc_v10_0.c:783–790. Its prior PFP readback can succeed while host BAR0 access is disabled. Neither that readback nor BIF_FB_EN proves a GPU-side instruction fetch. The next comparison should distinguish actual firmware POST work before command 22 from memory metadata copied afterwards. Keep the 13fd discovery failure and later experimental PRIME timeout separate. No BIOS edit, module reload, reboot or register write was made.
