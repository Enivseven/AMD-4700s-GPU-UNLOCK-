# AMD 4700S GPU Bring-Up — Gradual Step-by-Step Guide

This guide walks through **every stage in order** to go from a stock AMD 4700S Desktop Kit to **all 20 integrated RDNA1 WGP locations executing verified compute shaders** on Linux.

Each stage has a **Checkpoint** so you can verify you succeeded before moving to the next stage.

> **Important scope note:** This is an active research bring-up. Stages 1–4 are verified on hardware using a **private kernel diagnostic compute queue**. Full userspace OpenCL/ROCm/Vulkan (`/dev/dri/renderD*`), the 3D GFX ring, and GPU voltage/clock scaling are **Stage 5** (open work).

---

## Stage 0 — Hardware, Cooling & Recovery Prep

Before changing anything on the board:

### What you need
- **AMD 4700S Desktop Kit** running (or downgraded/ready to flash to) official **C03** firmware.
- **Discrete PCIe GPU** for display output (the 4700S has no onboard video ports).
- **Linux installation** (verified on Fedora 44, kernel `6.19.10-300.fc44.x86_64`, with kernel headers, GCC, Python 3, LLVM/clang for shader assembly if rebuilding shaders).
- **External SPI flash programmer + clip/socket** (e.g., CH341A or RP2040 `serprog` with verified 3.3 V wiring; remember the flash chip is a 3 V 16 MiB part such as Winbond `W25Q128JV` / `W25Q128.V` — never backfeed or power both programmer and motherboard at once).
- **Adequate CPU cooling** — verify fan and heatsink seating before compiling kernels or running GPU tests!
  > ⚠️ During Round 133 module compilation, CPU `Tctl` briefly peaked at **`103.125 °C`**. No VRM sensor is exposed on the 4700S. Always watch temperatures.
  > ⚠️ **Fan-header warning:** Power high-current server fans **directly from the PSU**, not from motherboard fan headers—stalling a high-draw server fan on a board header can overload and blow onboard regulators (such as U6).

### Checkpoint 0 — Back up your board's SPI flash
1. Make **two independent full 16 MiB reads** of your chip:
   ```bash
   sha256sum read1.bin read2.bin
   ```
2. Require **exact 16,777,216 bytes** and **identical SHA-256** on both reads before touching the BIOS. Store those backups safely offline (do **not** commit your personal board backup to git—it contains your NVRAM).

---

## Stage 1 — BIOS Mod (C03 + 256 MiB High UMA + PCI `1002:13fd`)

### Why this is needed
Stock 4700S firmware hides the integrated GPU behind a dummy PCI identity and reserves 0 MiB of UMA memory. Two small patches fix this:
1. **NBIO PEI bypass (4 bytes)** — exposes the GPU as **`1002:13fd`**.
2. **APCB high UMA config + checksum (3 bytes)** — reserves **256 MiB high UMA** (`0xab1460=0x01`, `0xab1462=0x01`, checksum `0xab1010=0x40`).

### Exact 7-byte patch

| Offset | Stock | Patched | Purpose |
|---|---:|---:|---|
| `0xab1010` | `0x42` | `0x40` | APCB checksum |
| `0xab1460` | `0x00` | `0x01` | UMA mode = 1 (high UMA) |
| `0xab1462` | `0x00` | `0x01` | UMA size = 1 (256 MiB) |
| `0xe2a2da` | `0x75` | `0xeb` | NBIO PCI exposure (`jnz` -> `jmp`) |
| `0xe308f6` | `0x0f` | `0x90` | NBIO PCI exposure (`setz cl` -> `nop`) |
| `0xe308f7` | `0x94` | `0x90` | NBIO PCI exposure (`nop`) |
| `0xe308f8` | `0xc1` | `0x90` | NBIO PCI exposure (`nop`) |

### Steps
1. Patch your verified official stock **C03** image (SHA-256 `a64569287b437b798700c3d53376d0749e655dd6b4c12952c0fa9ec206b7a923`):
   ```bash
   python3 bios/patch_c03_uma256.py /path/to/stock-C03.fd bios/C03-256MB-UMA-13fd.bin
   ```
   Expected output SHA-256:
   ```text
   03edc3142b4f67f644aa59d809c4301cd37503e74ba06db4732b566265b085cc
   ```
   *(See [`bios/README.md`](../bios/README.md) for full details. Note: if you want to keep your own NVRAM, apply those same 7 bytes at offsets `>= 0xab1010` to your `read1.bin` after verifying the original bytes match the `Stock` column above.)*
