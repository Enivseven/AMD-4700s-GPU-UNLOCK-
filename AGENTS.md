# AGENTS.md — AI Assistant Context & Guardrails

This file is designed so any AI coding/research assistant can quickly gain accurate context on the **AMD 4700S (`1002:13fd`) integrated RDNA1 GPU bring-up** without wasting context window or repeating dangerous/dead-end experiments.

## 1. Current Ground Truth (as of Round 133)

- **Hardware:** AMD 4700S Desktop Kit (Cyan Skillfish / Ariel-family APU, RDNA1 integrated GPU PCI ID `1002:13fd`, 2 SE × 2 SA × 5 WGP = 20 WGP locations / up to 40 CUs). No onboard video out; requires discrete PCIe GPU for display.
- **OS / Kernel tested:** Fedora 44, Linux `6.19.10-300.fc44.x86_64`.
- **Proven milestone:** **ALL 20 WGP locations verified** in `driver/astra-rounds/ROUND133.md`:
  - Individual single-WGP tests (16/64/256/1024 workgroups): `20 × 43,520 = 870,400` verified vector sums.
  - Parallel ramp (`304/308/312/316/320` -> 4/8/12/16/20 distinct WGPs simultaneously, 4/8/16/32 workgroups): `9,600` verified sums (`target 320` returned `0x03070307` per SE, 0 errors, fence 209).
  - Total Round 133 verified sums: **880,000 / 880,000** (excluding probe baseline).
- **Important nuance:** Round 133 selected **one bit per WGP** (even bits). It certifies all 20 WGP locations, NOT yet both CU halves simultaneously (40 CUs), NOT sustained 1,024-group full-die load, and NOT userspace OpenCL/Vulkan/3D.

### BIOS Mod Ground Truth (`bios/`)
| Item | Value |
|---|---|
| Stock official C03 size & SHA-256 | `16,777,216 B` / `a64569287b437b798700c3d53376d0749e655dd6b4c12952c0fa9ec206b7a923` |
| Clean patched `C03-256MB-UMA-13fd.bin` SHA-256 | `03edc3142b4f67f644aa59d809c4301cd37503e74ba06db4732b566265b085cc` |
| NVRAM (`0x000000–0x01ffff`) | Byte-identical to stock C03 (zero board variables) |
| Exact 7 modified bytes | `0xab1010: 42->40`, `0xab1460: 00->01`, `0xab1462: 00->01`, `0xe2a2da: 75->eb`, `0xe308f6: 0f->90`, `0xe308f7: 94->90`, `0xe308f8: c1->90` |

### C03 Runtime SMU Wake & Telemetry (`smu-wake/`)
| Item | Observed Result |
|---|---|
| Wake sequence | Volatile gate -> `Q3 0x1B [3]` -> write `0x0900B00C=0x75767570` -> handshake `0x0900B034 |= 1` (check `ack & 2`) -> `0x0900B004=1`, `0x0900B008=1`, `0x0900B2E0=0xf` -> golden TSC -> credit loop `0..15` (`0x01130800`, `0x01109DCC/DD4/DD8`) |
| Fabric state after wake (Rounds 74–75) | `EA_LINK_BUSY=0`, `GUS_LINK_BUSY=0`, GUS credits `0x3f3fff`, GCEA credits `0x3f3f3f4f`, IC PRIME `CP_PFP_IC_OP_CNTL=0x22` |
| `Q3 0x36` (CPU voltage) | Works (`st=0x1`, `raw=0x558` / `1368`) |
| `Q3 0x37` (GPU voltage) | **Rejected** (`st=0xfe`) |
| `Q0 0x0C` (`query_gfxclk`) | Returns `st=0x1`, `raw=0x0` |
| PCB VRM hardware | ON `NCP302045` (45 A) stages + `NCP81022` controller populated; `TP_APU_VDDCR_GFX_RUN_B` measured ~0.7–0.8 V at boot |

### RLC WGP Wake Unlock (`driver/rlc-wgp-wake/`, `driver/astra-rounds/round132.patch`, `round133.patch`)
Applied via host **`WREG32_SOC15`** inside `amdgpu` (no SMU/PSP exploit needed for this step):
| Register | Before | After (`target 902` / `mode 913`) |
|---|---:|---:|
| `RLC_PG_CNTL` | `0x800000` | `0x800008` (`\|= 0x8`, `STATIC_PER_WGP_PG_ENABLE_MASK`) |
| `SPI_PG_ENABLE_STATIC_WGP_MASK` (2×2 SE/SA) | `0xffff` | `0x1f` |
| `RLC_PG_ALWAYS_ON_WGP_MASK` (2×2 SE/SA) | `0x3` | `0x1f` |
| `RLC_LB_ALWAYS_ACTIVE_WGP_MASK` | `0x1` | `0x1f` |
| `RLC_MAX_PG_WGP` | `0xa` | `0x14` |
| `CC_GC_SHADER_ARRAY_CONFIG` (2×2 SE/SA) | `0xffe00000` | written `0` (readback stayed `0xffe00000`) |

