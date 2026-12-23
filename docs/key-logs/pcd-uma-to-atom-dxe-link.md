# 4700S PEI UMA reservation to GFX DXE ATOM table: PCD link audit

Date: 2026-11-27

## Finding

The DXE `Get64(0x4c)` call routes to the PEI PCD database under the EDK II platform-token model. C0A has 239 PEI tokens, so platform token `0x4c` (76) is in the PEI token range. PcdDxe imports the PEI database from a GUID HOB and selects PEI versus DXE data by this range. The DXE string identifies the token use as `PcdVBIOSIntegratedTblPhyAddr`.

The exact C0A PcdPeim binary resolves the width mismatch: its Set64 method reaches a shared setter that checks requested size against the PCD datum size and returns `EFI_INVALID_PARAMETER` for this token. The GFX PEI call ignores that return status. The observed GFX PEI calculation therefore does **not** successfully update token 0x4c through this provider path.

The exact PcdDxe binary confirms its protocol Get64 wrapper calls the database worker with size 8 and then loads a full qword from the returned pointer; the worker does not reject a scalar datum merely because its registered width is 2. Since the identified Set64 path fails, and absent another writer, DXE reads the eight bytes at offset 0x471: `77 01 ff ff ff ff ff ff`, or `0xffffffffffff0177` little-endian. The GFX DXE consumer then uses the value as a destination for Boot Services SetMem and CopyMem; if unchanged, the value would lead to a likely DXE memory fault. This remains conditional because an earlier protocol callback or indirect writer could alter the token. The static evidence concerns an ATOM metadata path, not a GPU enable/CU recovery mechanism. See `logs/atom-table-destination-consumer.md` for the downstream dataflow.

## Evidence

- C0A GFX PEI obtains PCD PPI GUID `06e81c58-4ad7-44bc-8390-f10265f72480`. At preferred address `0x09e2a57a`, slot `+0x48` is called with platform token 0x4c after the nonzero Get8(0x4b) branch. The caller does not test the returned EAX status before continuing. See `disassembly/4700s-c0a--C0A/AmdNbioGfxARIPei-d0ff5e04-1d07-491d-970e-e220a3b79611-1.asm`.
- The C0A PEI database has 239 entries; token 0x4c maps to local entry `0x02000471`: PCD DATA, datum UINT16, offset 0x471, initialized default 0x177. Reproduce using `python3 scripts/pcd-token-route.py <C0A-PcdPeim-Raw-section> 0x4c` and `python3 scripts/pcd_defaults.py <C0A-PcdPeim-Raw-section> 0x4b 0x4c`.
- The PcdPeim PPI template at VA `0x09e6bc10` has Set64 at slot `+0x48`, pointing to wrapper `0x09e6abe9`. That wrapper requests size 8 and calls shared SetWorker at `0x09e6b551`. The setter looks up the datum size (2), compares it to the requested size (8), then returns status `0x80000002` (`EFI_INVALID_PARAMETER`) through its mismatch branch. Reproduction disassembly is `disassembly/pcd-peim-c0a/.text.asm`; template bytes are in `.data.bin`.
- GFX DXE main at RVA 0xd4c calls DXE PCD protocol slot `+0x20` with token 0x4c. The x64 protocol layout makes this Get64. The return is logged under `PcdVBIOSIntegratedTblPhyAddr` and used in ATOM/Fusion system-info setup. See `logs/4700s-gfx-dxe-trace.txt`.
- The exact C0A PcdDxe PE32 image installs PCD protocol GUID `13a3f0f6-264a-3ef0-f2e0-dec512342f34` with interface at RVA 0x2790. Slot +0x20 points to function RVA 0x570: it passes size 8 to worker 0x1118 and executes `mov rax,QWORD PTR [rax]`. Worker 0x1118 routes token 0x4c through the PEI database boundary and returns the datum pointer; its DATA path does not enforce the registered datum width. This makes the invalid raw qword read a direct binary observation under the no-other-writer condition, not an inference from a possible release build. Listing: `disassembly/pcd-peim-c0a/pcd-dxe.asm`; reproduce with `objdump -D -Mintel <PcdDxe-PE32-body.bin>`.
- EDK II documents platform token numbering as a contiguous PEI range followed by a DXE range. PcdDxe maps platform tokens to database entries and imports the PEI database through a GUID HOB. Thus token 0x4c resolves through PEI in the observed 4700S database. The same PcdDxe PE32 payload hash is present in the checked C0A, BC-250 P5 and 4800S images.

## Provider artifacts

