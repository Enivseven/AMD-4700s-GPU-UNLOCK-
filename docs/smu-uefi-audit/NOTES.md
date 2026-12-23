# Gemini Independent Investigation Notes — AMD 4700S vs BC-250

- **Workspace:** `/home/user/ai-projects/gemini-4700s-investigation/`
- **Policy:** Read-only on Astra's `/home/user/ai-projects/amd-4700s-research/`. No live register writes or BIOS flashes without explicit owner approval. Strict separation of proven facts vs. hypotheses.
- **Synced with Astra as of:** `2026-12-13 23:21 EET` (`FINAL_REPORT.md`, `PROGRESS.md`, `logs/xtensa/*.tsv`, `logs/bc250-public-map-predictions.tsv`).

---

## 1. Verified Cross-Checks (Offline, 2026-12-13)

### A. GC / SDMA Segment-2 Page (`0x02402c00` dword = `0x0900b000` byte)
- **Astra's finding (`PROGRESS.md`, `logs/xtensa/post-ack-discovery-pages.tsv`):** Both BC-250 and Steam Deck LCD (`F7A0133`) assign dword base `0x02402c00` (byte base `0x0900b000`) as segment 2 of `GC` and `SDMA0`/`SDMA1`. Thus BC-250's SMU handshake addresses `0x0100b00c` / `0x0100b034` (fabric `0x0900b00c` / `0x0900b034`) sit at byte offsets `+0x0c` (dword `+0x03`) and `+0x34` (dword `+0x0d`) of that shared segment.
- **Independent check (`/usr/share/umr/database/*.soc15` & `gc_10_1_0_offset.h`):**
  - `0x02402c00` is a standard cross-generation AMD GC/SDMA segment base present in `navi12.soc15`, `navi14.soc15`, `renoir.soc15`, `vangogh.soc15`, `sienna_cichlid.soc15`, `beige_goby.soc15`, `dimgrey_cavefish.soc15`, `yellow_carp.soc15`, and `aldebaran.soc15`.
  - `sources/gc_10_1_0_offset.h` defines **zero** public `_BASE_IDX 2` registers, consistent with segment 2 (`0x0900b000`) being an internal/SMU-managed (e.g., RSMU/power/reset) aperture not exposed in public GC MMIO headers.

### B. Summary of Current Blocker & Open Gaps (from Astra's Dec 13 notes)
1. **SMU startup gap:** BC-250 `0.58.7.1` executes (a) credit writes (`0x2a344`), (b) `0x75767570` → `0x0100b00c` + bit-0/bit-1 handshake at `0x0100b034`, and (c) post-ack 64-bit `+2` transfer from `0x0115ac1c`/`0x0115ac20` to `0x0113ede4`/`0x0113ede8` (`0x2a9d4`). All three sequences are absent from all five archived 4700S primary SMU bodies (`C03`–`C0A`).
2. **Untested low-risk software checks Astra flagged:**
   - **Relocated IP-discovery scratch registers:** `DRIVER_SCRATCH_0/1/2` at BAR5 `0x250`/`0x254`/`0x258` (dword `0x94`–`0x96`) were never captured on the 4700S.
   - **Full 256 MiB UMA scan:** Dec 5 UEFI capture covered only 10 KiB (`0.0038%` of 256 MiB).
3. **CU harvest shadow (`0x5d5c1`):** BC-250 `18 18 18 18` vs 4700S `ff ff ff ff` uniquely matches BC-250's per-array 24-CU boot mask; prospective asymmetric predictions (`0x14`, `0x11`) are ready for an independent BC-250 board.

---

## 2. Independent Offline Tracks (Next)
- **Track 1 (Offline firmware check):** Check whether `4700S` `C03`–`C0A` UEFI/DXE/ABL or SMU binaries ever reference `DRIVER_SCRATCH_0/1/2` (`0x250`/`0x254`/`0x258` or dword `0x94`–`0x96`) or write to the `0x0115aa00` / `0x0113ea00` pages.
- **Track 2 (Register-space identification):** Cross-reference `0x0115ac1c`/`0x0115ac20` and `0x0113ede4`/`0x0113ede8` (and the `0x0115a320..334` prep registers) against AMD's public `umr` database (`*.reg` across `nbio`, `smuio`, `mp`, `df`, `umc`, `gc`) to identify which SoC blocks own those pages.

