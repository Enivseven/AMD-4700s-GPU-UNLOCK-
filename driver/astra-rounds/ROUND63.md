# Round 63 · Discovery and graphics POST are separate prerequisites

The live 13fd is still unbound on boot afdcb1f3. The loaded driver's discovery setting is −1. There is no VFCT entry in the local ACPI table listing. The [native probe log](round58-run.log) ends at the discovery signature check with −22. No driver reload, MMIO write or firmware change was performed in this round.

## Which initialization path can run?

In the Round 61 tree, amdgpu_device.c:4778–4780 propagates failure from amdgpu_device_ip_early_init. Inside that function the default path at 2859–2863 returns the discovery failure before the common-block code can reach amdgpu_get_bios at 2936 or amdgpu_atombios_init at 2945. The POST decision and ASIC initialization are later at 4878–4885. A change to that decision cannot affect this failure. Firmware could perform POST before Linux, as on the reference. Linux cannot use this later call to supply its own missing early discovery input.

## Search without an option ROM header

[Scanner](round63-scan.py) · [Counts and hits](round63-scan.txt) · [Offsets and source hashes](round63-hits.tsv)

The scanner searches raw image files and extracted UEFITool body.bin data, deduplicating within each group. It looks for eight short BC-250 ATOM instruction sequences, three EA literals and two discovery signatures independently of PCIR, ROM checksums or ATOM headers. P3 is a positive control for all 13 markers. Its raw image contains the discovery signature at +0x981a00 and IPDS at +0x981a3c. The initialization sequences occur in the decompressed ROM. These are distinct payloads.

No marker matched the scanned C03, C06, C07, C08, C09, C0A or archived physical stock inputs. The separate expanded C0A PSP set was also negative. This reduces the likelihood that an intact copy of this command chain is simply hidden behind a missing ROM header. Different instruction encodings, generated tables, unavailable compressed contents and functionally equivalent implementations remain possible. The archived stock image and the installed firmware are not established to be identical.

## Address map comparison

[Verifier](round63-map.py) · [Results](round63-map.txt)

All 1,104 installed bytes match type 0x20 body +0x100 from P2, P3 and P5, including four trailing padding bytes beyond the 1,100-byte binary. The fresh decode agrees with all 38 records from Round 49. The **installed file is not selected by the current native probe**. An identical file would not cause firmware to publish a native table.

The hardcoded branch at amdgpu_discovery.c:2873–2892, cyan_skillfish_reg_init.c and cyan_skillfish_ip_offset.h agree with the decoded versions and 14 selected segment bases across ten blocks. GC segment 0 remains 0x1260 and MP0 segment 0 remains 0x16000. This comparison does not validate every secondary segment, identify the installed chip's physical topology or show that the two software paths are otherwise equivalent.

## Decision

Deprioritize changing the reference version or swapping the selected base addresses. The best existing discriminator for the separate powered PRIME failure is still the [combined passive capture](ROUND62.md) of EA state, 0x277b and its neighbors. The native boot instead needs evidence of a compatible discovery producer and board-specific POST implementation. The seven scanned images provide no positive candidate for either based on these markers. Repeating the same native probe or cold boot has no demonstrated benefit.