2. Flash and verify readback (`VERIFIED`).
3. Reboot into Linux.

> ❌ **Do NOT flash the Dec 11 APCB selector `0x016A = 1` experiment.** That image had no confirmed same-board POST and coincided with a no-video recovery event. It is intentionally omitted from this repo.

> ⚠️ **Low UMA warning:** Setting UMA mode to **low** UMA previously broke GRUB memory allocation. Always use **high UMA** (`0xab1460 = 0x01`).

### Checkpoint 1 — Confirm PCI ID and UMA
```bash
lspci -nn | grep -i 13fd
```
You should see the integrated AMD GPU at **`0000:01:00.0`** with PCI ID **`1002:13fd`**. System RAM should show ~256 MiB reserved for high UMA compared to stock C03.

---

## Stage 2 — Runtime C03 SMU Wake & Fabric Credits

### Why this is needed
Even after Stage 1 exposes `1002:13fd`, the GPU's fabric links remain busy and its hardware IP discovery header reads all `0xFF` until the C03 SMU executes the wake handshake and programs fabric credits. We do this **purely in RAM at runtime** (no SMU/PSP firmware flash required).

### What [`smu-wake/wake_credits_driver.py`](../smu-wake/wake_credits_driver.py) does
1. Opens the volatile C03 secure SMN gate using `C03VolatileUnlocker` (from `scripts/run_c03_runtime_unlock.py`).
2. Sends stock `Q3 0x1B` with arg `[3]`.
3. Performs the hardware handshake:
   - writes `0x75767570` to `0x0900B00C`
   - sets bit 0 of `0x0900B034` and checks acknowledgement bit 1 (`ack & 2`)
   - writes `0x0900B004 = 1`, `0x0900B008 = 1`, `0x0900B2E0 = 0xf`
4. Reads golden TSC (`0x0115AC1C` / `0x0115AC20`) and writes `low+2` / `high` to `0x0113EDE4` / `0x0113EDE8`.
5. Loops `target = 0..15` via `0x01130800` and programs fabric credit fields at `0x01109DCC`, `0x01109DD4`, `0x01109DD8`.

### Steps
Run on a **fresh boot** (before binding a patched `amdgpu.ko`):
```bash
sudo python3 smu-wake/wake_credits_driver.py
sudo install -D -m 0644 smu-wake/ip_discovery.bin /lib/firmware/amdgpu/ip_discovery.bin
sudo install -D -m 0644 smu-wake/cyan_skillfish_gpu_info.bin /lib/firmware/amdgpu/cyan_skillfish_gpu_info.bin
```
Or use the combined wrapper (omit `AMDGPU_MODULE` if you only want Stage 2 right now):
```bash
AMDGPU_MODULE=/path/to/your/built/amdgpu.ko ./smu-wake/run.sh
```

> **Note:** `wake_credits_driver.py` uses portable relative imports? Check line 10 of `smu-wake/wake_credits_driver.py` — after sanitization it references `/home/user/...`. Either run it from inside `smu-wake/` with `PYTHONPATH=.:./scripts` or update `sys.path` to use `Path(__file__).parent`. See [`smu-wake/README.md`](../smu-wake/README.md).

### Checkpoint 2 — Confirm wake completed
You should see:
- `gate status=0x1 ...`
- `stock Q3 0x1B: status=0x1 ...`
- `handshake ack ...` (with bit 1 set)
- `credit target 0 complete` through `credit target 15 complete`
- `alive=True`

Later driver init (Rounds 74–75) confirmed this clears `EA_LINK_BUSY: 1 -> 0` and `GUS_LINK_BUSY: 1 -> 0`, with GUS credits `0x3f3fff` and GCEA credits `0x3f3f3f4f`.

---

## Stage 3 — Patched `amdgpu` Driver & First Compute Shaders (Rounds 1–130)

### Why stock `amdgpu` isn't enough yet
The 4700S `1002:13fd` requires:
- Donor `ip_discovery.bin` + `cyan_skillfish_gpu_info.bin` (`discovery=2 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1`).
- Fabric/view programming + temporary TCC window during PFP instruction-cache `PRIME` (Rounds 74–75 — `CP_PFP_IC_OP_CNTL` reached `0x22`).
- Compute-only path keeping GFX halted (`async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3`).
- KIQ + MEC compute queue mapping, separate `VMID 7` GPUVM isolation, DRM scheduler integration, and a persistent diagnostic sysfs hook (`compute_test`).