---

## 3. New Verified Register Identifications (Offline, 2026-12-13)

Using `/usr/share/umr/database/cyan_skillfish.soc15`, `gc_10_1_0.reg`, `smuio_11_0_0.reg`, and `smuio_10_0_2.reg` (with the verified SMU-local → BAR5 byte translation `-0x01100000`, ÷4 = BAR5 dword):

### A. BC-250 Post-Ack 64-bit `+2` Transfer (`0x2a9d4`) — Identified as RLC Golden TSC Sync
Astra's `PROGRESS.md` (2026-12-13 23:15) noted that `0x2a9d4` reads 64 bits from `0x0115ac1c`/`0x0115ac20`, adds `2` with carry, and stores low then high to `0x0113ede4`/`0x0113ede8` ("unit and hardware purpose unknown").

| SMU-local | BAR5 byte | BAR5 dword | IP Block & Segment (`cyan_skillfish.soc15`) | Exact `umr` Register Match |
|---|---|---|---|---|
| `0x0115ac1c` / `0x0115ac20` | `0x5ac1c` / `0x5ac20` | `0x16b07` / `0x16b08` | `SMUIO` Seg 1 (`0x16a00`) + `0x107`/`0x108` | `SMUIO` 64-bit **Golden TSC** (`smuio_11_0_0.reg`: `mmGFX_GOLDEN_TSC_SHADOW_LOWER` at `0x107`; `smuio_13_0_2.reg`: `regGOLDEN_TSC_COUNT_LOWER` / `regSOC_GOLDEN_TSC_SHADOW_UPPER` at `0x107`/`0x108`) |
| `0x0113ede4` | `0x3ede4` | `0x0fb79` | `GC` Seg 1 (`0x0000a000`) + `0x5b79` | **`mmRLC_GTS_OFFSET_LSB`** (`gc_10_1_0.reg` L16511, `gc_10_3_0.reg` L15547) |
| `0x0113ede8` | `0x3ede8` | `0x0fb7a` | `GC` Seg 1 (`0x0000a000`) + `0x5b7a` | **`mmRLC_GTS_OFFSET_MSB`** (`gc_10_1_0.reg` L16513, `gc_10_3_0.reg` L15549) |

**Implication:** Immediately after the `0x0100b034` bit-0/bit-1 handshake completes, the BC-250 SMU writes the SoC Golden Timestamp Counter (+2 ticks) into **`RLC_GTS_OFFSET_LSB`/`MSB`** inside `GC` (`0x3ede4`/`0x3ede8`). Resynchronizing `RLC_GTS_OFFSET` is a canonical post-GFX-power-up / GFXOFF-exit step, directly confirming that `0x0100b00c` + `0x0100b034` brings `GC`/`RLC` online.

### B. Prep Register `0x0115a320` (`BAR5 0x5a320`) — `SMUIO` Seg 0 + `0xc8`
- `0x0115a320` → BAR5 `0x5a320` → dword `0x168c8` = `SMUIO` Seg 0 (`0x16800`) + `0xc8`.
- In `smuio_10_0_2.reg` (L65) / `smuio_12_0_0.reg` (L5), `SMUIO` Seg 0 `+0xc8` is **`mmSMUIO_GFX_MISC_CNTL`**:
  - bit 0: `SMU_GFX_cold_vs_gfxoff`
  - **bits 1–2: `PWR_GFXOFF_STATUS`**
  - bit 3: `PWR_GFX_DLDO_CLK_SWITCH`
- Note: in `smuio_11_0_0.reg` (L523), `+0xc8` is `mmSMUIO_PWRMGT`, so the exact Cyan Skillfish SMUIO revision determines which layout applies; however, C03 clearing bit 1 (`2 → 0`) at `0x5a320` directly matches clearing `PWR_GFXOFF_STATUS` in `mmSMUIO_GFX_MISC_CNTL`.