C0A PcdPeim file GUID `9b3ada4f-ae56-4c24-8dea-f03b7558ae50`; raw database section 1,256 bytes; TE image 5,304 bytes; TE SHA-256 `7816df6574ba0ce32785a30a2a830a1ff9f936f5d9296a4f047d7076f4abe4f1`. C06 PcdPeim TE SHA-256 is `875f35a16cba4546bf2d75944fae6ce611d89d433f613db1299404bf3cace407`, so do not project C0A code behavior to every release without comparing them. PcdDxe file GUID is `80cf7257-87ab-47f9-a3fe-d50b76d89541`; its PE32 is 11,648 bytes, SHA-256 `c8bb4c592b5f98ca3ce2ed64ce8a2f935c836f26279793adcfebe436ab5b7d47`.

## Confidence and next checks

- Same platform token across PEI/DXE: high confidence under the EDK II token-range model; token 0x4c is in the PEI range and PcdDxe imports the PEI database.
- Successful 64-bit address write in C0A: contradicted by the C0A PcdPeim disassembly. The setter reports a size mismatch and the GFX caller ignores the status.
- DXE Get64 behavior: binary-confirmed raw qword read from the PEI PCD datum. Given the rejected PEI write, the all-ones-padded default is the static value absent an alternate writer. The consumer uses it as a memory destination, so runtime validation is especially important.
- The callback at GFX DXE RVA `0xdb9` has now been identified: it calls the statically identified `AmdNbioPcieServices` first method, which reads and returns a GUID HOB and does not write the PCD. This closes that visible pre-Get64 callback as a token writer; other indirect writers and the runtime producer remain unresolved. See `logs/c0a-gfx-dxe-pre-get64-callback.md`.
- The subsequent guard compares HOB PHIT BootMode to `0x11`, which TianoCore defines as S3 resume; that mode skips Get64/ATOM copying. For another mode with a valid HOB pointer, the code continues to token 0x4c. Actual board boot mode remains unobserved.

Cross-build provider checks and the GFX DXE ATOM-table destination consumer are now recorded in `logs/pcd-set64-cross-platform.md` and `logs/atom-table-destination-consumer.md`. The visible pre-Get64 callback resolves to the read-only HOB provider; possible other indirect PCD writers and runtime behavior on physical hardware remain open. Keep this separate from endpoint activation hypotheses.

### Follow-up: known service method and HOB producer (2026-11-27)

The `AmdNbioPcieServices` method implementation found in PCIe DXE reads GUID-HOB `03eb1d90-ce14-40d8-a6ba-103a8d7bd32d` and returns its pointer; the method itself does not write the PCD. `AmdNbioPcieARIPei` creates that type-4 HOB in both C0A and BC-250 P5. The C0A DXE provider path is now traced: PCIe DXE installs this protocol and its own DEPEX does not require it; GFX/IOMMU DEPEX do. Thus the expected GFX instance is the traced HOB reader in the ordinary image, subject to the caveat that an installer assembling the GUID dynamically cannot be excluded. Any other indirect PCD writer remains untraced. See `logs/pcie-pei-guid-hob-producer.md` and `logs/atom-table-destination-consumer.md`.

To reproduce the C0A PEI provider extraction/disassembly, run `python3 scripts/disassemble-te.py <C0A-PcdPeim-TE-image> disassembly/pcd-peim-c0a`. It writes file-backed TE sections and an address-adjusted `.text.asm` listing.

## Primary sources

- [EDK II Pcd.inf platform/local token numbering](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Universal/PCD/Dxe/Pcd.inf)
- [EDK II PcdDxe token routing and database import](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Universal/PCD/Dxe/Service.c)
- [EDK II PEI PCD SetWorker](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Universal/PCD/Pei/Service.c)
- [EDK II native PCD PPI interface](https://github.com/tianocore/edk2/blob/edk2-stable202202/MdePkg/Include/Ppi/Pcd.h)
- [EDK II native PCD protocol interface](https://github.com/tianocore/edk2/blob/edk2-stable202202/MdePkg/Include/Protocol/Pcd.h)

### Alternate writer scan extension (2026-11-27)

A disassembly-based scan now covers all TE executable sections in each acquired 4700S C03 and C06–C0A update image. For token 0x4c it looked for the immediate token near indirect calls through PCD PPI wide-value setter slots Set64, SetPtr, Set64Ex and SetPtrEx. It found one candidate per image: the already-known GFX PEI Set64 call. No other direct literal-token PCD PPI setter candidate was found. This narrows the alternate-writer possibility for explicit immediate-token PCD PPI setter calls in scanned TE code, but does not exclude computed tokens, indirect wrappers, direct database/HOB mutation, DXE protocol calls or PSP/SMU writers. Method, exact counts, body hashes and limits: logs/4700s-pcd-token-writer-scan.md; reproducible scanner: scripts/scan-pcd-token-writers.py.