### Key milestones achieved across `driver/astra-rounds/`
- **Rounds 74–75:** Both link-busy bits cleared (`EA_LINK_BUSY=0`, `GUS_LINK_BUSY=0`) and **IC PRIME succeeded**.
- **Rounds 92–94:** KIQ wrote `0xDEADBEEF`, compute queue wrote `0x9300CAFE`, and the **first real compute shader** passed on 32 lanes with zero faults.
- **Rounds 105–107:** Both shader engines (`SE0` and `SE1`) passed repeatedly (`896/896` results) using narrow `0x1/0x1` masks.
- **Rounds 109–130:** Persistent `amdgpu` binding (`prime_compute_bind`), DRM scheduler, `VMID 7` page tables, **1,088,000 verified vector sums on WGP0**, while **WGP1/WGP2 still timed out at `SPI_BUSY`**.

### Building the latest patched `amdgpu.ko`
The 17 modified files from Round 133 are in [`driver/latest-amdgpu-source/`](../driver/latest-amdgpu-source/), along with a full unified diff (`round133-vs-cyan2-base.patch`).

1. Start from the matching kernel's `drivers/gpu/drm/amd/` source tree (tested on Fedora 44 `6.19.10-300.fc44.x86_64`).
2. Overlay the 17 files from `driver/latest-amdgpu-source/` into `drivers/gpu/drm/amd/amdgpu/`.
3. Build `amdgpu.ko` out-of-tree against your running kernel headers, then **always run `sync`** and verify `modinfo -F vermagic amdgpu.ko` before loading (prevents corrupt modules after a hard crash or power loss).
4. Load with diagnostic compute-bind parameters (see [`driver/astra-rounds/ROUND132.md`](../driver/astra-rounds/ROUND132.md) and [`driver/astra-rounds/ROUND133.md`](../driver/astra-rounds/ROUND133.md)):
   ```bash
   sudo modprobe amdgpu || true
   sudo rmmod amdgpu || true
   sudo insmod ./amdgpu.ko \
     discovery=2 dc=0 fw_load_type=0 \
     ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 \
     async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 \
     prime_compute_bind=1 prime_wide_mqd=1
   ```
   *(Check exact module parameter names in `driver/latest-amdgpu-source/gfx_v10_0.c` and the round runner scripts in `driver/astra-rounds/` for your target round.)*

> ⚠️ **Stability tip:** Avoid loading/unloading `amdgpu.ko` repeatedly on the same boot. If a run fails or leaves a queue active, do a clean reboot before trying again.

### Checkpoint 3 — Confirm baseline compute passes
On a healthy binding, submitting target `0` to `compute_test` runs the baseline vector-add workload on the probed mask and returns `rc=0` with clean fence completion and zero guard changes.

---

## Stage 4 — RLC WGP Wake Unlock & Verifying All 20 WGP Locations

### The breakthrough (`target 902` -> Round 132/133 `mode 913`)
Why did WGP1 and WGP2 stall at `SPI_BUSY` with zero waves in Rounds 109–130?
The RLC power-gating registers were still holding non-WGP0 workgroup processors gated/static-masked. Writing them via standard **host `WREG32_SOC15`** inside `amdgpu` (no SMU exploit needed for this step!) immediately woke the sleeping WGPs:

| Register | Before | After (`target 902` / `mode 913`) |
|---|---:|---:|
| `RLC_PG_CNTL` | `0x800000` | `0x800008` *(sets bit 3 `STATIC_PER_WGP_PG_ENABLE`, preserves bit 23)* |
| `SPI_PG_ENABLE_STATIC_WGP_MASK` (per SE/SA) | `0xffff` | `0x1f` |
| `RLC_PG_ALWAYS_ON_WGP_MASK` (per SE/SA) | `0x3` | `0x1f` |
| `RLC_LB_ALWAYS_ACTIVE_WGP_MASK` | `0x1` | `0x1f` |
| `RLC_MAX_PG_WGP` | `0xa` | `0x14` |
| `CC_GC_SHADER_ARRAY_CONFIG` (per SE/SA) | `0xffe00000` | written `0` (readback stayed `0xffe00000`) |

> **Important control result:** Setting `pg_aon=0x1f`, `lb_aon=0x1f`, and `max_pg=0x14` **without** `RLC_PG_CNTL |= 0x8` and `SPI_PG_ENABLE_STATIC_WGP_MASK = 0x1f` (`target 901`) still timed out at `SPI_BUSY` (`rc=-110`).

### The second key discovery (Round 133): Contiguous 20-bit selection mask!
In our earlier `map20.log` (which used `GENMASK(9,0) | GENMASK(25,16)`), `SA1 WGP2..4` aliased back onto other locations.

