# Independent Audit Verdict — AMD 4700S GPU / CU Enablement

- **Folder:** `/home/user/ai-projects/gemini-4700s-investigation/`
- **Astra's folder (`/home/user/ai-projects/amd-4700s-research/`):** Strictly read-only (zero modifications).
- **Date:** `2026-12-13`

## Bottom Line
**No legitimate, flashable BIOS, UEFI, or SMU-mailbox lead remains that can wake the 4700S graphics core (GC) or enable CUs.** Both the unsigned x86 BIOS path and the signed SMU firmware path have now been audited across the entire archived corpus.

---

## Verified Findings

### 1. Unsigned x86 UEFI NBIO Modules Have No Missing GFX Wake Code
- Audited `AmdNbioGfxARIPei`, `AmdNbioSmuV10Pei`, `AmdNbioGfxARIDxe`, and `AmdNbioSmuV10Dxe` in `BC-250 3.00` vs `4700S C03` (`diff_nbio_pei.py`).
- **Result:** Every hardware register immediate matches (`26/26` in `GfxARIPei`, `22/22` in `SmuV10Pei`, `7/7` in `GfxARIDxe`, `22/22` in `SmuV10Dxe`).
- The ~80 KB size difference in BC-250 PEI modules is solely the shared `$INV` CBS/Setup defaults table plus 3 parser constants (`0x10307`, `0x157c0`, `0x17318`). There is no extra x86 GFX wake-up code in BC-250 NBIO PEI/DXE to transplant into the 4700S BIOS.

### 2. Exact Identification of BC-250's Missing Post-Ack Routine (`0x2a9d4`) & Prep Register (`0x0115a320`)
Using `/usr/share/umr/database/cyan_skillfish.soc15`, `gc_10_1_0.reg`, `smuio_11_0_0.reg`, and `smuio_10_0_2.reg`:
- **`0x0115ac1c` / `0x0115ac20`** (`BAR5 0x5ac1c`/`0x5ac20`, `SMUIO` Seg 1 `0x16a00` + `0x107`/`0x108`) → **64-bit Golden TSC** (`mmGFX_GOLDEN_TSC_SHADOW_LOWER` / `regGOLDEN_TSC_COUNT`).
- **`0x0113ede4` / `0x0113ede8`** (`BAR5 0x3ede4`/`0x3ede8`, `GC` Seg 1 `0x0000a000` + `0x5b79`/`0x5b7a`) → **`mmRLC_GTS_OFFSET_LSB` / `mmRLC_GTS_OFFSET_MSB`** (`gc_10_1_0.reg` L16511–16513).
  - **Meaning:** Immediately after the `0x0100b00c` (`0x75767570`) + `0x0100b034` (bit 0 / bit 1) handshake completes, BC-250 resynchronizes `GC`/`RLC`'s Golden Timestamp offset—confirming that the preceding handshake brings `GC`/`RLC` online.
- **`0x0115a320`** (`BAR5 0x5a320`, `SMUIO` Seg 0 `0x16800` + `0xc8`) → **`mmSMUIO_GFX_MISC_CNTL`** (`smuio_10_0_2.reg` L65, bits 1–2 = `PWR_GFXOFF_STATUS`), matching `C03` `msg 0x1b` clearing bit 1 (`2 → 0`).
- **`0x02402c00` (`0x0900b000`):** Verified across 9 AMD `.soc15` ASICs as the shared `GC`/`SDMA` Segment-2 base; `gc_10_1_0_offset.h` defines zero public `_BASE_IDX 2` registers.

### 3. Complete `C03` vs `C04` vs `BC-250` SMU Queue Audit (`audit_smu.py`)
- Only **two** mailbox slots exist in `C03` (`0.46.D.0`) that were nulled in `C04` (`0.46.E.0`): **Queue 3 `0x1a`** (`0x27f40`, untimed polling loops) and **Queue 3 `0x1b`** (`0x27f2c`, already tested live on `C03`—flipped the 4 prep registers, GC still returned `0xffffffff`).
- `C03`/`C04` Queue 3 `0x9d`–`0xa6` are float/power-limit telemetry setters, not GPU wake handlers.
- All three BC-250 GFX wake sequences (`0x2a344` credit writes, `0x0100b00c`/`0x0100b034` handshake, and `0x2a9d4` `RLC_GTS_OFFSET` sync) are **absent** from all five archived 4700S signed SMU images (`C03`–`C0A`), and BC-250's SMU fails verification under the 4700S RSA-2048 key.

### 4. `DRIVER_SCRATCH` / `IPDS` Scan
- Zero occurrences of `NBIO` `DRIVER_SCRATCH_0/1/2` (`0x10100250`/`0x10100254`/`0x10100258`, `0x01100250`) or `IPDS` signature (`0x28211407`) in any extracted SMU body or ABL1–4 binary.

## Artifacts Created (in `/home/user/ai-projects/gemini-4700s-investigation/`)
- `NOTES.md` — synced cross-checks and register identifications
- `audit_smu.py` — reproducible BC-250 / C03 / C04 SMU queue diff script
- `diff_nbio_pei.py` — reproducible BC-250 / C03 unsigned x86 NBIO PEI diff script
- `FINAL_AUDIT.md` — this summary
