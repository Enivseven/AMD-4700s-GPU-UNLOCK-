# AMD 4700S Integrated GPU Bring-Up

Open research, BIOS patcher, runtime SMU wake scripts, patched `amdgpu` driver source, and step-by-step documentation for bringing up the disabled integrated **Cyan Skillfish RDNA1 GPU (`1002:13fd`)** inside the **AMD 4700S Desktop Kit**.

## Current Status (Verified on Real Hardware)

**Quake II ran on the 4700S GPU at 27.1 FPS over a 45-second sample.** The 320×240 Outer Base demo test completed 1,401 frames and 2,395 graphics submissions with movement, firing and SDL audio enabled. [Launcher test and limits](docs/COMPUTE_REPEAT.md#round-388--quake-ii-with-sound-and-input) · [First run](docs/COMPUTE_REPEAT.md#round-386--quake-ii-on-the-4700s)

![Outer Base on the 4700S](docs/quake2-386.png)

**vkQuake ran on the 4700S GPU for 1,800 gameplay frames at 27.30 FPS** in a 320×240 test capped at 30 FPS. All 2,301 graphics submissions completed. A separate 90-frame desktop run averaged 29.34 FPS. These tests used an experimental driver and a modified game. A later play session hung the board after 3,437 recorded frames. This driver is still experimental. [Test details and limits](docs/COMPUTE_REPEAT.md#round-382--1800-vkquake-gameplay-frames-on-the-4700s) · [Cross-board comparison](docs/COMPUTE_REPEAT.md#round-378--native-vkquake-level-and-movement-on-the-4700s)

![vkQuake on the 4700S GPU](docs/quake382.png)

**The 4700S rendered eight textured Vulkan frames through an experimental buffer-based texture path.** All 98,304 pixels matched native rendering on the BC-250. The CPU filled the source image. Native texture sampling on the 4700S remains unresolved. [Captured frames and limitations](docs/COMPUTE_REPEAT.md#rounds-232-and-233-textured-frames-on-the-4700s)

![4700S textured cube frames](docs/frames233.png)

**4700S Vulkan inference classified 1,724 of 1,797 handwritten digits correctly (95.94%).** All predictions matched the CPU. The interactive Dungeon Crawl Stone Soup check also passed with a custom Vulkan terminal renderer. SqueezeNet remains unresolved. Avoid the pooling runs. [Results](docs/COMPUTE_REPEAT.md#rounds-214-and-215-4700s-handwritten-digit-inference) · [Classifier source](tools/digits215/README.md)

**Round 201 reached three verified vitetris frames on the 4700S before a GPU fault.** Hardware gameplay remains unstable. [Game and containment results](docs/COMPUTE_REPEAT.md#round-201-vitetris)

**Round 200 verified hardware texture sampling on the 4700S.** A device-specific RADV workaround produced 32 textured frames matching the BC-250 byte for byte. [Results and driver patch](docs/COMPUTE_REPEAT.md#round-200-hardware-texture-sampling)

![Textured cube rendered by the 4700S](docs/texture200.png)

**Round 199 ran on the 4700S.** Native compute and graphics, AI inference, the depth cube and Lane Shift passed. Normal cleanup returned the module reference count to zero. Recovery from a fault remains unverified. The original sampled-image launchers remain disabled. [Scope and limitations](docs/COMPUTE_REPEAT.md#round-199-fault-containment)

**Round 196 reproduced the sampled-image fault without a GPU texture upload.** The layout transition completed before the fault. [Results and address comparison](docs/COMPUTE_REPEAT.md#round-196-cpu-filled-sampled-image)

**Round 195 hit a GPU page fault in the sampled-texture test.** The previous cube used a storage buffer for its tile. [Fault details and follow-up tests](docs/COMPUTE_REPEAT.md#round-195-sampled-texture-fault)

**Round 194 verified a rotating 3D cube with hardware depth testing.** All 32 images matched the BC-250 at two pacing settings. [Test and controls](docs/COMPUTE_REPEAT.md#round-194-rotating-cube-and-hardware-depth)

![4700S cube readback](docs/cube194.gif)

**Round 193 passed Vulkan graphics and AI inference with `DRI_PRIME=1`.** The 4700S rendered all 32 Lane Shift frames pixel-for-pixel like the BC-250. Both headless runs cleared eight waves. The board owner also confirmed that Lane Shift works in a desktop window. [Readbacks, test details and limits](docs/COMPUTE_REPEAT.md#round-193-vulkan-graphics-and-inference)

![Lane Shift on the 4700S](docs/lane193.png)

**Round 192 reproduced the draw timeout without a clear or image copy.** AI inference and 32 headless game frames passed again. [Graphics test and next experiment](docs/COMPUTE_REPEAT.md#round-192-draw-without-attachment-clear)

**Round 191 verified both Vulkan queues on one 4700S driver binding.** With `DRI_PRIME=1`, AI inference and 32 headless game frames passed on compute. Graphics completed a buffer update, then timed out during the clear and readback test. [Results and limits](docs/COMPUTE_REPEAT.md#round-191-vulkan-compute-and-graphics-together)

**Round 190 passed regular-user graphics and compute command submission.** Vulkan selected the 4700S with `DRI_PRIME=1` and exposed a graphics queue. The first draw timed out before pixel verification. [Results and next tests](docs/COMPUTE_REPEAT.md#round-190-regular-user-graphics-submission)

**Round 188 passed the kernel graphics queue test on the 4700S.** The GPU executed a graphics command buffer and delivered its completion interrupt. That build exposed only compute to applications. [Test results](docs/COMPUTE_REPEAT.md#round-188-graphics-queue-execution)

**Round 180 passed as a regular user.** With the experimental driver loaded, one selected account ran Vulkan AI inference and all 32 headless game frames through `DRI_PRIME=1`. [Results and limits](docs/COMPUTE_REPEAT.md#round-180-regular-user-vulkan-offload)

[Graphics queue validation](docs/COMPUTE_REPEAT.md#graphics-queue-validation) passed on the BC-250 reference. The 4700S draw remains unverified.

**Round 179 verified Vulkan compute offload with `DRI_PRIME=1`.** The 4700S ran the trained steering network and rendered a verified 32-frame Lane Shift replay through a local RADV build. Round 179 used an administrator-only kernel binding. That run used compute only. [Watch the replay](docs/lane179.png) · [Results and build](docs/COMPUTE_REPEAT.md#round-179--vulkan-compute-with-dri_prime)

**Round 178 ran trained neural inference through native AMDGPU command submission.** Three GPU dispatches matched 1,536 FP32 reference values and 32 steering decisions on each of two builds. The client requires administrator access. Stock Mesa disables this chip’s compute queue. [Test, patch and limits](docs/COMPUTE_REPEAT.md#round-178--neural-inference-through-native-amdgpu)

**Round 177 verified native AMDGPU command submission.** A user command wrote the correct value and completed its fence on the 4700S compute queue. Vulkan still stops during device discovery. [Patch, test and limits](docs/COMPUTE_REPEAT.md#round-177--native-compute-queue-submission)

**Round 176 verified native AMDGPU buffer allocation and PRIME sharing with Nouveau.** Mesa recognized the AMDGPU node. That build exposed memory operations only. [Driver patch, tests and limits](docs/COMPUTE_REPEAT.md#round-176--native-amdgpu-memory-and-prime-sharing)

**Round 175 ran a trained steering model and textured Lane Shift on the 4700S.** The custom client selected the GPU with `DRI_PRIME=1` and cleared all eight waves. Standard Mesa Vulkan support remains open. [Run the demo and see the limits](docs/COMPUTE_REPEAT.md#round-175--neural-steering-and-device-selection)

![Lane Shift controlled by the 4700S steering network](docs/prime175.png)

**Round 174 verified all 108 textured frames through three client exits.** The observer received 400 consecutive heartbeats. This run used normal pacing throughout. [Replay results and comparison](docs/COMPUTE_REPEAT.md#round-174--three-normal-paced-replays)

**Rounds 172–173 verified 42 textured frames and four clean test-client closes** with workload profile requests disabled for the diagnostic driver. The remote observer received all 580 heartbeat samples across two runs. The earlier freeze remains unexplained. [Patch and results](docs/COMPUTE_REPEAT.md#rounds-172173--client-close-and-idle-checks)

**Round 171 added remote heartbeat logging.** A second machine recorded all 32 samples during an idle test. The cause of the freeze remains open. [Diagnostics and limits](docs/COMPUTE_REPEAT.md#round-171--freeze-diagnostics)

**Round 170 recorded 108 matching frames across three headless replays.** A freeze was reported with the monitor still on. The next boot detected an unclean shutdown. Only 103 kernel completion records survived, so stability remains unresolved. [Evidence and limits](docs/COMPUTE_REPEAT.md#round-170--repeated-replay-and-interrupted-capture)

**Round 169 reached 6.30 FPS for a 12-frame textured burst.** The driver automatically restored the normal cooldown and the next 24 frames ran at 3.51 FPS. All 36 frames matched. [Timing and limits](docs/COMPUTE_REPEAT.md#round-169--bounded-texture-trial)

**Round 168 improved textured Lane Shift from 2.75 to 3.52 FPS** in a 36-frame headless replay. All frames matched the earlier capture. [Replay instructions and timing](docs/COMPUTE_REPEAT.md#round-168--textured-replay-timing)

**Round 167 brought textures into Lane Shift.** The 4700S rendered 36 frames in a headless game run with scripted steering. All 442,368 GPU pixels matched the reference. [Controls and results](docs/COMPUTE_REPEAT.md#round-167--textured-lane-shift)

![Lane Shift with animated ship and obstacle textures](docs/lane167.png)

**Round 166 passed on the 4700S.** The compute shader sampled an uploaded texture and rendered two overlapping panels. All 319,488 pixels across 26 test frames matched the CPU reference. [Test results and limits](docs/COMPUTE_REPEAT.md#round-166--texture-sampling-on-the-4700s)

![Two rotating textured panels rendered on the 4700S](docs/texture166.png)

**Round 165 verified the interactive game loop with synthetic keyboard input.** The first 96 frames ran at 10.67 FPS in headless mode. The game then returned to normal pacing. [Controls, timing and test limits](docs/COMPUTE_REPEAT.md#round-165--interactive-motion-and-automatic-fallback)

**Round 164 completed eight waves at 10.87 FPS without cooling breaks.** The 96-frame headless run lasted 8.74 seconds. [Recording, timings and limits](docs/COMPUTE_REPEAT.md#round-164--uninterrupted-faster-replays)

![Continuous Lane Shift replay](docs/course-live.png)

**Round 163 verified a continuous eight-wave replay at normal pacing.** All 96 frames matched in 24.65 seconds without cooling breaks. [Measurements and monitor timing](docs/COMPUTE_REPEAT.md#round-163--continuous-eight-wave-replay-at-normal-pacing)

**Round 162 verified all eight Lane Shift waves at two speeds.** The faster headless replay reached 10.86–10.87 FPS in four short sections separated by cooling pauses. [Frame checks and limits](docs/COMPUTE_REPEAT.md#round-162--eight-wave-lane-shift-replay)

**Round 161 verified smoother Lane Shift motion in a short headless SDL replay.** The fastest trial reached 10.86 frames per second with four rendered positions per game step. [Timing and test limits](docs/COMPUTE_REPEAT.md#round-161--lane-shift-motion-through-sdl)

**Round 160 confirmed desktop gameplay and measured scene timing.** Lane Shift worked on the desktop. A separate 24-frame offscreen test reached 10.89 verified frames per second. The driver returned to its normal delay. [Measurements and limitations](docs/COMPUTE_REPEAT.md#round-160--desktop-gameplay-and-scene-timing)

**Round 159 verified Lane Shift, a small arcade game for the experimental compute driver.** A scripted player crashed, restarted and cleared eight waves on the 4700S. [How to play and what was tested](docs/COMPUTE_REPEAT.md#round-159--lane-shift)

![Lane Shift gameplay recording](docs/lane-shift.png)

**Round 158 verified live GPU frames through SDL2 in headless mode.** All 24 scaled frames matched the reference. The host handles presentation. [Viewer, timing and controls](docs/COMPUTE_REPEAT.md#round-158--live-sdl-viewer)

**Rounds 156–157 verified four triangles per compute dispatch.** The GPU resolves depth and writes the visible color. All 638,976 pixels matched across 52 offscreen scenes. [Hardware results](docs/COMPUTE_REPEAT.md#round-156--four-face-shader-verified-on-hardware) and [recording details](docs/COMPUTE_REPEAT.md#round-157--intersecting-panels)

![Two intersecting panels rendered by the 4700S](docs/weave.png)

**Round 155 verified GPU depth comparisons.** Two intersecting triangles and 24 tetrahedron views passed 61,056 visibility comparisons. The CPU still interpolates depth and assembles the final colors. [Results and limits](docs/COMPUTE_REPEAT.md#round-155--gpu-depth-comparisons)

![Intersecting triangles](docs/depth155.png)

**Round 154 verified a rotating tetrahedron.** The GPU transformed the vertices and drew all four faces. The CPU resolved visibility. [Test and limits](docs/COMPUTE_REPEAT.md#round-154--rotating-tetrahedron)

![Recorded offscreen tetrahedron](docs/solid154.png)

**Round 153 verified GPU-rendered color and coverage in one compute dispatch per frame.** All 270,336 pixels matched across 22 offscreen frames. The animation shows 16 GPU outputs played back at a fixed speed. [Results and limits](docs/COMPUTE_REPEAT.md#round-153--gpu-color-and-coverage)

**Rounds 151–152 verified persistent buffers and an offscreen compute triangle.** All 12,288 pixel checks passed. The GPU calculated the edge planes and their minimum. Python resolved the colors. [Test details](docs/COMPUTE_REPEAT.md#rounds-151-and-152--persistent-buffers-and-a-compute-triangle)

**Rounds 148–150 verified FP32 matrix multiplication.** Two independent 16×16 matrix products now take one GPU dispatch. A tiled 32×32 product passed in six dispatches. [Driver patch, shader and tests](docs/COMPUTE_REPEAT.md#rounds-148150--fp32-matrix-multiplication)

**Rounds 146–147 verified FP32 on hardware.** All 14,658 requested floating-point results matched the reference bit for bit. [Test results and limits](docs/COMPUTE_REPEAT.md#rounds-146-and-147--fp32-hardware-results)

**Rounds 143–145 verified programmable integer arithmetic.** Python can submit up to 16 operations per GPU dispatch. All 36 test jobs completed without logged GPU faults. [Examples, results and patch](docs/COMPUTE_REPEAT.md#rounds-143145--programmable-integer-arithmetic)

**Rounds 141–142 passed 24 GPU jobs without logged page faults.** All eight integer operations passed twice, and 777 chained results matched the CPU reference. [Results and driver patch](docs/COMPUTE_REPEAT.md#rounds-141-and-142--eight-operations-passed)

**Rounds 138–139 passed 48 more GPU jobs.** Two processes shared the diagnostic queue, and the [Python client](tools/cyan_compute.py) handled arrays up to 4,096 elements. [Test details](docs/COMPUTE_REPEAT.md)

**Round 137 verified userspace GPU compute.** An unprivileged client submitted eight jobs through a diagnostic DRM render node. All 4,096 sums passed. [Evidence and limitations](docs/COMPUTE_REPEAT.md#round-137--first-verified-userspace-compute)

**Round 135 passed 2,794,880 checked additions across 276 dispatches.** The 20-WGP run was brief. The 64 repeat batches used two WGPs. [Results and experimental render-node status](docs/COMPUTE_REPEAT.md)

**Round 134 verified all 40 CU selections individually across 20 WGP locations.** The fixed vector-add workload returned **1,740,800 correct sums across 160 dispatches**. Each pair reached the same raw WGP location and two complementary SIMD sets. [Results and offline verification](docs/WGP_COVERAGE.md#round-134-both-selections-per-wgp)

- **BIOS Mod (Stage 1):** Official C03 + 7-byte patch exposes PCI **`1002:13fd`** and enables **256 MiB high UMA** (zero board-specific NVRAM bytes).
- **SMU Wake & Fabric Credits (Stage 2):** Runtime C03 SMU wake clears both fabric link-busy bits (`EA_LINK_BUSY=0`, `GUS_LINK_BUSY=0`) and sets fabric credits without flashing PSP/SMU firmware.
- **Patched `amdgpu` Compute Path (Stage 3):** Donor `ip_discovery.bin` + `cyan_skillfish_gpu_info.bin`, IC PRIME, KIQ, MEC compute queues, separate VMID 7 page tables, DRM scheduler, and persistent `compute_test` sysfs queue.
- **RLC WGP Wake Unlock (Stage 4):** Host-side `WREG32_SOC15` writes to `RLC_PG_CNTL`, `SPI_PG_ENABLE_STATIC_WGP_MASK`, `RLC_PG_ALWAYS_ON_WGP_MASK`, `RLC_LB_ALWAYS_ACTIVE_WGP_MASK`, and `RLC_MAX_PG_WGP` wake the sleeping WGPs (`target 902` -> Round 132/133 `mode 913`).
- **All 20 WGP Locations Verified (Round 133):**
  - Individual tests (`16 / 64 / 256 / 1024` workgroups per WGP): **20 × 43,520 = 870,400 / 870,400** verified vector sums.
  - Parallel ramp (`4 -> 8 -> 12 -> 16 -> 20` eligible WGPs, `4 / 8 / 16 / 32` workgroups): **9,600 / 9,600** verified vector sums (`target 320` returned `0x03070307` on each engine, 20 distinct locations, 0 errors).
  - Total Round 133 verified vector sums: **880,000 / 880,000** (excluding probe baseline).
  - [Per-dispatch placement audit](docs/WGP_COVERAGE.md) — with 20 WGPs eligible, the four dispatches used 4, 8, 16 and 20 distinct locations. The timing of activity within a dispatch remains unknown.

| Capability | Status |
|---|---|
| PCI GPU exposure (`1002:13fd`) & 256 MiB high UMA | ✅ Working |
| Runtime C03 SMU wake & fabric credit init | ✅ Working |
| IC PRIME, KIQ, MEC compute queues, VMID 7, DRM scheduler | ✅ Working |
| RLC WGP wake unlock (from 1 WGP/SE to all 20 WGP locations) | ✅ Working |
| Full vector-add across all 20 WGP locations (880,000 sums) | ✅ Working |
| Simultaneous 20-WGP ramp (up to 32 workgroups) | ✅ Working |
| Both selection bits per WGP tested separately | ✅ 40/40 passed |
| All 40 CU selections under simultaneous sustained load | Untested |
| C03 GPU voltage / clock scaling (DPM / SMU ramp) | ⬜ Not yet working (`Q3_0x37` rejected `0xfe`, `Q0_0x0C` returns `0`) |
| Sustained heavy full-die load (1,024 groups across all 20 WGPs) | ⚠️ Disabled (earlier `target 41` hard-dropped the board) |
| 3D GFX ring (games / OpenGL / Vulkan graphics) | ⬜ Not yet enabled |
| Diagnostic DRM render node | ✅ Bounded integer and FP32 programs, paired 16×16 matrix products |
| ROCm / OpenCL / Mesa / PRIME | ⬜ Unverified |

> **Display note:** The 4700S has no onboard video outputs. You need a discrete PCIe GPU for display. Once standard graphics submission and the 3D GFX ring are working, Linux **PRIME render offload** (`DRI_PRIME=1`) can render on the 4700S GPU and display through the discrete PCIe card.

---

## Gradual Walkthrough (Start Here)

If you want to reproduce what we achieved—or continue from where we stopped—follow the staged guide:

**[Read the full Step-by-Step Guide → `docs/STEP_BY_STEP_GUIDE.md`](docs/STEP_BY_STEP_GUIDE.md)**

1. **Stage 0 — Hardware, Cooling & SPI Backup:** Discrete PCIe card, cooling check (Round 133 noted CPU `Tctl` reached `103.125 °C` during build), and double-verified 16 MiB SPI backup.
2. **Stage 1 — BIOS Mod (`bios/`):** Apply the exact 7-byte patch to official stock C03 and confirm `lspci -nn | grep 13fd` + 256 MiB high UMA.
3. **Stage 2 — Runtime SMU Wake (`smu-wake/`):** Open the volatile C03 gate, run the handshake, clear fabric busy bits, and install donor firmware tables.
4. **Stage 3 — Patched `amdgpu` & First Compute Shaders (`driver/`):** Build/load the diagnostic compute-only `amdgpu` driver and verify WGP0 execution.
5. **Stage 4 — RLC WGP Wake & All 20 WGP Locations (`driver/rlc-wgp-wake/`, `driver/astra-rounds/`):** Apply `mode 913` / `target 902`, use contiguous 20-bit per-engine selection masks, and run the safe parallel ramp (`304 -> 308 -> 312 -> 316 -> 320`).
6. **Stage 5 — Next Steps:** Isolate individual RLC wake bits (`910/911/912` vs `913`), check concurrent CU use under bounded loads, solve GPU voltage/clock ramp, bring up the 3D GFX ring, and implement standard DRM submission + PRIME offload.

---

## Using This Repo with an AI Assistant

This repository is intentionally structured for both human readers and AI/LLM tools:

- **[`AGENTS.md`](AGENTS.md)** — Compact ground-truth briefing for AI coding/research agents: exact offsets, register values, `WGP_ID` encoding quirk, hard safety rules/traps, recommended reading order, and ranked next experiments.
- **[`llms.txt`](llms.txt)** — Machine-readable index pointing to the highest-signal files in the repo.
- **[`docs/STEP_BY_STEP_GUIDE.md`](docs/STEP_BY_STEP_GUIDE.md)** — Gradual reproduction manual with checkpoints.
- **[`docs/ARCHITECTURE_AND_TIMELINE.md`](docs/ARCHITECTURE_AND_TIMELINE.md)** — Complete technical story across Phases 1–5.

---

## Repository Map

| Path | Description |
|---|---|
| [`README.md`](README.md) | Overview, proven status, and staged guide index |
| [`AGENTS.md`](AGENTS.md) | AI/LLM handoff guide, ground-truth tables, and safety traps |
| [`llms.txt`](llms.txt) | Concise index of key repo files |
| [`bios/`](bios/README.md) | Reproducible 7-byte C03 patcher (`patch_c03_uma256.py`) & clean patched image (`C03-256MB-UMA-13fd.bin`) |
| [`smu-wake/`](smu-wake/README.md) | Runtime C03 SMU wake scripts, `bc250_smu` library, donor `ip_discovery.bin` & `cyan_skillfish_gpu_info.bin` |
| [`driver/`](driver/README.md) | Driver bring-up guide and index |
| [`driver/rlc-wgp-wake/`](driver/rlc-wgp-wake/HANDOFF_FOR_ASTRA.md) | Initial `target 902` RLC WGP wake patch (129 lines) and logs (`run902.log`, `map20.log`, `vec-single-wgp.log`) |
| [`driver/astra-rounds/`](driver/astra-rounds/Findings.md) | Complete Round 1–133 history: `ROUND*.md`, patches, shaders, tests, audits, and logs |
| [`driver/latest-amdgpu-source/`](driver/latest-amdgpu-source/) | 17 modified Round 133 `amdgpu` source files + `round133-vs-cyan2-base.patch` |
| [`driver/kernel-modules/smn-access/`](driver/kernel-modules/smn-access/) | Auxiliary SMN access kernel module source |
| [`docs/`](docs/README.md) | Step-by-step guide, architecture timeline, deep-dive reports, UEFI/SMU audits, and key logs |
| [`tools/`](tools/README.md) | Runtime RPC probes and offline UEFI/APCB/ABL/PSP/Xtensa analysis scripts |