In **Round 133**, switching the MQD and dispatch mask to **contiguous per-engine bits `0..19`** (`GENMASK(19, 0)`) mapped **all 10 distinct raw locations per engine** cleanly with **zero aliasing**:

| Per-Engine Even Bit | Observed Raw `(SA << 4) | WGP_ID` (both SE0 & SE1) |
|---:|---:|
| bit 0 | `0` |
| bit 2 | `1` |
| bit 4 | `2` |
| bit 6 | `8` *(note bit 3 set!)* |
| bit 8 | `9` *(note bit 3 set!)* |
| bit 10 | `16` |
| bit 12 | `17` |
| bit 14 | `18` |
| bit 16 | `24` |
| bit 18 | `25` |

### Verified Round 133 results
- Write `913` once per binding to `compute_test` to apply the wake policy (`driver/astra-rounds/round133.patch`).
- Run odd targets `1, 3, 5, ..., 39` (one WGP location at a time, `16/64/256/1024` workgroups):
  - **20 / 20 distinct `(SE, raw_code)` locations PASSED** — **`20 × 43,520 = 870,400`** verified vector sums!
- Run the safe parallel ramp (`304 -> 308 -> 312 -> 316 -> 320` = `4, 8, 12, 16, 20` distinct WGPs simultaneously, `4/8/16/32` workgroups):
  - `304` (4 WGPs): PASS (`se0=0x10001 se1=0x10001`, 1,920 sums)
  - `308` (8 WGPs): PASS (`se0=0x30003 se1=0x30003`, 1,920 sums)
  - `312` (12 WGPs): PASS (`se0=0x70007 se1=0x70007`, 1,920 sums)
  - `316` (16 WGPs): PASS (`se0=0x1070107 se1=0x1070107`, 1,920 sums)
  - `320` (20 WGPs): PASS (`se0=0x3070307 se1=0x3070307`, 1,920 sums, fence 209, 0 errors)
- **Grand total verified in Round 133:** **`880,000 / 880,000`** vector sums (excluding probe baseline).

### Checkpoint 4 — Independently audit your logs
Run `driver/astra-rounds/round133-audit.py` in the directory containing your `round133-target-*.log` files. It verifies all 20 distinct `(SE, raw_code)` pairs and confirms the exact `880,000` sum count.

> ⚠️ **Do NOT fire old `target 41`** (1,024 workgroups across all 20 WGPs at once). It is disabled in Round 132/133 because it hard-dropped the 4700S off the network in earlier testing.

---

## Stage 5 — Where to Go From Here (Open Work)

Everything needed to continue the research is in this repository. Highest-value next steps:

1. **Isolate the exact minimal wake register(s):** Test `mode 911` (`RLC_PG_CNTL` only), `mode 912` (`SPI_PG_ENABLE_STATIC_WGP_MASK` only), and `mode 910` (neither — shared writes only) on separate fresh boots against the WGP1 vector control.
2. **Verify both CU halves per WGP (40 CUs total):** Round 133 tested one bit per WGP (`even` bits). Test both halves / paired selection safely to certify physical CU count.
3. **Solve C03 GPU voltage & clock control:** Currently `Q3_0x37` (GPU voltage) returns `st=0xfe`, `Q0_0x0C` (`query_gfxclk`) returns `0`, and `TP_APU_VDDCR_GFX_RUN_B` sits around `0.7–0.8 V` at boot (the 4700S PCB *does* populate ON `NCP302045` 45 A stages + `NCP81022` controller!). Unlocking proper GFX voltage/clock ramp will be critical for sustained heavy full-die load.
4. **Map the exact thermal/power envelope:** Check CPU cooler seating, ramp parallel workgroup counts gently above 32 groups, and avoid unguarded 1,024-group full-die blasts until voltage control is understood.
5. **Enable userspace `/dev/dri/renderD*`:** Currently `amdgpu_drv.c` returns early before `drm_dev_register`, and `amdgpu_device.c` short-circuits initialization at three sites (documented in `driver/astra-rounds/ROUND132.md`). Normal GPUVM isolation, scheduler lifetime, IRQ teardown, and reset handling need to be validated before exposing standard render nodes to ROCm / OpenCL / Mesa.
6. **Enable the 3D GFX ring & PRIME display offload:** Once the GFX (3D) queue and `/dev/dri/renderD*` work, Linux PRIME render offload (`DRI_PRIME=1`) lets the 4700S integrated GPU render games/apps and hand frames over PCIe to a discrete card (e.g., GT 710 on `nouveau`) for HDMI/DP video out.
