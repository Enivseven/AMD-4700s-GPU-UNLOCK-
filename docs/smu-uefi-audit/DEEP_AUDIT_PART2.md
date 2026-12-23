# Deep Audit Part 2 — Exhaustive Trace of Every Remaining 4700S Lead

- **Workspace:** `/home/user/ai-projects/gemini-4700s-investigation/`
- **Astra's folder (`/home/user/ai-projects/amd-4700s-research/`):** Strictly read-only, untouched.
- **Synced with Astra `PROGRESS.md`:** `2026-12-14 00:18 EET`

---

## 1. Complete `C03` (`0.46.D.0`) MP1 SMN Read/Write Primitives & Mailbox Gate Audit
- **`0x000029f8(hi, lo, width)`** = `smn_read64` via MP1 1 MiB SMN aperture `0x03220038` → window `0x02c00000`.
- **`0x00002a74(hi, lo, val, width)`** = `smn_write64` via MP1 1 MiB SMN aperture `0x03220038` → window `0x02c00000`.
- Audited all **60** callers of `0x000029f8` and **48** callers of `0x00002a74` in `C03`:
  - **`Q3:0x2a` (`0x026ba4`)** = arbitrary MP1 SMN read; **`Q3:0x2b`/`0x2c` (`0x026bc8`/`0x026be0`)** = arbitrary MP1 SMN write.
  - **Dispatcher check (`0x00000ebc`–`0x00000f31`):** `Q3:0x2a/2b/2c/2d/2f` all carry `gate = 513 (0x201)` → `gate_byte = 0x02` (bit 1 = PSP hardware `DEBUG_UNLOCK`, checked against `*(0x0320fe00 + 0x264) == 0x80000000`; returns `0xfd` on retail 4700S).
  - **`Q3:0x98` (`0x026f04`)** has `gate = 0` (ungated on retail 4700S) and executes `smn_write64(0, host_arg, 0x000000ff, 2)` from inside MP1, followed by `smn_read64` (discarded). Because the written value is hardcoded to `0x000000ff`, it cannot write `0x75767570` (`0x0900b00c`), cannot sync `RLC_GTS_OFFSET`, cannot program the 16-target credit registers, and writing `0xff` to `0x0900b034` sets bits 0–7 simultaneously.

## 2. All 64 SMU Feature Callbacks (`c03-smu046d-feature-callback-pointer-pair.tsv`)
- Traced all 64 feature enable/disable callbacks (up to 4 call levels deep) in `C03` (`0.46.D.0`):
  - Indices `1, 6, 7, 11, 12, 23, 24, 25, 29` are constant `return 1` stubs (`0x1d2c8` / `0x296e0`).
  - Indices `19, 20, 37..63` are NULL.
  - **Zero** of the remaining 26 active feature callbacks touch `0x0100ae00`/`0x0100b000` (GC seg 2) or `0x0113`–`0x0114xxxx` (GC/RLC).

## 3. Complete 1,160-Byte APCB Diff (`4700S C03` vs `BC-250 P5`, SPI `0xab1000`)
- Both APCBs are exactly **1,160 bytes**; **1,148 / 1,160 bytes are byte-for-byte identical**.
- The **only 12 differing bytes** are:
  - `+0x00c..0x00d`: `UniqueApcbInstance` (`0x220b` vs `0x1c05`)
  - `+0x010`: APCB checksum (`0x42` vs `0xd8`)
  - `+0x0cd..0x0cf`: APCB build date/version after `APCB\0` (`00 11 08` vs `06 04 22`)
  - `+0x221/+0x223`, `+0x2cd/+0x2cf`, `+0x460/+0x462`: the 3 copies of UMA mode (`00` vs `01`) and UMA size (`00` vs `0x20` = 512 MiB).
- **Conclusion (APCB / ABL):** No hidden APCB token differentiates `BC-250` from `4700S` for GPU wake-up.

## 4. Exact BC-250 Wake Chain (`0x02a250`–`0x02a2b4`) vs `4700S C03`–`C0A`
BC-250's full post-prep wake chain executes:
1. `0x02a2f4`: `0x75767570` → `0x0100b00c`, set bit 0 at `0x0100b034`, wait bit 1.
2. `0x0100b004 = 1`, `0x0100b008 = 1`, `0x0100b2e0 = 0xf`, `0x0001f678(1, 0)`.
3. `0x02a9d4`: Golden TSC (`0x0115ac1c`/`0x0115ac20`) + 2 → `mmRLC_GTS_OFFSET_LSB`/`MSB` (`0x0113ede4`/`0x0113ede8`).
4. `0x02a344`: 16-target `GC`/`GFXHUB` credit writes (`0x01130800`, `0x01109dcc`, `0x01109dd4`).
5. `0x02a038(2)`: mark SMU state byte = `2`.

None of steps 1–4 exist in any archived 4700S signed SMU binary (`C03`–`C0A`).

## Exhaustive Verdict
Every unsigned surface (all 218 UEFI modules, all 10 core AMD PEI/DXE binaries, all 1,160 APCB bytes, all Setup IFR forms) and every signed `C03` SMU surface (all 1,166 functions, all 64 feature callbacks, all `Q0`–`Q4` mailbox handlers, all 60+48 `smn_read64`/`smn_write64` callers, and the gate dispatcher) has now been traced to completion. **No legitimate, flashable BIOS/APCB/SMU-mailbox path exists to wake the 4700S graphics core.**
