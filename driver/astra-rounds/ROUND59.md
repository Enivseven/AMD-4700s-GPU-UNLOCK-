# Round 59 · The BC-250 firmware reports POST before Linux binds

The working BC-250 exposes a modified ATOM image in ACPI. At ROM +0x958a the FirmwareInfo 3.1 capability word changes from 0 to 1. This is ATOM_FIRMWARE_CAP_FIRMWARE_POSTED in atomfirmware.h:479–503. The [live VFCT digest](round59-vfct.txt) matches the saved Dec 8 reference. The live kernel logged that ACPI table at 1.639486 s and AMDGPU obtained its VBIOS from it at 7.528761 s. Firmware therefore reported POST before the driver bound. A completion marker cannot establish which hardware transactions succeeded or identify who supplied scratch 11–13.

[Verifier](round59.py) · [Results](round59-check.txt) · [All 24 changed bytes](round59-changes.tsv) · [P3 GOP instructions](round59-gop.asm)

## Where initialization happens

The archived BC-250 P3 GOP in freeform section DFD5316F contains the live VFCT GUID at +0x490. It writes the VFCT signature at +0x66af and the GOP1 revision marker at +0x670d. The 55,296-byte ROM payload and its archived counterpart both have valid checksums. The VFCT includes 28 additional zero bytes outside the declared image.

* +0x4d53 selects data slot 4. +0x4d74 and +0x4d7f retrieve boot clocks. +0x4dd1–0x4df0 passes those low 24-bit values to command 0 with EDX zero. +0x7aa4 calls the interpreter at +0xb508, which selects the command directory at ROM header +0x1e and indexes it with DL. This is the root from [Round 54](ROUND54.md). Its normal path tests scratch 7 and can skip the actual subcalls if an earlier stage already posted the device.
* +0x4e57 checks the firmware capability flag **after** the root call. If clear, +0x4e5d invokes the board data copy at +0x7f6c. +0x4ef3 updates the memory module ID and +0x4f21 sets the posted flag. +0x4ea0–0x4eb6 contains a separate conditional call for command 22 requiring format revision at least 2. P3 command 22 at +0xa676 is revision 1.1. The root's call to 22 remains relevant.
* The board data copy follows that first command dispatch. It cannot provide inputs retroactively to the first execution of command 22. Focus on the state at entry to command 0, including whether scratch 7 was already set. The archived and ACPI command bodies are identical. Setting either completion marker manually would supply none of the missing work.

## A second memory region

P3 command 6 subfunction 1 reads register 0xde3, the MiB memory size. For an initially empty VRAM usage table, GOP +0x4e1d–0x4e36 sets up a temporary 32 KiB reservation at the end of VRAM. +0x7f34 converts its base from KiB to bytes. +0x7fb9–0x7fe1 computes the final 2 KiB offset and compares the first dword with the integrated system table header. On a match, +0x7fe3–0x8047 copies two 1 KiB blocks into data slots 30 and 15. The published usage fields are zero, so this is a reconstruction of the code path, not a direct observation of its intermediate state.

The 512 MiB reference offsets are 0x1ffff800 and 0x1ffffc00. At 256 MiB the analogous offsets are 0x0ffff800 and 0x0ffffc00. The [bounded local read](round59-tail.txt) returned four FF bytes at each through unbound BAR0. The [reader](round59-tail.py) mapped one page read-only and sampled eight bytes total. This does not establish CPU-side contents. The earlier discovery capture ends at 0x0fff27ff and does not overlap either header. No assumption of the reference layout on 13fd is warranted.

IntegratedSystemInfo 1.11 at +0x992e changed memory type and channel count from 0x1a/2 to 0x06/16. The local amdgpu_atomfirmware.c:333–354 calculation gives 16 × 64 = 1024 bits, consistent with the BC log. The published PowerPlay table header at +0x9dce became zero. Neither the published memory data nor the calculated width establishes the physical CU count.

## Cross-checks

[Identity](round59-identity.txt) · [Boot history](round59-boot.txt) · [PCI history and POST decision](round59-flags.txt) · [Native discovery sysfs](round59-ip.txt) · [Driver call site](round59-init.txt)

Eight of eight BC boots show PCI command 0006 to 0007 at enable, VFCT, SMU 0x00580600, successful SMU initialization and 24 active CUs. The running reference uses discovery=-1 and exposes GC 10.1.3 and MP0/MP1 11.0.8 with matching segment-zero bases. None of those filtered journals showed GPU posting. For the current reference build the installed and loaded IDs match. Its init call at +0xb05601 tests amdgpu_device_need_post, and the posting branch logs the string at .rodata +0x2bfab0 before calling ASIC init. The scratch helper at +0x124b0 tests bit 9 of scratch 7. The absence of that log supports the ACPI evidence but cannot prove the exact branch taken.

The [4700S boot](round59-local.log) instead shows 0000 to 0003 and the NVIDIA card as boot VGA. This alone does not establish missing bus mastering at PRIME. [Round 45's journal](round59-ih.log) shows IH present and SDMA disabled. In the local tree amdgpu_device.c:2982–3012,3289–3297 schedules IH before GFX, and navi10_ih.c:364 calls pci_set_master. A direct PCI command sample at PRIME would be needed to confirm the bit at failure.

No reboot, driver reload, firmware edit or configuration write this round. The prior diagnostic module remains loaded. Run round59.py from the research root to reproduce the offline checks.
