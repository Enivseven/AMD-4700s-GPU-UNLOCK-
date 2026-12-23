# Round 53 · Firmware handoff on the two machines

The working BC-250 reports P3.00 dated 12/09/2021. Its current journal shows VFCT, ATOM 113-AMDRBN-003, successful SMU initialization and 24 active CUs. The filtered log had no GPU posting message. The 4700S reports AMI 5.13 dated 04/08/2021 and exposes no VFCT in the current ACPI tables. Its automatic driver probe stopped at discovery. Neither board was reloaded or written this round.

[4700S samples](round53-cold.txt) · [BC-250 sample](round53-bc250.txt) · [ACPI metadata](round53-platform.txt) · [Checks](round53-check.txt) · [Offline verifier](round53.py)

| BAR5 byte offset | 4700S after discovery failure | BC-250 running amdgpu |
|---|---|---|
| 0x378c memory size | 0x100 | 0x200 |
| 0x14c BIOS scratch 7 candidate | 0 | 0x200 |
| 0x58184 discovery mailbox | 0xffffffff | 0x80000000 |
| 0x58200 PSP graphics mailbox | 0xffffffff | 0x80020000 |

The different sampling stages matter. In amdgpu_psp.h:55–63,116 and psp_gfx_if.h:29–32 the BC value has response set, command ID 2 and zero status. This is consistent with the kernel-mode ring response in psp_v11_0_8.c:111–126. It is a post-bind observation. Do not copy it as an initialization value.

## Firmware identity and the POST decision

The live DSDT differs from archived C03 at 24 of 23,055 bytes including the checksum. The May stock table has 24,983 bytes. This strongly supports C03-derived ACPI. ACPI cannot establish the exact installed PSP payload. The ESRT version 7 with an all-zero class GUID is insufficient to identify a release.

The archived BC-250 VFCT has valid checksum and a 55,296-byte ROM. Both the ACPI image header and PCIR identify 1002:13fe. ATOM at +0x184 points to master data +0x944c and FirmwareInfo 3.1 +0x957a. The dword at FirmwareInfo +0x18 gives scratch base 0x4c. Scratch 7 therefore maps to (0x4c + 7) × 4 = 0x14c. See amdgpu_atomfirmware.c:88–102, include/atomfirmware.h:479–487 and include/atombios.h:7075. The 4700S address remains an inference from the reference.

amdgpu_atombios.c:1622–1629 treats bit 0x200 as ASIC initialization complete. The opt-in 13fd headless path in amdgpu_device.c:1429–1431 and 1789–1800 returns false for need_post before checking that bit. Consequently the normal call at 4853–4860 is skipped even when scratch 7 is clear. That path relies on earlier platform initialization. Setting the flag alone would perform none of that work. This explains a missing opportunity for POST in the experimental driver. It does not prove that POST would restore MP0 visibility. The stock probe fails earlier.

## Compatibility and next decision

The BC P2/P3/P5 GOP range at +0x4d0 includes 0x13e9 through 0x13fe, using tag 0x0113 for both 13fd and 13fe. Inclusive bounds are visible in disassembly/amd-gop-bc250-target-asm.txt at 0x82a9–0x82b5. Neither C03 nor May stock has a matching entry at +0x9f8. This describes one GOP ROM compatibility check. Linux independently matches PCI bus, slot, function, vendor and device at amdgpu_bios.c:408–413. The BC VFCT fails that exact match on 13fd. No board-specific 13fd ROM was identified.

Prioritize finding a native 13fd platform initialization path and evidence of the firmware stage responsible for scratch 7. A useful reference capture would measure scratch 7 and MP0 before AMDGPU binds. The current running reference cannot recover that earlier state. Preserve its driver. A May-image sample of mailbox 33 alone does not establish a working graphics service. No flash, ROM transplant or status-bit write is justified.

Run python3 ~/4700s-astra-brief/round53.py from the research root. The script validates the saved DSDT, firmware table offsets, GOP ranges and captured values. The saved VFCT predates today's remote read.
