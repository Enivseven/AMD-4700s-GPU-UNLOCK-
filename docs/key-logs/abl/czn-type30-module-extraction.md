# Cezanne TypeId 0x30 AGESA bootloader module extraction

Date: 2026-12-14

## Input and reproducibility

- Input: `originals/public-cezanne-psp/TypeId0x30_AgesaBootloaderU_CZN.csbin`
- Input SHA-256: `0f0ff3ceab946e23ac08bd4c71bb094924c2ee9a0595797434325e9c31596b18`
- Extractor: `scripts/extract_czn_agesa_modules.py`
- Machine-readable index and output hashes: `logs/abl/czn-type30-module-index-and-extraction.json`
- Expanded payloads: `extracted/public-czn-agesa-modules/`

The container has an index beginning at file offset `0x100`. It points to 18
module containers (IDs `0x00`–`0x14`, with gaps). Each indexed container has a
zlib stream beginning 0x100 bytes after its container start. All 18 streams
decompress successfully, producing 541,256 bytes total. The expanded module
hashes and compressed boundaries are in the JSON record.

## What this establishes

This gives us independently reproducible, decompressed Cezanne AGESA bootloader
payloads to inspect. The code at the beginning of module `0x00` is ARM A32: its
initial words decode as an ARM load/call bootstrap, followed by ARM routines.
That is a useful correction to a raw halfword scan: searching decompressed data
as Thumb produces many false SVC candidates. A linear sweep also stops at
literal/data regions or can misdecode mixed code, so it is not evidence that a
service call exists or is absent.

## What this does not establish

- Semantic names for the numeric module IDs have not been independently
  identified.
- No SVC in this container has yet been traced from a valid function entry and
  reachable control flow to a service receiver.
- The release-note item `PLAT-47178 Add SVC call to set iGPU is disabled` has not
  been mapped to an SVC number or implementation in these binaries.
- Cezanne behavior does not establish an equivalent PSP service on the 4700S,
  nor show that setting an iGPU-disabled flag performs a GPU cold-start.

The binary path is the public AMD `firmware_binaries` Cezanne PSP directory
listed in `SOURCES.md`. It is a public Cezanne reference artifact, not a 4700S
firmware image. Nothing was run on hardware or written to any firmware.
