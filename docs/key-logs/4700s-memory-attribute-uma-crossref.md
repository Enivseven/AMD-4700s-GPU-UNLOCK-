# 4700S GFX PEI attribute-2 descriptor cross-reference

Date: 2026-11-27

## Finding

The 4700S `AmdNbioGfxARIPei` iterates 24-byte descriptors whose observed fields are a 64-bit base, 64-bit size, 32-bit attribute and 32-bit reserved word. It treats attribute value `2` specially. If PCD Get8 token `0x4b` returns zero, it clears both halves of the descriptor base and size in place. The 4700S PCD database sets token `0x4b` to zero in the sampled C03/C06–C0A firmware; the corresponding BC-250 token `0x82` is one and preserves the descriptor. This is a real firmware policy difference in the GFX PEI data path.

There is strong but not conclusive semantic corroboration that attribute `2` is UMA. AMD's public AGESA Arch2008 specification describes its `AmdMemoryInfoHob` as system-memory/UMA information and defines its range descriptor as `{UINT64 Base; UINT64 Size; UINT32 Attribute; UINT32 Reserved;}`; it says the UMA attribute is memory reserved for graphics display. An AMD-authored VanGogh reference-code header independently assigns `AMD_MEMORY_ATTRIBUTE_UMA` the value `0x2`.

Important limitation: the 4700S module does **not** locate the public AGESA HOB GUID `45dc9e40-0336-4878-b5bb-aa7675c5c8ef`. It locates private GUID `5af9cd51-36ee-4bab-b414-aaa0541c5b38`, which PEI Core's GUID/name table labels `AmdNbioPcieServices`. The descriptor field layout, stride, log labels and value match the public UMA type, but the private GUID means we cannot prove that its payload is exactly the public AGESA structure or assign identical semantics without the provider body/schema. Therefore call this a **likely UMA descriptor** and the value-2 interpretation a strong cross-reference, not a verified type identity.

## Implication for the GPU question

The 4700S firmware appears to suppress the base/size of a graphics-associated memory range by default; BC-250 does not. This could prevent or alter the firmware's memory reservation/reporting for the integrated GPU, and is a plausible piece of the 4700S software initialization difference. It does not directly write a graphics PCI ID, GPU reset/power/clock, GFX register or CU mask. Removing a range from a firmware memory descriptor is not proof that the GPU endpoint is disabled, nor that restoring the descriptor would power or initialize the GPU. It may be a downstream reflection of a prior policy/fuse decision rather than its cause.

## Evidence and reproduction

- 4700S disassembly: `disassembly/4700s-c0a--C0A/AmdNbioGfxARIPei-d0ff5e04-1d07-491d-970e-e220a3b79611-1.asm`, loop at `0x9e2a419`, attribute test at `0x9e2a468`, PCD Get8 at `0x9e2a4ad–0x9e2a4b8`, clearing stores at `0x9e2a4bc–0x9e2a4c9`.
- Matching entry trace and private GUID caveat: `logs/4700s-gfx-pei-entry-trace.txt` and `logs/gfx-pei-pei-service-indirect-calls.md`.
- Platform defaults: `logs/graphics-pei-pcd.txt`; decoder `scripts/pcd_defaults.py`.
- AMD AGESA Arch2008 specification, section “AmdMemoryInfoHob,” pp. 60–61: [official AMD PDF](https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/specifications/44065_Arch2008.pdf). It describes the standard public HOB and defines UMA ranges as reserved for graphics display.
- AMD-authored EDK II VanGogh reference-code change adds the public memory descriptor header and defines `AMD_MEMORY_ATTRIBUTE_UMA 0x2`: [patch review](https://patchew.org/EDK2/20240126060050.1725-1-duke.zhai%40amd.com/20240126060050.1725-5-duke.zhai%40amd.com/), lines 452–508. This is related-platform corroboration, not a 4700S structure definition.

## Limits

No data was read from a running 4700S. The default token value is from retained update images and can potentially be changed by another runtime writer; the PCD token name is absent. The custom PPI implementation/payload schema and consumers after this GFX PEI mutation remain unresolved. No firmware was modified and no hardware was probed.
