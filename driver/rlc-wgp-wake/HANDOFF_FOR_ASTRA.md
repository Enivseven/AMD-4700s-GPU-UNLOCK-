# 4700S WGP Unlock Handoff (from RLC Power-Gating Tests)

Date: 2026-12-22
Boot (current live): `[REDACTED_UUID]`
Astra's files (`~/4700s-astra-brief/` and `/home/user/.cache/4700s-round4.XBDwQHE5/`) were left **completely untouched**.

## 1. The Exact Unlock Recipe (`target 902`)

Copy of Round 129 build tree: `/home/user/.cache/rlc-wgp-test/r129/amd/amdgpu/gfx_v10_0.c` (adds diagnostic `compute_test` targets `900`, `901`, `902`).

Running `902` (inside `amdgpu_gfx_rlc_enter_safe_mode(adev, 0)` / `amdgpu_gfx_rlc_exit_safe_mode(adev, 0)`, then `msleep(50)`):
1. `RLC_PG_CNTL`: `old | 0x8` (`0x800000` -> `0x800008`, sets `STATIC_PER_WGP_PG_ENABLE`, preserves bit 23 `0x800000`).
2. Per `(se, sa)` in `2x2` under `grbm_idx_mutex` (`gfx_v10_0_select_se_sh`):
   - `CC_GC_SHADER_ARRAY_CONFIG = 0` *(readback stayed `0xffe00000`)*
   - `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f` *(readback changed `0xffff` -> `0x1f`)*
   - `RLC_PG_ALWAYS_ON_WGP_MASK = 0x1f` *(readback changed `0x3` -> `0x1f`)*
3. `RLC_LB_ALWAYS_ACTIVE_WGP_MASK = 0x1f` *(readback changed `0x1` -> `0x1f`)*
4. `RLC_MAX_PG_WGP = 0x14` *(readback changed `0xa` -> `0x14`)*

Key control result:
- **Without `RLC_PG_CNTL |= 0x8` and `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f`** (`target 901`), `pg_aon=0x1f`, `lb_aon=0x1f`, `max_pg=0x14` stuck cleanly, **but `target 64` (SE1 SA0 WGP1) still timed out at `SPI_BUSY` (`rc=-110`).**
- **With `RLC_PG_CNTL |= 0x8` + `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f`** (`target 902`), `target 64`, `144`, `66`, `146`, `124`, `126` all **immediately passed (`rc=0`, `0x12600011`, zero errors).**

## 2. Verified Hardware Results

Logs in `/home/user/4700s-rlc-test/`:
- `run902.log`: `902` register diff + `62, 64, 144, 66, 146, 124, 126` all PASS (`rc=0`).
- `map20.log`: **20/20** paired single-wave scalar math (`report126`, `value=0x12600011`, `wrong=0`, `guard_changes=0`, `rc=0`) completed cleanly with perfect `SE0`/`SE1` symmetry:
  - `SA0 WGP0..4` (`122..130` / `142..150`) -> `sa=0, wgp=0, 1, 2, 8, 9` (note `WGP_ID` bit 3 = `8/9` for WGP3/4!)
  - `SA1 WGP0..1` (`132, 134` / `152, 154`) -> `sa=1, wgp=8, 9`
  - `SA1 WGP2..4` (`136, 138, 140` / `156, 158, 160`) -> landed on `(0,0), (0,9), (1,0)` (shifted / SA1 encoding difference)
  - Minimum **16 distinct `(se, sa, wgp)` hardware locations = 32 CUs** verified.
- `vec-single-wgp.log`: **16/16 PASS** (`wrong=0`, `missing=0`, `inconsistent=0`, `guard_changes=0`, `outside=0`, `rc=0`):
  - Single-wave vector stores (`204, 224, 206, 226`): 4/4 PASS (`pairs=32`, exact `se/sa/wgp`).
  - Single-wave vector loads (`164, 184, 166, 186`): 4/4 PASS.
  - Full **43,520-element** vector addition (`16, 64, 256, 1024` workgroups, one WGP at a time):
    - `T=3` (`SE0 SA0 WGP1`): 43,520/43,520 (`masks=0x50/0/0/0`)
    - `T=23` (`SE1 SA0 WGP1`): 43,520/43,520 (`masks=0/0/0x50/0`)
    - `T=5` (`SE0 SA0 WGP2`): 43,520/43,520 (`masks=0x500/0/0/0`)
    - `T=25` (`SE1 SA0 WGP2`): 43,520/43,520 (`masks=0/0/0x500/0`)
    - `T=11` (`SE0 SA1 WGP0`): 43,520/43,520 (`masks=0/0x5/0/0`)
    - `T=31` (`SE1 SA1 WGP0`): 43,520/43,520 (`masks=0/0/0/0x5`)
    - `T=13` (`SE0 SA1 WGP1`): 43,520/43,520 (`masks=0/0x50/0/0`)
    - `T=33` (`SE1 SA1 WGP1`): 43,520/43,520 (`masks=0/0/0/0x50`)
  - Total verified in `vec-single-wgp.log`: **348,160 / 348,160** full vector sums (+ 43,520 baseline = **391,680 / 391,680**).

## 3. Open Issue: Full-Die `target 41` Hard-Tripped Board
- Firing **`target 41`** (`0x01550155` across all 20 WGP positions, 1,024 workgroups simultaneously) caused an immediate hard drop off the network (`No route to host`) right after `STARTING_TARGET_41`.
- SMU telemetry (from `run.sh` before load):
  - `Q3_0x37` (GPU voltage): rejected (`st=0xfe`)
  - `Q3_0x36` (CPU voltage): `st=0x1, raw=0x558 (1368)`
  - `Q0_0x0C` (`query_gfxclk`): `st=0x1, raw=0x0`
- Because **16/16 single-WGP vector store/load/add tests passed**, this points toward **full-die power/rail droop (no GPU voltage ramp on C03)** OR a concurrency/memory issue on `WGP3`/`WGP4` (untested with vector-add yet).

## 4. Recommended Next Steps for Astra
1. Test `RLC_PG_CNTL |= 0x8` vs `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f` separately to see if both or only one is required.
2. Test full vector-add individually on `WGP3`/`WGP4` (`T=7, 27, 9, 29`) — **remember to mask `WGP_ID & 7` for `SA1` (`wgp=8/9`)**.
3. Ramp parallel WGP count gradually (e.g., 4 -> 8 -> 12 -> 16 -> 20 WGPs) with smaller dispatch sizes before running 1,024 groups across the full die.
4. Fold the safe `target 902` unlock into the main `amdgpu` init path once the safe active-WGP mask / power envelope is determined.