> Note: `amdgpu_gfx_rlc_enter_safe_mode(adev, 0)` reported `safe=0` in Round 132/133 (the helper declines entry if clock-gating capability flags are clear), so safe-mode entry itself is unconfirmed — verify readbacks directly.

### Round 133 Selection Bit Mapping (`GENMASK(19, 0)`)
Do **not** use `GENMASK(9, 0) | GENMASK(25, 16)` (causes SA1 aliasing). Use **contiguous per-engine bits `0..19`**:
- Even bits `0, 2, 4, 6, 8, 10, 12, 14, 16, 18` -> raw `(SA << 4) | WGP_ID` values:
  **`0, 1, 2, 8, 9, 16, 17, 18, 24, 25`** (identical on both SE0 and SE1).
- Never merge `WGP_ID` 8 and 9 with 0 and 1 (do not blindly mask `& 7` when auditing raw location uniqueness!).

---

## 2. Hard Safety Rules & Known Traps (DO NOT REPEAT)

1. **DO NOT flash the Dec 11 APCB selector `0x016A=1` mod.** No confirmed POST; coincided with a no-video brick requiring external SPI recovery.
2. **DO NOT use low UMA placement** (`0xab1460=0`). It previously broke GRUB memory allocation. Always use high UMA (`0xab1460=1`).
3. **DO NOT probe unverified SMN addresses with `sec_smn_read32`.**
   - `0x0113bxxx` is Xtensa-local addressing (reads `0` through `sec_smn_read32`).
   - Probing unmapped `0x0913b10c` **permanently wedged SMU Queue 3** until a cold power cycle.
4. **DO NOT re-enable old `target 41`** (all 20 WGPs simultaneously × 1,024 workgroups) without GPU voltage/clock control — it hard-dropped the board off the network.
5. **Monitor CPU thermals!** CPU `Tctl` hit **`103.125 °C`** during Round 133 module compilation; no VRM temperature sensor exists on the 4700S.
6. **Avoid repeated `rmmod`/`insmod` cycles of `amdgpu.ko` on the same boot** — delayed power-profile errors during a 3rd reload previously hard-froze the machine.
7. **Always run `sync` immediately after building `amdgpu.ko`** and verify `modinfo -F vermagic` — hard crashes leave unflushed `.ko` files corrupt on Btrfs.
8. **Userspace early-return sites (do NOT blindly remove without fixing lifetime/isolation):**
   - `amdgpu_drv.c:2458–2470` (returns before `drm_dev_register`)
   - `amdgpu_device.c` lines `3076`, `3352`, `5011` (short-circuits init)

---

## 3. Recommended Reading Order for AI Assistants

Read in this order to build accurate mental state with minimal tokens:
1. `README.md` — status summary & map
2. `docs/STEP_BY_STEP_GUIDE.md` — gradual end-to-end reproduction procedure
3. `docs/ARCHITECTURE_AND_TIMELINE.md` — technical evolution across all 5 phases
4. `driver/astra-rounds/ROUND133.md` and `driver/astra-rounds/ROUND132.md` — latest verified state
5. `driver/rlc-wgp-wake/HANDOFF_FOR_ASTRA.md` — original `target 902` wake breakthrough
6. `driver/astra-rounds/round133.patch`, `driver/astra-rounds/round132.patch`, `driver/rlc-wgp-wake/rlc-wgp-wake.patch` — exact code diffs
7. `smu-wake/wake_credits_driver.py` and `bios/patch_c03_uma256.py` — exact runtime wake & BIOS patcher

> **Context-window tip:** Only search/grep `docs/PROGRESS.md` (~795 KB), `docs/SMU_PSP_ANALYSIS.md` (~380 KB), and `driver/latest-amdgpu-source/gfx_v10_0.c` (~634 KB) selectively rather than loading them whole.

---

## 4. Ranked Next Experiments

1. **Ablate `mode 913`:** Test `911` (`RLC_PG_CNTL |= 0x8` only), `912` (`SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f` only), and `910` (neither) on separate fresh boots to isolate the minimal required write set.
2. **Test both CU halves per WGP (40 CUs):** Run safe single-WGP tests using odd/paired selection bits in the contiguous 20-bit layout.
3. **Investigate C03 GPU voltage / clock control:** Examine why `Q3_0x37` rejects (`0xfe`) and `Q0_0x0C` returns `0` (check `docs/SMU_PSP_ANALYSIS.md` and `docs/smu-uefi-audit/`).
4. **Ramp parallel workgroup count above 32** (while logging CPU `Tctl` and checking rail stability) to establish the safe compute envelope.
5. **Userspace `/dev/dri/renderD*` + 3D GFX ring + PRIME render offload:** Validate GPUVM isolation, IRQ teardown, reset behavior, then expose standard render nodes and bring up the GFX ring so apps can run with `DRI_PRIME=1`.
