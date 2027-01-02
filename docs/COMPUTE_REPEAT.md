# Compute repeatability and render-node progress

## Round 135

| Workload | Dispatches | Checked sums |
| --- | ---: | ---: |
| 4, 8, 12, 16 and 20 eligible WGPs | 20 | 9,600 |
| 64 batches on two baseline WGPs | 256 | 2,785,280 |
| **Total** | **276** | **2,794,880** |

All sums passed. The five-width ramp ended with 32 workgroups reaching all 20 WGP locations in one dispatch. The repeat test used 64 distinct input salts and four sizes per batch, from 512 to 32,768 elements. Hardware fences advanced continuously, guard regions stayed intact, and the queue unmapped cleanly.

The repeat run establishes stability for that limited workload. It does not establish sustained full-die stability, simultaneous activity on every CU, or a safe power limit. An earlier high-load run shut the board down.

## Round 136

A separate experimental DRM driver registered a render node after completing the 43,520-sum kernel baseline. Linux rejected the first open with EINVAL and a warning in drm_open_helper. The file operations lacked FOP_UNSIGNED_OFFSET. No userspace job ran.

## Round 137 — first verified userspace compute

An unprivileged process opened the experimental cyan_compute DRM render node twice. It alternated between those two file descriptors for eight 512-element GPU vector additions. All **4,096 sums** matched the caller's independent unsigned 32-bit calculation, including wraparound and a result equal to the guard pattern. Invalid element count, version and ioctl size were rejected.

The 43,520-sum kernel baseline ended at fence 9. The eight userspace submissions completed at fences 11 through 25 in steps of two, with one mapping fence and one dispatch fence per job. VMID 7 was used. No guard changes, missing outputs, placement errors or incorrect sums appeared. The offline checker now parses hexadecimal zero correctly.

The [test client](../tools/round136-client.c) requires the experimental driver. This interface supports a single fixed operation with a shared, serialized diagnostic queue. It exposes no arbitrary shaders, GPU addresses, buffer mappings or independent per-process GPU VMs. Standard Mesa, ROCm, OpenCL and graphics support remain unverified.

Open issues include a duplicate debugfs directory during registration and an unsupported fullscreen power-profile request. Neither prevented the eight jobs from completing. This test did not establish sustained full-die stability.

## Rounds 138 and 139 — two processes and variable-length arrays

Two unprivileged processes opened separate descriptors and submitted distinct inputs in 16 synchronized rounds. Both clients got their own expected results across 32 jobs and 16,384 sums. The clients retried 96 temporary EAGAIN responses from the driver's rate limiter. The shared queue serialized the jobs. This test does not demonstrate separate GPU address spaces or simultaneous kernel execution.

A second run reopened the device for each array length (0, 1, 511, 512, 513, 1025 and 4096). All 6,658 requested sums matched, and all 1,534 padded elements returned zero. Mismatched and oversized inputs were rejected by the Python client. Across both runs, 48 hardware dispatches advanced the fence from 25 to 121 with no incorrect results or guard changes.

The [Python client](../tools/cyan_compute.py) needs the experimental cyan_compute v1 driver on x86-64 Linux. The driver accepts exactly 512 elements per ioctl. The client handles padding and splitting for up to 4096 elements and checks the DRM driver name before submission. Run this from the tools directory with the actual diagnostic render node as the first argument to your Python script.

```python
import sys
from cyan_compute import Device

with Device(sys.argv[1]) as gpu:
    print(gpu.add([1, 2, 0xffffffff], [3, 4, 1]))  # [4, 6, 0]
```

This interface provides unsigned 32-bit vector addition only. It requires the separately built experimental kernel module. There is no CPU fallback.

## Round 140 — eight integer operations and two instruction faults

The experimental cyan_compute 1.1 driver adds subtraction, low 32-bit multiplication, XOR, AND, OR, unsigned minimum and unsigned maximum alongside addition. Each operation has a separate shader entry point. LLVM assembled all eight gfx1010 instruction sequences independently and the bytes matched the driver.

The userspace test ran 512 lanes per operation, first in forward order and then in reverse. All 8,192 outputs matched the CPU reference. All 16 jobs completed, with intact guards and a final fence of 41. **The hardware audit failed.** Both maximum jobs produced GFXHUB instruction permission faults on VMID 7. The other 14 jobs had no logged page faults.

The maximum entry started at offset 0xf00 in a 4 KiB executable page. Both faults named SQC instruction fetch and the first address of the following non-executable output page. The status was 0x00701281 with no walker or mapping error. This suggests prefetch across the page boundary. Correct arithmetic alone cannot confirm that diagnosis.

The Round 141 candidate moves the entry points to 256-byte slots 0, 1, 2, 3, 9, 10, 11 and 12. Slots 4 through 8 remain dedicated to diagnostics. The final three slots provide padding. Output permissions remain unchanged. The follow-up results appear below. Avoid the maximum operation on the Round 140 build.

The [updated Python client](../tools/cyan_compute.py) retains the original addition ioctl and checks the driver minor version before requesting other operations. The new interface selects fixed shaders. It does not expose arbitrary GPU programs.

## Rounds 141 and 142 — eight operations passed

On a fresh boot, the revised shader layout passed 16 jobs with 8,192 correct unsigned 32-bit outputs. Addition, subtraction, multiplication, XOR, AND, OR, minimum and maximum each ran twice. Fences advanced from 9 to 41. No GPU page faults, guard changes or incomplete jobs appeared. Both maximum jobs ran cleanly with the output page still non-executable. This supports the prefetch explanation, though the test did not directly trace instruction fetches.

A second application chained multiply, add, XOR and maximum on 777 elements. Each stage returned its result to Python for the next submission. All 777 final values matched an independent CPU calculation. The eight additional jobs reached fence 57 without logged faults. Duplicate debugfs registration and an unsupported fullscreen power-profile request still appear during initialization.

The [driver patch](../patches/round141-from-round133.patch) requires the experimental Round 133 gfx_v10_0.c with the persistent compute queue already present. The input file SHA-256 is `a3202c2902becb6840187004111b1472cdd90d79caaa2570f89d3f0ce99229ce`. The output file SHA-256 is `f33c0e8f964613def3a97af76b691f08357a46e7d2fcadf0aa3b9b4288b72156`.

The [operation test](../tools/check_math.py) and [chain test](../tools/check_chain.py) take the cyan_compute 1.1 render-node path as their argument. Use the corrected layout for these tests. The interface still supports only fixed operations on a serialized queue. Mesa, Vulkan, ROCm and OpenCL workloads remain unverified.

## Rounds 143–145 — programmable integer arithmetic

The [incremental driver patch](../patches/round143-from-round141.patch) adds a bounded arithmetic program to cyan_compute 1.2. It applies to the Round 141 source. The [Python client](../tools/cyan_compute.py) submits 1–16 steps in one GPU dispatch per 512 elements, up to 4,096 elements per call. The accumulator starts at x. Each step combines it with y, the original x, or the current accumulator. Operations are add, sub, mul, xor, and, or, min and max. Arithmetic wraps modulo 2³².

For example, the following program computes a squared difference in one dispatch. The returned list is [9, 25, 4].

```python
import sys
from cyan_compute import Device

with Device(sys.argv[1]) as gpu:
    print(gpu.program([('sub', 'y'), ('mul', 'acc')], [2, 8, 7], [5, 3, 9]))
```

The driver generates register arithmetic inside a fixed load/store sequence. Users cannot supply raw machine code, branches, memory addresses or GPU command packets. Each new program uses the same instruction address with a cache sync before dispatch. The driver also checks results on the CPU. These tests measure correctness, not speed.

- The generator matched LLVM across 27 complete 256-byte slots.
- The [program test](../tools/check_program.py) issued 12 jobs including alternating programs and 16-step cases. All 6,144 results matched. Four malformed requests returned EINVAL without extra dispatches.
- The [distance test](../tools/check_distance.py) verified 4,001 GPU-computed squares in eight jobs. Python summed the returned elements to 43,260,093.
- The original eight fixed operations passed 16 more jobs with 8,192 checked results.

All 36 jobs completed. Fences progressed from 9 to 81 without logged GPU page faults or guard changes. The driver still uses one serialized queue. Duplicate debugfs registration and an unsupported fullscreen power-profile request remain open. This interface does not provide general shader submission, Mesa, Vulkan, ROCm or OpenCL.

## Round 146 — FP32 candidate and offline checks

The [incremental patch](../patches/round146-from-round143.patch) adds an experimental FP32 ioctl to cyan_compute 1.3. The [Python client](../tools/cyan_compute.py) accepts add, subtract, multiply, minimum and maximum, using the same accumulator and 16-step limit as the integer path. The kernel checks queue completion, input integrity, placement and guards. The [userspace test](../tools/check_fp32.py) checks numerical results against a reference rounded to binary32 after each operation.

The kernel module compiled. Across integer and FP32 cases, 45 generated shader slots matched LLVM byte for byte. The validator passed 2,560 length and selector checks. A simulated ioctl exercised the Python client with a CPU implementation. These are offline checks only.

The hardware test covers 11 numerical programs and four additional jobs alternating integer and FP32 arithmetic at one shader address. It requires the updated diagnostic driver. NaN, infinity, subnormal handling and full IEEE 754 compliance remain outside the verified scope.

## Rounds 146 and 147 — FP32 hardware results

The experimental cyan_compute 1.3 render node completed 29 FP32 jobs and two integer jobs. All 14,658 requested FP32 results matched the CPU reference bit for bit. Fences progressed from 9 to 71. The logs showed no GPU page faults, incomplete jobs or guard changes.

- The [FP32 test](../tools/check_fp32.py) checked addition, subtraction, multiplication, minimum, maximum and multi-step programs, including a 16-step case. Seven malformed requests were rejected. Two additional pairs of integer and floating-point jobs exercised shader changes at the same address.
- The [vector test](../tools/check_fp_vectors.py) checked 4,001 products and 4,001 squared differences. The GPU ran eight dispatches per calculation. Python summed the returned elements on the CPU. Each final batch contained 417 requested elements and 95 padding elements.

The tests cover selected finite inputs and round the reference to binary32 after each instruction. They do not establish full IEEE 754 compliance, support for subnormals or performance under sustained load. The driver uses one serialized diagnostic queue. Duplicate debugfs registration and an unsupported fullscreen power-profile request still appear during initialization.

## Rounds 148–150 — FP32 matrix multiplication

The experimental cyan_compute 1.4 driver computes two independent 16×16 FP32 matrix products in one GPU dispatch. Both inputs contain 512 row-major elements each. The first 256 elements form the first matrix and the next 256 form the second. The output follows the same layout.

- The [staged test](../tools/check_matrix.py) used 31 dispatches with Python moving intermediate results between them. All 512 outputs matched.
- The [matrix shader](../tools/matrix149.s) keeps each dot product in a GPU register for 16 iterations. It uses separate FP32 multiply and add instructions. The [pair test](../tools/check_matrix_pair.py) verified all 3,072 outputs from six dispatches, including identity matrices and reversed multiplication order.
- The [32×32 test](../tools/check_tiled.py) used four matrix dispatches and two vector additions. Python packed tiles and assembled the final matrix. All 1,024 values matched a CPU reference using the same rounding and summation order.

Hardware fences completed for all 43 dispatches across the two driver versions. No GPU page faults or guard changes appeared in the test windows. The drop from 31 submissions to one measures dispatch count only. No throughput speedup or sustained full-die stability was measured.

The [driver patch](../patches/round149-from-round146.patch) applies to the experimental Round 146 source. The [Python client](../tools/cyan_compute.py) exposes the operation as Device.matrix_pair. The existing diagnostic queue and rate limit remain in place. The duplicate debugfs registration and unsupported fullscreen power-profile messages still appear at initialization.

## Round 151 — persistent buffer candidate

The [incremental patch](../patches/round151-from-round149.patch) adds eight 512-element FP32 slots per open file for up to four clients. Slots occupy a separate non-executable region in the pinned GTT buffer. The [Python client](../tools/cyan_compute.py) uses put, run and get. A run sends a 16-byte command selecting two inputs, an output and one of five elementwise operations or paired matrix multiplication. Inputs may coincide. The output must be separate.

The shader writes each result to the destination and a diagnostic buffer. The kernel compares both copies and checks guard words before making the destination readable. Intermediate results can stay in GPU-addressable memory across jobs without passing through Python. All clients share the diagnostic queue and VM. Slot ownership is enforced by the driver. This design does not establish hardware memory isolation.

The module compiled and 9,408 valid instruction layouts matched LLVM templates with their expected slot offsets. The [test client](../tools/check_resident.py) passed a simulated ioctl test. Hardware results follow below.

## Rounds 151 and 152 — persistent buffers and a compute triangle

The persistent-buffer test completed seven hardware jobs. It exercised all six resident operations, used the result of a matrix product as input to later jobs and verified that results survived work on another file. A second client could not download the first client's slots. Closing a file freed its bank, and a new client could not read the previous contents. This checks file-level access controls within a shared diagnostic VM.

![128 by 96 compute triangle](triangle.png)

The [offscreen test](../tools/triangle.py) divides the 128×96 frame into 24 tiles. For each tile, three paired GPU matrix products evaluate the triangle's edge equations. Two GPU minimum operations combine those planes using persistent slots. Python tests the returned minimum against zero, interpolates the vertex colors using the GPU edge values and writes the PNG. A separate CPU cross-product calculation checks every edge and minimum.

All 12,288 pixel checks matched, including 3,504 covered pixels. The 120 compute dispatches advanced the hardware fence from 23 to 263. There were no logged page faults, incomplete jobs or guard changes. The test uses the experimental cyan_compute 1.5 render node and Pillow. It does not exercise the graphics queue, display presentation, Vulkan or real-time performance.

Run from the tools directory with the matching diagnostic render node and an output path.

```sh
python3 triangle.py /dev/dri/renderD130 triangle.png
```

The device number can vary. The client checks the driver name and version.

## Round 153 — GPU color and coverage

The 4700S rendered a 128×96 RGBA triangle in one compute dispatch per frame. Round 152 took 120 dispatches and resolved colors in Python. The new shader evaluates three edge functions per pixel, selects the background or interpolated RGB, and writes four bytes including opaque alpha. The CPU prepares coefficients and checks the returned bytes against an independent determinant calculation.

Six frames passed including a repeated pose, a boundary case and the minimum accepted area. Two interleaved integer maximum jobs passed in the same session. Four malformed requests were rejected before dispatch. A second session produced 16 distinct rotation frames. All **270,336 pixels** across the 22 frames matched byte for byte. All 24 jobs completed through fence 57 with intact guards and no logged page faults during the tests.

The [rotation](rotation153.png) is a lossless animated PNG. Playback is set to 125 ms per frame for viewing. Capture was deliberately paced with a 380 ms pause between submissions. Playback speed says nothing about live rendering speed.

This is offscreen compute on the two-WGP test configuration. Native graphics queues, Vulkan presentation, depth testing and game compatibility remain unverified. The driver accepts three bounded vertices and uses a fixed shader. It does not accept arbitrary shader code.

### Reproduce on an already configured test device

The [patch](../patches/round153-from-round151.patch) applies to the Round 151 driver. The [shader source](../tools/triangle153.s) contains ten literal placeholders for the coefficients and scale. The client requires cyan_compute 1.6, Python 3 and Pillow. Use the render node for the experimental driver. Its number can vary.

```sh
cd tools
python3 check_triangle.py /dev/dri/renderD130 triangle.png
python3 rotate_triangle.py /dev/dri/renderD130 rotation.png
```

Coordinates are integers in half-pixel units from 0 to 256 horizontally and 0 to 192 vertically. The signed edge determinant must be at least 256. Sampling uses odd coordinates in both dimensions and includes points on the edges. This single-triangle test does not implement a shared-edge rule for meshes.

## Round 154 — rotating tetrahedron

The [recording](solid154.png) shows 24 distinct views of a tetrahedron at 128×96. Three GPU matrix dispatches transformed the vertices for eight poses each. Each pose then used four GPU triangle dispatches, including hidden faces. All 96 RGBA buffers matched the CPU reference across 1,179,648 pixel samples. The test completed 99 jobs through fence 255.

The CPU builds fixed-point rotation matrices, projects the transformed vertices, and chooses the nearest GPU color at each pixel using exact integer depth comparisons. Equal depths prefer the front face, then the first face in submission order. A second check draws only front faces of the convex solid and compares the resulting bytes. The recording was decoded and checked frame by frame.

The [demo](../tools/solid.py) runs on the Round 153 compute driver with Python 3 and Pillow. From the tools directory, use the device node corresponding to cyan_compute 1.6.

```sh
python3 solid.py /dev/dri/renderD130 solid.png
```

This uses two WGPs and deliberate pauses between submissions. Playback at 100 ms per frame is for viewing. Native graphics, GPU depth testing and real-time presentation remain unverified.

## Round 155 — GPU depth comparisons

Two intersecting triangles share 2,162 pixels. One wins 1,097 pixels and the other wins 1,065. Reversing the inputs to the GPU comparisons produced the same [image](depth155.png) byte for byte. Drawing either entire triangle on top would give an incorrect result.

The [demo](../tools/depth.py) also replayed all 24 tetrahedron poses from Round 154. The 56,732 comparisons for these poses and 4,324 for the intersecting triangles matched the software reference. All 24 tetrahedron frames matched the saved recording. The demo requires 249 compute jobs on two WGPs, including three matrix jobs, 100 triangle jobs and 146 unsigned maximum jobs. A process interruption during pose 7 required resuming in batches. Including the repeated work, all 257 submitted jobs completed through fence 769.

### What runs where

The GPU transforms tetrahedron vertices and rasterizes each face into a separate RGBA buffer. The CPU interpolates depth at covered pixels, packs a 29-bit depth and three tie-breaking bits into each unsigned word, and batches overlapping fragments. GPU maximum operations select the winning words. The CPU looks up their colors and assembles the image. An independent exact rational comparison checks the winner at every covered pixel.

The fixed-point representation can collapse very close depths into a tie. The verification rejects any resulting disagreement with exact visibility. These measurements cover the tested scenes only. The driver still uses offscreen compute with CPU transfers between stages. Native depth hardware and real-time graphics remain untested.

With the Round 153 driver running, use the appropriate render node from the repository root. The test requires Pillow and the original animated PNG.

```sh
python3 tools/depth.py /dev/dri/renderD130 docs/solid154.png crossing.png
```

## Round 156 — four-face shader verified on hardware

The 4700S reproduced all 24 saved tetrahedron views, both orders of the intersecting triangles and two equal-depth tests at the signed depth limits. All 344,064 scene pixels matched. The first attempt stopped after one successful scene when the log checker missed its completion. The saved journal showed a completed fence. After adding a bounded wait for journal updates, the full run completed all 35 jobs through fence 81 with no logged GPU faults or guard changes.

The [driver patch](../patches/round156-from-round153.patch) adds a bounded scene request to cyan_compute 1.7. The [shader](../tools/depth156.s) evaluates up to four triangles per pixel. Each face has integer half-pixel coordinates and signed vertex depths from −8192 to 8191. Larger depth wins. The shader compares signed 64-bit cross products to avoid depth division and preserves the earlier face on ties. The CPU still prepares edge coefficients and orders faces for ties. The output is a single 128×96 RGBA buffer in one compute dispatch per scene.

The [test](../tools/check_scene.py) compares against the earlier captures and switches back to integer shaders that share code slots. The full run used 28 scene dispatches, three matrix dispatches and four integer dispatches. Native graphics and real-time presentation remain untested.

## Round 157 — intersecting panels

The GPU rendered [24 distinct views of two intersecting panels](weave.png) on the two-WGP configuration. Each 128×96 frame used one scene dispatch for all four triangles. The CPU generated the vertices, prepared edge coefficients, and independently checked coverage, exact depth ordering and RGBA output. All 294,912 pixels matched. The test decoded the recording and verified it against the returned buffers.

The [demo](../tools/weave.py) requires the Round 156 driver, Python 3 and Pillow. Use the render node for cyan_compute 1.7.

```sh
python3 tools/weave.py /dev/dri/renderD130 weave.png
```

The recording plays at 100 ms per frame. Capture included deliberate pauses and CPU verification. This is offscreen compute on two WGPs. Native graphics, presentation and sustained game performance remain untested.

## Round 158 — live SDL viewer

The [viewer](../tools/viewer.py) submits each frame to the 4700S through cyan_compute 1.7. SDL2 uses the host software renderer to scale and present the returned pixels. This still requires a host display adapter.

In a headless SDL test, all 24 live frames matched the Round 157 recording at 3× nearest-neighbor scale. The test read back 2,654,208 RGBA pixels at 384×288. All 24 jobs completed through fence 177, with zero submission retries, logged GPU faults or guard changes. The test environment denied access to physical input devices. A separate replay test injected keyboard events and verified pause, stepping across the loop boundary, resume and quit. Physical window output and keyboard control remain unverified.

The median Python scene call took 2.844 ms (range 1.480–3.744 ms), including the driver round trip and readback. The measured submission rate was 3.63 frames per second. The driver enforces a 250 ms cooldown after a job and the viewer waits 270 ms after each call, overlapping that cooldown. These timings do not establish an uncapped frame rate.

Run from the repository root in a graphical session with Python 3, Pillow, SDL2 and the experimental driver. Choose the render node for cyan_compute. Space toggles pause, the arrow keys step while paused, and Escape quits.

```sh
python3 tools/viewer.py /dev/dri/renderD130
```

To repeat the headless comparison, use the original animated PNG.

```sh
SDL_VIDEODRIVER=dummy python3 tools/viewer.py /dev/dri/renderD130 --scale 3 --check docs/weave.png
```

## Round 159 — Lane Shift

[Lane Shift](../tools/lane_shift.py) is a five-lane arcade game built for the experimental cyan_compute 1.7 driver. Move the upward-pointing ship into an open lane before the three obstacles reach the bottom. Clear eight waves to win. Each game frame uses one compute dispatch for the four colored triangles. The CPU runs the game logic, draws the grid and score, and sends the image to the host SDL2 software renderer.

The [recorded run](lane-shift.png) used a scripted player on the 4700S with two WGPs. The ship collided, restarted and won. All 442,368 GPU pixels across 36 frames matched independent software calculations. All 36 scaled SDL buffers matched at 384×288. The saved animation was decoded and checked. Its playback includes pauses at the loss and win screens.

The driver retains its cooldown. The game advances roughly three steps per second. Testing used SDL's headless display. A separate synthetic keyboard test paused for cooling after two frames. After cooling, the six-frame rerun passed movement, restart, pause, resume and quit checks. The operator subsequently confirmed desktop gameplay in Round 160.

### Play

Use a graphical session with Python 3, Pillow, SDL2 and the experimental render node. Replace the example node if needed. The standalone script relies on the operator to monitor cooling.

```sh
python3 tools/lane_shift.py /dev/dri/renderD130
```

Move with the left and right arrows or A and D. Press P to pause or resume, R to restart and Escape to quit.

## Round 160 — desktop gameplay and scene timing

The operator confirmed Lane Shift worked on the desktop. The corresponding kernel log showed 60 successful scene jobs on the 4700S. Every job completed with 12,288 valid outputs and intact guards. The median time between completion log entries was 347 ms. This agrees with the game's 340 ms step delay. The host still handles display output through SDL.

### Short offscreen trials

The [timing client](../tools/pace.py) submitted the same 24 panel scenes from Round 157 at each interval. It compared each returned RGBA buffer with the recorded pixels. The two-WGP configuration completed 72 jobs through fence 153 with zero retries, pixel mismatches, guard changes or logged GPU faults in the three test windows.

| Driver cooldown | Median synchronous call | Verified frames per second |
| --- | ---: | ---: |
| 250 ms | 2.839 ms | 3.86 |
| 125 ms | 2.832 ms | 7.47 |
| 83 ms | 2.825 ms | 10.89 |

Rate is measured across 23 intervals between submission starts. The client waited the selected cooldown plus 6 ms after each call. Call time includes the driver round trip and readback. The fastest trial lasted about 2.1 seconds and establishes neither sustained throughput nor a safe continuous load. The benchmark does not include SDL presentation.

The [driver patch](../patches/round160-from-round156.patch) keeps 250 ms as the default. A privileged test setting permits 23 shorter gaps on the scene path. The driver resets the setting when the budget expires or a different job reaches the cooldown calculation. The test runner checked that the setting returned to 250 ms with no remaining trial gaps after each run. Lane Shift retains its original timing.

Cooling checks stopped the first reload attempt when CPU Tctl reached 89.4°C before the new module loaded. The board cooled before the next attempt. Tctl is a CPU reading and gives no direct measurement of VRM temperature.

## Round 161 — Lane Shift motion through SDL

The [replay](lane-motion.png) shows six game steps, each drawn in four positions. The CPU moves the triangle vertices between steps and the 4700S renders each position in a fresh dispatch. The score updates when a step completes. The host draws the HUD and uses SDL2 software rendering to enlarge the 128×96 frame to 384×288.

| Driver cooldown | Median scene call | Headless SDL presents per second |
| --- | ---: | ---: |
| 250 ms | 2.825 ms | 3.86 |
| 125 ms | 2.817 ms | 7.46 |
| 83 ms | 2.849 ms | 10.86 |

Each trial used the same 24 scripted frames on two WGPs. The rate uses the interval between the first and last SDL present calls, including a 6 ms margin over the driver cooldown, pixel readback, scaling and the test harness. The CPU checked every raw frame after timing. All 884,736 GPU pixels matched, all 72 scaled SDL buffers matched, and the decoded animations were identical across speeds. All fences completed through sequence 297 with no logged GPU faults or submission retries.

The fastest run spanned about 2.12 seconds between presents. Its recording uses 92 ms per frame. This headless test used no keyboard or physical display. SDL reported denied input device access. The earlier interactive desktop result still applies to the original game speed. The driver returned to 250 ms and the playable game is unchanged. The fastest trial's monitoring window reached 77.75°C CPU Tctl. Sustained operation and VRM temperatures remain unverified.

Run the [replay client](../tools/lane_motion.py) at the default interval from the repository root with the experimental device, Pillow and SDL2. Use the render node for cyan_compute. The client cannot change the driver cooldown.

```sh
SDL_VIDEODRIVER=dummy python3 tools/lane_motion.py /dev/dri/renderD130 motion.png
```

## Round 162 — eight-wave Lane Shift replay

The [recording](course.png) combines four 24-frame sections of a scripted eight-wave win. Each game step uses three freshly drawn positions. The 4700S rendered the same course twice on two WGPs, with cooling pauses between sections. All 96 corresponding frames matched byte for byte.

| Driver cooldown | Frames per second in sections 1–4 | Highest sampled CPU Tctl across the monitoring window |
| --- | --- | ---: |
| 125 ms | 7.46, 7.45, 7.40, 7.46 | 79.75°C |
| 83 ms | 10.87, 10.86, 10.86, 10.87 | 74.13°C |

All 192 GPU submissions completed through fence 681 without retries, logged GPU faults or guard changes. The CPU reference verified 2,359,296 GPU pixel samples. SDL2 software rendering used a headless 384×288 buffer. Each scaled buffer passed readback verification. The driver restored 250 ms after every section.

The monitoring windows include software verification and cooldown. CPU reference checks were spaced out after the timed sections in the 83 ms run. These temperatures do not measure VRM heat or establish that a faster setting runs cooler. Each faster section lasted about 2.12 seconds between first and last presents. Continuous operation and faster interactive play remain unverified.

The [course client](../tools/lane_course.py) accepts a segment index from 0 to 3. It cannot change the driver cooldown. The [recording tool](../tools/join_course.py) joins the four PNGs in order, omits cooling pauses and plays them at 92 ms per frame with a 1.1 second hold on the win screen. The original interactive game's pacing is unchanged.

## Round 163 — continuous eight-wave replay at normal pacing

The 4700S rendered all eight scripted waves in one session at the default 250 ms cooldown. All 96 frames matched the earlier segmented recording byte for byte. The repeat run took 24.65 seconds between the first and last SDL presents, or 3.85 FPS. The longest interval was 262.87 ms. All GPU completion fences advanced through sequence 1067 with intact guards, zero retries and no logged GPU faults during this run.

The first run also matched all pixels, but failed the timing check with one 1.27 second gap. The journal received the completion message 1.24 seconds after its kernel timestamp. The test harness waited for that message before submitting the next frame. An initial attempt to switch monitors stopped after one completed job when the log stream failed to open. The repeat checked the kernel stream directly, with a startup check before submission. The longest per-frame monitor check was 0.922 ms.

Peak sampled CPU Tctl was 62.13°C during the repeat's rendering loop and 77.25°C across the wider monitoring window including CPU reference checks. This headless test used two WGPs. The faster 83 ms and 125 ms settings have only been tested in short sections.

The [course client](../tools/lane_course.py) now supports a continuous replay. From the repository root, select the experimental render node and run the following command. The standalone client checks pixels and SDL readback. The lab used separate thermal and kernel log monitoring.

```sh
SDL_VIDEODRIVER=dummy python3 tools/lane_course.py /dev/dri/renderD130 full.png --full
```

## Round 164 — uninterrupted faster replays

The [eight-wave recording](course-live.png) comes from one uninterrupted 96-frame headless run at the 83 ms setting. Each output went through the 4700S compute driver on two WGPs and SDL2 software rendering on the host. Playback uses a fixed 92 ms per frame. The [per-frame measurements](course-timing.csv) give the actual present intervals and scene call times.

| Driver cooldown | First to last present | FPS | Longest gap | Peak CPU Tctl during rendering |
| --- | ---: | ---: | ---: | ---: |
| 125 ms | 12.74 s | 7.46 | 137.68 ms | 62.63°C |
| 83 ms | 8.74 s | 10.87 | 95.44 ms | 63.25°C |

The controller checked kernel completion, temperature and fan speed after every frame. The client checked the composited image against the previous course and read back the scaled SDL buffer before proceeding. After every 23 shorter gaps the driver reset to its normal delay. The controller verified the reset and renewed the trial after frames 23, 46, 69 and 92, then restored 250 ms after frame 96. Two preflight attempts waited for cooling before the first successful run. No cooling pauses were inserted during either timed run.

All 192 frames matched the saved course. The independent CPU reference also confirmed all 2,359,296 raw GPU pixels. No submission retries, logged GPU faults or changed guards were observed. The final completion sequence was 1451.

The lab controller called the existing course renderer with external pacing and monitoring. The public command-line replay retains its normal full-course delay. The monitoring windows including setup and CPU validation peaked at 70.13°C and 72.75°C respectively. CPU Tctl does not measure VRM temperature. These short scripted runs do not establish extended play stability or interactive frame rate.

## Round 165 — interactive motion and automatic fallback

The [interactive client](../tools/lane_sprint.py) accepts steering during a move and queues it for the next step. A separate local supervisor enabled three rendered positions per step for the first 96 frames. The unprivileged game handles SDL input and rendering. The supervisor checks cooling, driver state and kernel completion before authorizing more work. The budget counts frames across restarts.

A headless hardware test sent synthetic SDL key events to the game. It cleared eight waves at 10.67 FPS and matched all 96 saved frames. Restart, pause, resume, collision and quit were exercised after the win. The first four frames after the budget expired used the normal 340 ms game timer, with measured intervals of 344–347 ms. All 100 scene calls completed through fence 1651 with zero retries or guard changes. The independent reference checked 1,228,800 raw GPU pixels.

The 4700S used two WGPs. CPU Tctl peaked at 63.25°C in per-frame checks and 69.25°C across setup and verification. The physical keyboard and desktop have been confirmed for the earlier game. This faster mode has only been checked with scripted input on SDL's headless display.

The public client defaults to normal speed. The board-specific privileged supervisor is local to the test machine. Use the render node for cyan_compute 1.7 with SDL2 and Pillow.

```sh
python3 tools/lane_sprint.py /dev/dri/renderD130
```

Space starts the game. Move with A/D or the arrow keys, pause with P, restart with R and quit with Escape.

## Round 166 — texture sampling on the 4700S

**Hardware pass.** All 26 texture frames at 128×96 matched the CPU reference pixel for pixel. Both fixed views covered all 1,024 texels with different uploaded images. The 24 animated frames also matched after decoding the saved PNG.

The [driver patch](../patches/round166-from-round160.patch) built successfully against the Round 160 tree. A CPU model of the assembled instructions and driver setup matched an independent renderer on 26 frames. The Python client also passed all 26 requests through a simulated ioctl.

The [compute shader](../tools/texture166.s) uses the two leading barycentric weights to select a texel from a shared 32×32 RGBA image. The second triangle of each pair reverses both axes to cover the opposite half of a panel. Signed cross products resolve depth before a single bounded memory read per pixel. Index 1024 holds a fixed background. Output alpha is opaque. This is affine nearest-neighbor sampling using a buffer load. The hardware texture sampler and native graphics pipeline remain untested.

The [test](../tools/check_texture.py) changes the image at fixed geometry using two address-tag patterns, checks all 1,024 texels per pattern, switches back to the existing maximum and scene shaders, then draws 24 views of overlapping panels. The new request uses the standard 250 ms cooldown. All 28 submissions completed through fence 65, including the two intervening shader checks. The kernel reported no guard changes or missing outputs. Playback timing in the [animation](texture166.png) is independent of GPU throughput.

## Round 167 — textured Lane Shift

The [textured game](../tools/lane_texture.py) uploads a 32×32 image with moving stripes each turn. The shader uses opposite halves of the image for alternating triangles. The CPU adds the grid, score and messages. The original flat-color mode remains available.

In a headless SDL run with synthetic key events, the game cleared eight waves, restarted, processed pause and resume, then hit an obstacle. The 36 raw GPU frames matched the CPU renderer at all 442,368 pixels before composition. All 36 submissions completed through fence 137 with no retries or guard changes. Every decoded [animation](lane167.png) frame matched the composed output.

The measured rate was 2.75 FPS with a 340 ms delay after each submission. Texture mode uses normal pacing throughout. The capture holds the result screens longer. Physical keyboard input and desktop presentation are still unverified in this mode. The driver again logged error -95 when disabling the fullscreen 3D power profile.

With the Round 166 driver already active, run this from a graphical session using the 4700S render node on your system.

```sh
python3 tools/lane_texture.py /dev/dri/renderD130
```

Space starts the game. A/D or the arrow keys steer. P pauses, R restarts and Escape exits.

## Round 168 — textured replay timing

The [replay](../tools/check_lane_texture.py) drove the same 36 turns with synthetic SDL events. Each raw GPU frame matched the CPU renderer and each composed frame matched the Round 167 animation. The driver completed all submissions through fence 209 with zero retries and no guard changes. The unsupported fullscreen power profile message persisted.

| Headless run | Wait after draw | Median draw call | Frame rate |
| --- | ---: | ---: | ---: |
| Round 167 | 340 ms | 22.18 ms | 2.75 FPS |
| Round 168 | 260 ms | 21.98 ms | 3.52 FPS |

The game now caches four repeating stripe images and still uploads one per turn. The shorter application wait accounts for most of the 28% gain. The 250 ms kernel cooldown remains in place. Draw time includes host work and log checks. Frame rate uses the 35 intervals between SDL presentations in dummy video mode. Desktop speed and sustained load remain untested.

With the Round 166 driver active, substitute the correct 4700S render node and run from the repository root.

```sh
python3 tools/check_lane_texture.py /dev/dri/renderD130 docs/lane167.png
```

The composed comparison includes text, so a different Pillow font can change the overlay even when the GPU comparison passes. The local run also checked cooling and kernel messages between submissions. The standalone script only checks rendering and replay.

## Round 169 — bounded texture trial

The [driver patch](../patches/round169-from-round166.patch) adds a separate, privileged texture timing trial. The default stays at 250 ms. A trial permits 11 shorter intervals between 12 consecutive texture jobs, with a five-second expiry. The kernel retains the ordinary deadline for other workloads. The limit applies across clients, so the test used an otherwise idle render node.

The headless [replay](../tools/check_lane_texture.py) used synthetic SDL steering. Each of the 36 raw frames matched the CPU renderer. All composed frames matched the Round 167 recording. The driver completed every fence through 81 without a retry or guard change.

| Segment | Driver minimum | Application wait | Kernel completion intervals | SDL rate |
| --- | ---: | ---: | ---: | ---: |
| First 12 frames | 125 ms | 135 ms | 154.0–160.1 ms | 6.30 FPS |
| Next 24 frames | 250 ms | 260 ms | 280.9–287.9 ms | 3.51 FPS |

The two segments use 11 and 24 intervals respectively, including the first normal interval after frame 12. The whole replay averaged 4.08 FPS. The driver reported zero trial frames remaining after frame 12 and again at the end. The fullscreen power profile operation still returned error -95.

A local monitor checked the fan, CPU temperature, kernel log and remaining frame budget. CPU Tctl peaked at 70.4°C during replay. This sensor cannot establish VRM temperature or power headroom. The published game keeps its normal pacing by default. This short run does not establish sustained performance or desktop presentation speed.

## Round 170 — repeated replay and interrupted capture

Three separate headless replays each ran 12 textured frames at the trial setting followed by 24 at normal pacing. All 108 raw frames matched the CPU renderer and all composed frames matched the earlier recording. The application reported zero retries. The timing monitor read the normal 250 ms setting after frame 12 and at the end of each run.

| Replay | First 12 frames | Next 24 frames | Kernel completions recovered |
| --- | ---: | ---: | ---: |
| 1 | 6.30 FPS | 3.51 FPS | 36 of 36 |
| 2 | 6.17 FPS | 3.47 FPS | 36 of 36 |
| 3 | 6.06 FPS | 3.43 FPS | 31 of 36 |

The machine shut down uncleanly before the final kernel log export finished. The application records survived. The previous boot journal provided 103 complete submissions through fence 287. The final five submissions lack independent kernel verification. The last thermal sample came after the last frame. Sampled CPU Tctl peaked at 68.75°C and the monitored fan stayed at or above 1,748 RPM. No saved panic or thermal shutdown record identified a cause. These sensors cannot rule out a power or VRM issue.

The new [checkpoint helper](../tools/frame_checkpoint.py) checks scheduler, shader and fence records together and syncs each accepted frame to a private local file. It passed an offline replay of all 103 surviving kernel records. It has yet to run live. This is a partial capture, and sustained stability remains unresolved.

## Round 171 — freeze diagnostics

The monitor reportedly stayed on during the freeze. Nouveau drove the display, while the 4700S ran the headless replay. The guard session closed about 47 ms after the last application frame, and the thermal logger sampled the host about 0.88 seconds after that frame. No display-driver fault appeared near the end of the surviving journal. These records establish some host activity after rendering. They leave the timing and cause of the freeze unresolved.

In this driver tree, both the enable and disable branches of the workload profile code print “failed to disable” on failure (amdgpu_gfx.c lines 2287–2293 and 2327–2333). The idle timeout is 1,000 ms (amdgpu_gfx.h line 61). The same warning appeared during earlier completed runs. It cannot identify which branch ran by itself.

The [heartbeat helper](../tools/host_pulse.py) streams only sequence numbers and elapsed milliseconds. For the idle test, a second machine ran the receiver over SSH and saved 32 consecutive samples with the largest gap measuring 250 ms. Local tests detected a broken stream, a sequence gap and a three-second timeout. No GPU workload was run during this check.

If the screen freezes while new samples continue arriving at normal intervals, userspace and the network are still making progress. If samples stop, check the network and receiver independently before drawing conclusions about power or a host lockup.

## Rounds 172–173 — client close and idle checks

The [opt-in patch](../patches/round172-from-round169.patch) applies to the Round 169 tree. The read-only module option `prime_no_profile172=1` takes effect only on device 13fd with `prime_compute_bind` enabled. It skips both workload profile callbacks while retaining ring isolation handling. It also logs power management, pending profile work, submission count, outstanding compute fences and failure state when the diagnostic client closes. The default behavior is unchanged.

The original ring begin callback sets the active flag even after the profile request fails. The idle worker then tries to release the profile after a one-second delay. The new close logs showed dynamic power management disabled. In that state the SMU profile function can return EOPNOTSUPP before sending a request. This explains why profile warnings could occur without an actual power transition.

| Test | Result | Remote heartbeat |
| --- | --- | --- |
| [Three clients](../tools/check_idle.py), two frames each | 6 pixel matches through fence 21 | 400/400 over 100 seconds |
| One headless Lane Shift replay | 36 pixel matches through fence 93 | 180/180 over 45 seconds |

The initial vector test also passed all 43,520 sums. All four test clients closed with zero active profile, pending profile work, submissions, outstanding compute fences and driver failures. No profile warnings were recorded after loading the patch. The replay used simulated input, the standard kernel cooldown and synchronous per-frame logging. It averaged 2.86 FPS with the diagnostic overhead. CPU Tctl peaked at 67.1°C during the replay.

The first replay exit check queried only messages after the last checkpoint. The checkpoint already contained the close event. Checking from the start of the replay confirmed a single clean close after the last completed submission. The host remained responsive during the ten-second observation after client exit.

The earlier freeze followed a different, longer workload. These shorter tests establish that the diagnostic mode works. They do not establish that the profile callbacks caused the freeze.

## Round 174 — three normal-paced replays

The [replay harness](../tools/replay_idle.py) ran the same headless Lane Shift course three times on the Round 172 diagnostic driver. Each client opened a fresh render connection, drew 36 frames with scripted steering, closed and spent ten seconds idle before the next check. Each frame was compared with the CPU reference and the original composed recording. Synchronous kernel logging was active throughout.

| Replay | Frames matched | Final fence | Headless FPS |
| --- | ---: | ---: | ---: |
| 1 | 36/36 | 165 | 2.85 |
| 2 | 36/36 | 237 | 2.86 |
| 3 | 36/36 | 309 | 2.77 |

All 108 kernel completions were recovered in both the incremental and full logs. The three close records showed zero pending profile work, submissions and outstanding fences. No retries or guard changes occurred. The separate observer recorded 400 consecutive heartbeats over 100 seconds with a largest gap of 251 ms. Sampled CPU Tctl peaked at 68.6°C and the monitored fan stayed at or above 1,748 RPM.

This test matched the earlier interrupted run's frame count. It kept the 250 ms kernel cooldown, used longer idle checks and disabled workload profile requests. These differences prevent attributing the earlier freeze to any one change. Physical display presentation and sustained faster operation remain unverified.

## Round 175 — neural steering and device selection

The [demo](../tools/prime_lane.py) runs on the experimental cyan_compute 1.8 interface. On a prepared system with only one non-boot GPU, run from the repository root with Python and Pillow installed.

```sh
DRI_PRIME=1 python3 tools/prime_lane.py game.png
```

The [selector](../tools/prime_device.py) also accepts the project alias `prime=1` or an explicit PCI selector such as `DRI_PRIME=pci-0000_01_00_0`. It checks the PCI identity and DRM version and refuses ambiguous selections. Both numeric selectors opened the same 4700S on the test machine. The full hardware run used `DRI_PRIME=1`.

The [training code](../tools/steering.py) fits a small network on the CPU using all 50 possible combinations of player lane and three blocked lanes. The [weights](../tools/steering.json) use multiples of 1/256. The network has ten inputs, fifteen hidden ReLU units and three output scores for left, stay and right. Its offline test measures agreement with the training policy across this finite state space. It does not measure generalization.

At the start of each wave the GPU evaluated the five possible lane positions for the current obstacle pattern. The CPU chose the largest score for the player's current lane, updated game state, added the HUD and saved the [animation](prime175.png). GPU inference and texture rendering shared a single render connection. All 16 matrix submissions, eight ReLU submissions and 32 textured frames matched independent CPU arithmetic and pixel checks. All 56 kernel completions were verified through fence 421. The observer received 260 consecutive heartbeats. The animation uses illustrative timings.

The selector is implemented in this client. Mesa RADV rejected the cyan_compute DRM node during Vulkan enumeration. The normal AMDGPU GEM, context and command submission interfaces are still missing from that node. Standard Vulkan games and general AI runtimes remain unsupported by this path.

## Round 176 — native AMDGPU memory and PRIME sharing

The [kernel patch](../patches/round176-from-round172.patch) adds an experimental headless mode for device 13fd. It registers the AMDGPU DRM device with its original per-file VM, TTM memory manager, GEM and PRIME implementations. The compute scheduler remains available for VM entity lifetime while the CPU updates page tables. This mode exposes a subset of AMDGPU queries and memory operations. Native command submission remains disabled.

The hardware run used the Round 172 configuration with `prime_native176=1`, `prime_render136=0`, `prime_no_profile172=1` and CPU page-table updates. This replaces the private cyan_compute node for that binding. The Round 175 demo still needs the private node. The two modes have separate capabilities.

* The kernel vector test passed 43,520 sums before registration. AMDGPU 3.64 reported device 13fd and 4 KiB VA alignment.
* The [memory test](../tools/native_memory.c) allocated a GTT page, mapped it on the CPU, mapped and unmapped a GPU virtual address and verified bidirectional writes across two independent render connections.
* The [cross-driver test](../tools/prime_import.c) exported a DMA-BUF, imported it on Nouveau, exported it back, and verified all 1,024 words with synchronized CPU access. This establishes buffer sharing. GPU writes and display scanout remain untested.
* With the Radeon ICD selected and `DRI_PRIME=1`, Vulkan enumeration advanced from an incompatible driver error to `AMDGPU_INFO_ACCEL_WORKING = 0`. The latter accurately reflects the absence of native submission. General Vulkan and AI clients still cannot run through this node.

Build the probes with the Linux DRM UAPI headers installed. Set the two variables to the corresponding render paths for the current boot.

```sh
cc -Wall -Wextra -O2 tools/native_memory.c -o native_memory
cc -Wall -Wextra -O2 tools/prime_import.c -o prime_import
./native_memory "$CYAN_RENDER" info
./native_memory "$CYAN_RENDER" memory
./prime_import "$CYAN_RENDER" "$NOUVEAU_RENDER"
```

## Round 177 — native compute queue submission

The 4700S executed its first verified user command through the standard AMDGPU CS interface in this project. The [driver patch](../patches/round177-from-round176.patch) adds an administrator-only diagnostic mode with one mapped compute queue and no graphics queues. The kernel vector check passed 43,520 sums before the render node opened.

The [native client](../tools/native_submit.c) created a context, mapped separate command and result buffers, submitted one memory write and waited for sequence 1. The GPU wrote the expected marker. All 1,023 neighboring words were unchanged. The client released its mappings and context. All 600 heartbeat samples arrived during the monitored run.

This verifies a command processor write. User shader dispatch, Vulkan and games still need separate tests. The client opened the 4700S render node directly. A separate Radeon-only Vulkan probe with `DRI_PRIME=1` passed the acceleration check and stopped in libdrm when the driver rejected a one-word `GB_ADDR_CONFIG` query at dword `0x263e`. No software fallback was counted.

The test used the Round 176 native configuration with `prime_cs177=1`. It keeps the kernel test queue for native submissions and excludes concurrent sysfs workloads. This experimental mode has no automatic scheduler recovery. Keep it isolated from desktop applications.

## Round 178 — neural inference through native AMDGPU

The [native inference client](../tools/native_ai.c) used the Round 177 queue to run the [trained steering model](../tools/steering.json) with standard AMDGPU command submission and fence waits. Each 16-workgroup dispatch used one baseline thread-management bit per shader engine. The GPU executed two FP32 matrix layers with a ReLU stage between them. The CPU provided inputs, compared every intermediate result and selected the largest output for each decision.

The first run matched all 1,536 FP32 values and all 32 steering decisions on a fixed subset of the training states. The guards stayed intact. The driver then drained and unmapped its queue cleanly. This checks execution correctness on those states, without measuring model generalization.

The client handles `DRI_PRIME=1` or `prime=1` by selecting the sole non-boot GPU and checking the AMDGPU device ID. It needs the administrator-only diagnostic mode. Ordinary Mesa selection and graphics queues remain separate milestones.

The [Round 178 patch](../patches/round178-from-round177.patch) serves the single cached GB_ADDR_CONFIG read used by libdrm and adds standard memory and IB limit queries. It leaves other register reads disabled.

On Round 178, libdrm initialized successfully. The client again passed 32/32 decisions. The driver reported 40 active CUs, which describes configuration and does not establish that every CU ran this workload. The installed RADV driver stopped at queue discovery. [Mesa 26.0.3](https://raw.githubusercontent.com/chaotic-cx/mesa-mirror/mesa-26.0.3/src/amd/common/ac_gpu_info.c) clears the compute queue count for GFX1013. This device reported family 143, external revision 0x84, discovery IP 10.1.3 and zero graphics queues.

Build the diagnostic with the DRM kernel headers available. From the tools directory, compile and pack the existing weights.

```sh
cc -O2 -Wall -Wextra -Werror -ffp-contract=off native_ai.c -o native_ai
python3 steering_weights.py > steering.bin
```

On an already validated test binding, the client reads the 2,048-byte model from standard input with `DRI_PRIME=1 ./native_ai < steering.bin`. It requires administrator access to this diagnostic node. Review and build the source locally before use. The client does not configure firmware, power or cooling.

## Round 179 — Vulkan compute with DRI_PRIME

With both NVK and a locally built RADV available, Vulkan listed the NVIDIA display GPU first by default. Setting `DRI_PRIME=1` put the 4700S first. Both tests used that first device and required AMD device ID 13fd. Neither test selected a GPU by scanning for a preferred vendor. The system Mesa installation was unchanged.

* **AI.** A GLSL compute shader ran both learned matrix layers and ReLU in one workgroup. All 512 hidden values and 512 output values matched the CPU reference. All 32 steering decisions matched the expected actions. The input and guards were intact. A BC-250 reference run passed too. The independent llvmpipe control failed in LLVM and was excluded.
* **Lane Shift.** The 4700S rasterized and textured the ship and obstacles with a Vulkan compute shader. The host supplied game state, background and HUD. All 393,216 RGBA pixels across 32 frames matched the reference before compositing. A second run through the SDL loop with automatic steering and the dummy video driver cleared eight waves. Manual input and on-screen presentation remain unverified. The recording uses fixed playback delays. It is not a performance benchmark.

[View the verified replay](lane179.png)

### Driver scope

The [Mesa patch](../patches/mesa-26.0.3-4700s.patch) targets [Mesa 26.0.3](https://archive.mesa3d.org/mesa-26.0.3.tar.xz). The tested archive SHA-256 was `ddb7443d328e89aa45b4b6b80f077bf937f099daeca8ba48cabe32aab769e134`. The patch retains a real single compute queue on this compute-only 13fd binding when explicitly enabled. It derives the ISA from compute IP 10.1.3, uses a GFX10 preamble and limits each shader engine to its baseline SA0 bit. It routes ordinary VRAM buffer requests to GTT. The original VRAM request failed during device creation and raised a kernel cleanup warning because the memory clear ring is offline. No VRAM clearing checks were disabled.

The Round 178 kernel binding still requires administrator access. The test exposes one compute queue and zero graphics queues. The GPU clock crystal frequency is reported as zero, so timestamps are unreliable. Stock Mesa, ordinary graphics games, sustained workloads, automatic recovery and general multi-user operation are unverified. Keep these changes local to an isolated test setup. Do not run a desktop or game launcher as root.

### Reproducing the bounded tests

Use a separate Mesa source directory. Apply the patch from the source root with `git apply /path/to/mesa-26.0.3-4700s.patch`. The tested build used these settings.

```sh
meson setup build -Dgallium-drivers= -Dvulkan-drivers=amd -Dllvm=disabled \
  -Dglx=disabled -Degl=disabled -Dgbm=disabled -Dplatforms=x11,wayland \
  -Dvideo-codecs= -Dbuildtype=plain -Db_ndebug=true -Dc_args=-O1 -Dcpp_args=-O1 \
  -Dvalgrind=disabled -Dlibunwind=disabled -Dbuild-tests=false
ninja -C build -j2 src/amd/vulkan/libvulkan_radeon.so src/amd/vulkan/radeon_icd.x86_64.json
```

Make a private copy of that JSON manifest and point its `ICD.library_path` to the absolute path of the new library. Use only a reviewed build and a trusted manifest. Keep the display GPU manifest in the list. The following environment belongs to the test process on an already validated binding.

```sh
export VK_DRIVER_FILES="/path/to/local-radeon.json:/usr/share/vulkan/icd.d/nouveau_icd.x86_64.json"
export AMD_4700S_TEST_KCQ=true DRI_PRIME=1 MESA_SHADER_CACHE_DISABLE=true
```

From the repository tools directory, build with a C compiler, Vulkan headers and loader, glslangValidator and spirv-val. The Python checks also use Pillow and SDL2.

```sh
bash build-vk.sh
python3 steering_weights.py > steering.bin
python3 vk_lane.py prepare course.bin
```

Only the reviewed Vulkan workers need device access. Run each separately and check the result before continuing. Use the same environment for each command.

```sh
./vk-ai probe
./vk-ai gpu < steering.bin
./vk-lane gpu < course.bin > frames.rgba
```

As a regular user, run `python3 vk_lane.py verify frames.rgba --record replay.png`. For interactive testing, `python3 play_vk.py -- ./vk-lane gpu` expects the worker to already have access. Under the current administrator-only diagnostic, keep SDL unprivileged and supply a separately authorized worker command after `--`. Use A/D or arrows to steer, P to pause and Escape to quit. The worker caps a course at 32 frames with 400 ms between submissions. The automated test used `SDL_VIDEODRIVER=dummy` and `--auto`.

## Graphics queue validation

The [offscreen Vulkan test](../tools/vk_triangle.c) checks the first enumerated device and requires a graphics queue. It builds a graphics pipeline with a vertex shader and fragment shader, draws one triangle into a 64 by 64 integer color attachment, and copies the result to a guarded host buffer. A CPU check covers every pixel. The diagonal avoids pixel centers, so edge tie-breaking cannot change the expected result.

| Device | Result |
| --- | --- |
| BC-250, 1002:13fe | One draw completed. All 768 triangle pixels and 3,328 background pixels matched. Both guards were intact. |
| 4700S, 1002:13fd, Round 178 kernel and Round 179 Mesa | DRI_PRIME=1 selected the 4700S. The test exited with status 5 before creating a device or submitting commands because there was no graphics queue. |

Run `bash build-triangle.sh` from the tools directory with the same build dependencies as Round 179. Select `./vk-triangle bc250` on the reference or `DRI_PRIME=1 ./vk-triangle 4700s` on the experimental setup with the appropriate ICDs. The program refuses a different device ID. It does not initialize the board or change any driver settings.

The new per-account build and isolated graphics queue diagnostic have compiled. Their hardware tests remain pending. A successful draw would establish offscreen rasterization. Window presentation and longer game runs require separate tests.

## Round 180 regular-user Vulkan offload

On the 4700S, one explicitly selected regular account ran the clients with `DRI_PRIME=1` and the local Round 179 RADV build. The loader listed AMD 1002:13fd first and NVK second. Loading the experimental module still needs an administrator.

* The native compute fence completed with the expected GPU marker and all 1,023 guard words intact.
* The steering network passed all 1,024 FP32 checks and 32 of 32 decisions with intact guards.
* Lane Shift cleared eight waves in 32 verified frames using automated input and headless SDL. The compute shader generated the frames. Display presentation and a Vulkan graphics queue remain unverified on this binding.

The [incremental driver patch](../tools/round180.patch) applies to the Round 178 lab tree. It keeps administrator-only submissions by default. An opt-in host UID still needs render-node access. The [allocation check](../tools/round180-gtt.c) verified GTT allocation and rejection of VRAM creation and placement changes. Use only on an isolated test system with trusted workloads. GPU timestamp frequency still reports zero.

## Round 181 graphics precondition and Round 183 retest

The regular-account compute driver unbound cleanly. The second probe stopped before MAP_QUEUES with active=1, mapped=0, empty pointers and no fault for 1,000 polls. Its graphics base matched RB0 at CP halt and differed from the compute base. Compute unmap and KIQ stop succeeded. This does not measure graphics packet execution.

Round 183 shares the Round 84 halted, idle, unmapped RB0 check with the asynchronous test. It clears an active RB0 only after checking all graphics queue pointers, selection, dequeue, status and VM faults. It requires both active indicators to clear before proceeding. No changes to the mapping, scratch, clear-state fence, unmap or compute recheck requirements.

* An initially inactive queue on a fresh boot would leave the warm-reload explanation open.
* If the guard refuses, inspect RB active, queue status and CP status before changing code.
* If the active bits clear, use the Round 181 mapping and execution checks. The controlled test exposes compute only after graphics teardown.
* A failed teardown requires a fresh boot. Never run this as a third probe on the Round 181 boot.

The [graphics test](../tools/round181.patch) applies after Round 180. The [idle queue change](../tools/round183.patch) applies on top of that. The [log checker](../tools/round183-check.py) requires positive evidence at each stage. Round 183 awaits hardware testing.

## Round 184 graphics indirect buffer and interrupt test

This is an opt-in kernel diagnostic for the 4700S. Hardware results are pending. It runs only after the Round 183 graphics mapping, scratch packet and clear-state fence succeed. It leaves the graphics scheduler disabled.

The [driver change](../tools/round184.patch) uses 32 bytes in the unused half of an existing pinned command page. The graphics queue fetches it through VMID zero. An indirect WRITE_DATA targets a separate word in the queue test's writeback allocation. A following RELEASE_MEM writes its own completion marker and requests an interrupt. The handler watches graphics pipe zero, queue zero. The [checker](../tools/round184-check.py) also requires an unchanged guard, a fault-free queue, restored interrupt settings, confirmed unmap and a healthy compute queue.

| Observation | Interpretation |
| --- | --- |
| No indirect marker or fence | Check the graphics read pointer, GART mapping and VM faults before retrying. |
| Indirect marker only | The command ran. Inspect RELEASE_MEM and completion visibility. |
| Fence only | Check the indirect packet and its write destination. A fence alone cannot validate the payload. |
| Both markers, no interrupt | Inspect the graphics interrupt enable, IH entry and queue identification. |
| Both markers, guard intact and interrupt delivered | Check teardown and compute regression results before testing a scheduled graphics job with a user VMID. |

Even a successful kernel test would leave desktop presentation and ordinary 3D games unverified.

## Round 183 hardware result and Round 185 startup test

The 4700S reported an active, unmapped RB0 on the first diagnostic load after a cold boot. Both active indicators cleared immediately under the idle checks. KIQ executed the marker after MAP_QUEUES in four polls. Graphics ACTIVE returned to one but MAPPED remained zero over 1,000 polls with the graphics processors halted. The test stopped before scratch submission. The unmap marker timed out and shutdown was unconfirmed. This state requires a fresh boot.

The CP status sampled **after** the unmap attempt was 0x84008000 (CP_BUSY, CE_BUSY and PFP_BUSY). This does not establish what was busy before unmap. The original graphics ring base was already visible before mapping, so the base alone cannot prove the new descriptor loaded.

The upstream asynchronous path starts graphics after the KIQ mapping step. The [Round 185 change](../tools/round185.patch), applied after Round 184, verifies the queue descriptor address, ring address and size, pointer destinations, doorbell, VMID and empty pointers before startup. It records MAPPED while halted and requires it after startup before sending the scratch packet. The [result checker](../tools/round185-check.py) also requires the indirect write, interrupt, unmap and compute queue recheck. The [synthetic cases](../tools/round185-fixture.py) exercise both halted MAPPED values and reject a missing live mapping. Round 185 has no hardware result yet.

## Round 185 results and Round 186 reference correction

The 4700S passed the halted descriptor checks. The graphics base, MQD, read and write pointer destinations matched the requested addresses. CE and ME primed in 17 and 18 polls. CP_ME_CNTL and CP_STAT reached zero. The test stopped before submitting the scratch packet because ACTIVE was one and MAPPED was zero after graphics startup. The unmap marker and halt timed out. A fresh boot is required after that result.

On the working BC-250, [read-only snapshots](../tools/round186-reference.py) bracketed a successful offscreen Vulkan draw. Both queue selectors were zero and async_gfx_ring was enabled. The draw checked 4,096 pixels and guards with 768 triangle pixels and zero errors.

| BC-250 sample | ACTIVE | MAPPED | WPTR | HQ_STATUS0 |
| --- | ---: | ---: | ---: | ---: |
| Before draw | 1 | 0 | 0x800 | 0x40000000 |
| After draw | 1 | 0 | 0x900 | 0x40000000 |

These samples cannot tell whether MAPPED changes during execution. They do show that requiring it to be one before submission would reject the healthy reference.

The [Round 186 patch](../tools/round186.patch) applies after Round 185. It checks ACTIVE, descriptor addresses, doorbell selection, dequeue state, VMID and faults while logging MAPPED. It still requires both queue bits clear before mapping and after unmapping. The [checker](../tools/round186-check.py) requires graphics scratch, fence, indirect write, interrupt, guard, teardown and compute recheck evidence. [Synthetic tests](../tools/round186-fixture.py) cover both live MAPPED values. The new 4700S hardware test is pending.

## Round 186 result and Round 187 graphics firmware layout

The 4700S accepted the graphics doorbell. The write pointer advanced to 0x100, the read pointer stayed at zero and the scratch value remained 0xcafedead. PFP, ME and CE each reported a primed instruction cache but their instruction pointers all stayed at 2. No VM fault was reported. Queue shutdown timed out, so the next run requires a fresh boot.

The Round 87 readback verified that hardware received the selected words. It did not establish that the driver selected the right words. The installed Cyan graphics firmware files each have a 256-byte package header inside the region identified by the Linux firmware header. The old direct loader started 256 bytes early for both instructions and jump tables. The first 64 words it uploaded to each table were zero and the last 64 intended words were omitted.

| Engine | Version | Corrected table words | Nonzero words |
| --- | --- | ---: | ---: |
| PFP | 0x94 | 128 | 128 |
| CE | 0x25 | 96 | 96 |
| ME | 0x63 | 128 | 128 |

The [Round 187 patch](../tools/round187.patch) applies after Round 186 and changes the opt-in graphics queue diagnostic for these specific direct-load images. It validates all three layouts, stages the payloads in GTT and checks four hardware table entries per engine before queue startup. The firmware files are unchanged.

The [layout test](../tools/round187-layout.py) compiled the actual C validator, checked the three installed images and rejected ten invalid cases per image. The [log checker](../tools/round187-check.py) and [synthetic cases](../tools/round187-fixture.py) require the table samples and graphics execution evidence. Hardware results for this change are pending.

The [offline staging test](../tools/round187-staging.py) compiles the GTT copy and jump-table upload statements from the patched driver. It verified all 352 table words, each engine's address and version writes, the copied bytes, zeroed tails and buffer guards. The original path also matched its expected inputs. These are simulated register writes. Run the test with the patched `gfx_v10_0.c` path as its only argument on a host with the three Cyan firmware files installed in XZ format.

## Round 187 hardware result and Round 188 firmware placement test

All 12 sampled entries matched the corrected PFP, CE and ME jump tables. The graphics queue descriptor passed its checks. The first graphics command still timed out. The instruction pointers remained at 2, the write pointer reached 0x100, the read pointer stayed zero and scratch stayed at 0xcafedead. All three caches showed 0x22 and no VM fault was reported. Queue shutdown was unconfirmed. The corrected image offsets alone did not restore execution.

The working compute engine uses the reserved memory region. Round 187 placed the graphics firmware in GTT. The [Round 188 patch](../tools/round188.patch) allows the existing local allocation path for the corrected images in the isolated queue test. It checks placement, copies and reads back the complete padded images through the kernel mapping, and flushes HDP after each successful copy. The graphics command ring stays in GTT. This test changes both placement and copy visibility, so a positive result would need a follow-up to separate them.

The [staging test](../tools/round188-test.py) exercises the actual helper with simulated memory and error paths. The [checker](../tools/round188-check.py) and [fixtures](../tools/round188-fixture.py) require three local readbacks, jump-table checks, scratch execution, fence and interrupt completion, clean queue shutdown and compute recovery. Hardware results are pending.

If the PCs advance, check scratch and fence completion separately. If they remain at 2, compare the ring control readbacks with the BC-250 value of 0xa0080a. The 4700S reported 0x80a for the graphics descriptor control in Round 187. The differing bits encode MIN_AVAILSZ and MIN_IB_AVAILSZ.

## Round 188 graphics queue execution

The 4700S passed its kernel graphics queue test. In Round 187 the management and compute queues both wrote `0xdeadbeef`, but graphics left `0xcafedead` unchanged and its read pointer stayed at zero. In Round 188 the graphics queue wrote `0xdeadbeef` and both pointers reached `0x100`. The clear-state fence completed in four polls. A separate graphics indirect buffer wrote `0x1840babe`, signaled fence `0x1840f00d`, preserved guard `0x1840face` and delivered the interrupt. Queue teardown and the subsequent compute check passed.

This run kept the corrected firmware offsets, moved the graphics firmware to reserved local memory and added an HDP flush. The test did not isolate those two changes. The descriptor control remained `0x80a`.

The regular-user Vulkan compute regression passed with `DRI_PRIME=1`, including 1,024 FP32 values, 32/32 decisions and 32 verified headless game frames. The kernel unmapped graphics before exposing the render node. A userspace graphics draw on this board remains unverified.

## Round 189 repeat and Round 190 scheduler fix

A second hardware run passed the graphics scratch write, clear-state fence, indirect buffer, interrupt and compute queue recheck. This time the kernel kept the graphics queue mapped through the recheck. Render node registration then failed with `-EINVAL`. Graphics and compute both unmapped cleanly. No userspace work ran on this build.

The diagnostic path returns from `amdgpu_device_ip_init` before `amdgpu_device_init_schedulers`. Compute creates its scheduler in `gfx10_sched119`. Round 189 required an existing graphics scheduler without creating one. Round 190 initializes one with a single outstanding job, logs the prerequisites and pairs scheduler cleanup with interrupt release. The hardware result is pending.

For source review, apply `tools/round189.patch` then `tools/round190.patch` to the Round 188 driver. The experimental option `prime_gfx189` defaults off. The lab scheduler uses an unbounded kernel timeout, so a failed submission can require a power cycle. This is unsuitable for a production desktop. The private RADV build adds `tools/mesa189.patch` after the compute changes to keep GTT allocation and the limited compute mask when graphics is exposed.

The next checks are separate regular-user submissions via `tools/round189-compute.c` and `tools/round189-gfx.c`. Each requires one available ring of each type, its own marker, a completed fence and 1,023 unchanged guard words. A graphics draw still needs pixel verification.

## Round 190 regular-user graphics submission

A regular user submitted independent command buffers to the 4700S graphics and compute queues through the DRM render node. Each returned sequence 1, signaled its fence, wrote its own marker and preserved 1,023 guard words. The missing graphics scheduler was confirmed at probe. Scheduler initialization and interrupt setup both succeeded.

With both Vulkan drivers available, `DRI_PRIME=1` selected PCI ID `1002:13fd` and RADV reported graphics family 0. The offscreen triangle submission returned successfully but the two-second fence wait timed out. No pixel result was obtained. Process exit remained blocked on a fence during GPU virtual memory cleanup. PCI configuration still responded in D0 while the sampled graphics registers all returned ones. That readback does not establish a power failure. The stuck client still held a driver reference, so no hot unload was attempted.

The [staged Vulkan test](../tools/vk_stages.c) accepts a device argument and one of `empty`, `update`, `clear` or `draw`. Build with the same generated vertex and fragment headers as the triangle test. The BC-250 passed all four stages, including exactly 768 covered pixels out of 4,096 for the draw. Testing these stages on the 4700S is pending. The prior AI and headless game results were on a compute-only binding.

## Round 191 Vulkan compute and graphics together

With both GPU drivers available, `DRI_PRIME=1` placed the 4700S first. On one driver binding the selected regular user ran the following tests in sequence.

| Test | Result |
| --- | --- |
| Native compute and graphics | Both completed again after idle with intact guards |
| Vulkan compute family 1 | 1,024 FP32 values and 32/32 decisions passed |
| Lane Shift on compute family 1 | 8 waves, 32 verified headless frames |
| Vulkan graphics family 0 | Empty command buffer and buffer update passed |
| Attachment clear and readback | Fence timed out before the application draw stage |

The earlier Mesa workaround hid the compute queue once a graphics queue existed. Apply [mesa191.patch](../tools/mesa191.patch) after the earlier Mesa changes. With the opt-in flag and the tested device and IP checks, the driver preserves the single reported compute queue alongside graphics. The [dual queue client](../tools/dual_queue/vk_4700s.c) requires a dedicated compute family in GPU mode. Build as before with the existing shader headers on the include path. The game used SDL dummy video. Interactive display and conventional 3D gameplay are still unverified.

The graphics registers read all ones before Vulkan and after successful submissions. Both memory hub values remained 0x460. That combination cannot identify a graphics power failure. Both boards reported 16 render backends with mask 0xffff. The [split test](../tools/vk_split.c) adds a fence before image readback. The BC-250 passed all stages including 768 covered pixels and also passed a draw with `RADV_DEBUG=nodcc,nofastclears`. Round 192 will try this diagnostic configuration on the 4700S. A pass would require follow-up runs to separate the two flags and the change in submission boundaries.

## Round 192 draw without attachment clear

The regular-user launcher passed all 32 headless frames. The steering model again passed 1,024 FP32 values and 32/32 decisions. Native compute and graphics submissions, the empty Vulkan submission and a Vulkan buffer update also passed.

The [full-coverage triangle](../tools/vk_full.c) uses a 64 by 64 scissor and a larger viewport so every pixel has a defined shader result without clearing the attachment. The first fence covers rendering. Image readback is recorded and submitted only after that fence completes. With `RADV_DEBUG=nodcc,nofastclears`, the BC-250 completed both fences and matched all 4,096 pixels. The 4700S timed out at the rendering fence. This failure therefore occurs without an attachment clear or an image copy. It does not isolate a particular shader or graphics block.

The native binding bypasses the earlier diagnostic WGP wake request. The successful compute path uses a restricted shader mask, while graphics can schedule more broadly. [Round 193](../tools/round193.patch) adds an opt-in call to the existing mode 913 routine after compute drains and before graphics queue mapping. It verifies all four banks and rechecks the compute queue. The [log checker](../tools/round193-check.py) requires those results as well as native queue setup. Hardware verification is pending. This test changes the power policy and is limited to the small diagnostic workloads. Sustained gaming and the safe power envelope remain unverified.

## Round 193 Vulkan graphics and inference

On one driver binding, a regular user selected the 4700S (`1002:13fd`) with `DRI_PRIME=1` and the experimental RADV build. The test rejected other first devices. Compute family 1 passed 1,024 FP32 checks and 32/32 steering decisions with intact guards. Graphics family 0 rendered a triangle and two complete automated runs of Lane Shift.

![Triangle readback](triangle193.png) ![Lane Shift frame 16 with the CPU overlay](lane193.png)

The [WGP wake patch](../tools/round193.patch) ran after the compute test and before graphics queue mapping. All four banks read SPI and always-on masks of `0x1f`. PG changed from `0x800000` to `0x800008`, LB read `0x1f` and MAX read `0x14`. The safe-mode sample was `safe=0 cmd=0x0`, so entry remains unconfirmed. This result leaves the individual contribution of each register and coverage of all 40 CUs open.

The draw that timed out in Round 192 passed with the same debug options. With RADV_DEBUG unset, the single-submit triangle passed all 4,096 pixels, including 768 covered pixels, plus guards. The game also ran with RADV_DEBUG unset. Its graphics worker draws four textured triangles per frame using vertex and fragment shaders. For the first run, all 32 raw 128×96 RGBA frames matched both the BC-250 graphics output and an independent CPU reference byte for byte. The 1,572,864-byte stream has SHA-256 `1eec83e75636cba757d8f936756db00117fbdc40b08d47fc32b4b16b49d7e8cd`. The second run repeated inference and cleared eight waves with all frames verified.

From tools, run `bash build-lane-gfx.sh` with Vulkan headers, the loader, glslangValidator and spirv-val installed. In the configured test environment, run `SDL_VIDEODRIVER=dummy DRI_PRIME=1 python3 play_vk.py --auto -- ./vk-lane-gfx 4700s`. The worker requires the existing experimental driver and Mesa setup on the 4700S. For the triangle capture, generate the headers with `bash build-triangle.sh`, then build `vk_capture.c` in place of `vk_triangle.c`. The capture requires a fresh output filename.

The board owner subsequently confirmed interactive desktop play. The game displays GPU-rendered images through SDL after CPU readback. The two automated runs used the SDL dummy backend. The CPU runs game logic, reads back images and adds the overlay. The test deliberately spaces frames by at least 450 ms. GPU timestamps remain unreliable. Direct presentation, sustained load and commercial games remain untested.

## Round 194 rotating cube and hardware depth

With the same Round 193 driver binding and experimental RADV setup, `DRI_PRIME=1` selected the 4700S (`1002:13fd`) on graphics family 0. A 36-vertex draw projects all six cube faces with perspective, interpolates UVs and reads a 16×16 tile from a storage buffer. The pipeline uses a D32 float depth attachment, depth writes, LESS comparison and no face culling. This exercises depth testing. Sampled-image filtering remains untested.

![GPU readback of 30 cube poses](cube194.gif)

Each 128×96 run drew 30 distinct poses, then repeated the first two with face order reversed. Both repeated images were identical to the originals. Disabling depth testing in a BC-250 control build changed 2,817 and 2,772 pixels respectively when reversing order. The control demonstrates that draw order matters without depth testing.

All 32 images from the 4700S matched the BC-250 byte for byte at both 450 ms and 100 ms of added delay per frame. SHA-256 of each 1,572,864-byte stream was `2bb194c60bfc0882a280d588a7f45c888ea4e5fcbf8f09961e8b5f553759afb0`. The GIF contains the first 30 frames at 450 ms each. Decoding it reproduced the raw pixels exactly. Both tests used SDL dummy video with CPU readback. The delays are pacing controls, not GPU benchmarks. No reset or timeout appeared in the kernel log.

In the existing test environment, run `bash build-cube-gfx.sh` from tools, then `DRI_PRIME=1 python3 show_cube.py 4700s`. Use `--save file.rgba` for a new raw output file, `--compare reference.rgba` for full-frame comparison and `--quick` for the shorter delay. The viewer exits after 32 frames or on Escape.

## Round 195 sampled texture fault

The Round 194 cube read its tile from a storage buffer. The next test used a 16×16 RGBA8 UNORM image with a combined sampler, a buffer-to-image upload and linear filtering. On the BC-250, 32 frames contained 1,917 distinct RGBA values with linear filtering versus 17 with nearest filtering. The two streams differed at 53,273 pixels.

The 4700S reported a GFXHUB read fault from TCP on VMID 5 at GPU page `0x800000002000`, status `0x0050113c`. The two-second Vulkan fence timed out. Cleanup was waiting in `amdgpu_vm_clear_freed` via `amdgpu_sync_wait`. The faster run was skipped. No driver unload was attempted with work pending.

Upload, draw and readback shared a submission. The reported client alone cannot identify which operation faulted. Two follow-up workers produced the same 32 filtered frames on the BC-250. The first uses a CPU-filled linear image and separately fences its initial layout transition. The second keeps optimal tiling and fences the upload before drawing. Both still need testing on the 4700S. A successful linear run would verify hardware sampling. A separate upload timeout would narrow the issue to the upload or its transitions. If upload completes and drawing fails, isolate sampling from color readback next.

## Round 196 CPU-filled sampled image

The native compute and graphics checks passed on a fresh boot. The linear-image worker filled a host-visible RGBA8 image using a 256-byte row pitch. It completed a separate layout-transition fence. The first draw and readback submission then timed out. GFXHUB reported a TCP read fault on page `0x800000002000` with VMID 3 and status `0x0030113c`. Round 195 faulted on the same page with VMID 5. This reproduces the failure without a GPU buffer-to-image upload. The draw and color readback still share a fence. The pending fence prevented further submissions, so the split optimal-image run was skipped.

On the BC-250, a diagnostic build traced a 256 KiB allocation at `0xffff800000002000`. Its low 48 bits match the fault page. Its size and 32-bit allocation flag are consistent with the first RADV shader arena (Mesa 26.0.3, `radv_constants.h` and `radv_shader.c`). This does not identify the allocation on the 4700S.

The next worker requests lower virtual addresses and uses a matching zero upper prefix for 32-bit addresses. The comparable BC-250 allocation moved to `0x12000`. Both address layouts reproduced all 32 reference frames exactly. The change is confined to the test process. A fault that moves with an allocation would help identify the affected resource. A pass would implicate address placement or its effect on shader generation. The 4700S result is pending.

## Round 199 fault containment

The lower-address run still timed out. The reported page moved with the address layout. This observation does not identify a cause. The sampled-image launchers have been disabled locally.

The [containment patch](../tools/round199.patch) targets the Round 193 experimental native binding. After unresolved user GFXHUB faults, it refuses new native opens and submissions, checks queued VM jobs before issuing work, and rejects further native ioctls through the main dispatcher except device information. The fault state stays latched for the module lifetime. A job already issued can remain outstanding.

Native WAIT_CS and GEM_WAIT_IDLE cap long deadlines at five seconds and preserve polling and shorter deadlines. Context fence reuse also has a five-second limit. The file flush path requests a two-second scheduler drain budget. On a fault or unsuccessful drain it attempts to retain a file reference for each pending graphics or compute ring fence, deduplicated per file and fence. The callback drops the reference upon signaling. No forced completion, early unmapping or automatic reset was added.

These bounds do not cover every kernel wait or guarantee bounded exit. Normal blocking teardown remains the fallback if a hold cannot be registered. A permanently stalled fence can retain the file, mappings and module reference until reboot. Recovery on this binding remains unverified.

The module compiled for the local kernel. The patch applied cleanly to the baseline and reproduced all five source files. The [offline check](../tools/round199-check.py) compiles the helper code with simulated files and fences. It covers deadlines, error precedence, empty slots, allocation failure, callback timing, duplicate closes and two pending fences. Run it with Python 3 and the patched amdgpu source directory as its argument. It does not exercise kernel locking or GPU hardware.

The patched driver was subsequently loaded on a fresh boot and its build ID verified. Both native queue checks passed. With DRI_PRIME=1, the inference test passed 1,024 FP32 checks and 32/32 decisions. All 32 storage-buffer cube frames matched the BC-250 reference, including both reversed draw orders. Lane Shift cleared eight waves in 32 verified frames. Both graphics checks used SDL dummy video. SDL reported input-device permission errors, so this run did not verify interactive controls.

The module reference count returned to zero after each workload and after three additional open, duplicate and close cycles. No GPU page fault, fence timeout or GPU reset appeared in the captured kernel log during these checks. This verifies normal operation and cleanup only. The sampled-image diagnostics stayed disabled, and the fault handling and recovery paths remain unverified on hardware.

## Round 200 hardware texture sampling

The 4700S rendered a filtered, textured cube with D32 depth using the Round 199 kernel and a separate Mesa 26.0.3 RADV build. All 32 offscreen frames matched the BC-250 byte for byte, including two reversed draw orders. The worker exited normally, the module reference count returned to zero, and no GPU page fault, fence timeout or reset appeared during the run.

![Fourth frame from the 4700S GPU readback](texture200.png)

**Evidence.** In both address layouts, the reported fault page coincided with the page containing shader code and constant tables. The image descriptor pointed to the allocated image. Moving allocations lower changed the reported address and left the timeout unresolved. The TCP read report alone cannot identify the responsible instruction.

**Workaround.** The [Mesa patch](../tools/round200-radv.patch) raises the large-constant lowering threshold from 16 to 128 bytes for vertex and fragment shaders on GFX1013 device 13fd only. In this shader pair the PC-relative constant reads disappeared, the descriptor words stayed identical, and the hardware `image_sample` instruction remained. The result is consistent with an interaction involving shader constants. Other code generation changes and the kernel revision also differ from the earlier failed run. The precise cause and which shader stage matters remain open.

**Scope.** One guarded run with a CPU-filled 16×16 linear RGBA8 image, 30 distinct poses and two depth checks. The 32 raw 128×96 RGBA frames matched both BC-250 reference captures using the same Mesa version. SHA-256 was `418758b08983f1a5f7ca275c4057d95022b25f817b504065a167e12f032dd198`. This leaves GPU texture uploads, optimal tiling, sustained workloads, presentation and recovery after faults unverified for this build.

## Round 201 vitetris

The original [vitetris game](https://github.com/vicgeralds/vitetris/tree/744b5090a6d1315cd7b818e5276ed90ba0f3df23) ran with a custom offscreen Vulkan terminal renderer. Game logic and input processing stayed in vitetris. The renderer converted terminal cell data and the supplied bitmap font into 384×400 RGBA frames. This exercises game rendering through a custom frontend, without native game support for Vulkan.

**Partial hardware result.** RADV selected the 4700S (1002:13fd). Three frames matched the independent glyph reference byte for byte. The fourth fence timed out and the kernel reported a GFXHUB read fault with TCP identified as the client. The cause remains unknown. Round 199 containment blocked further native submissions and deferred release. One module reference remained. The renderer was disabled and the driver was left loaded. No sustained hardware gameplay or live presentation was verified.

**Separate software result.** An alternative renderer passes glyphs and colors as per-instance vertex attributes. It matched the saved 4700S frame and completed 11 checked game frames with three scoring drops using Mesa software Vulkan. It remains unverified on the 4700S. The standard terminal game also launched and exited cleanly.

## Round 202 window presentation and VM initialization

The Round 199 kernel and Round 200 RADV build passed a small inference workload on the 4700S. All 1,024 FP32 values and 32 steering decisions matched, with guards intact. A replacement Vulkan terminal renderer for [vitetris](https://github.com/vicgeralds/vitetris) used instanced glyph quads. It verified 11 offscreen gameplay frames against an independent pixel reference and scored 50. Both runs released their module references. This was a short test with scripted input.

The [Mesa presentation patch](../tools/round202-wsi.patch) applies on top of Round 200. It uses host presentation on the 13fd device without SDMA queues, leaves drawing on RADV and checks the WSI fence result before presenting. Stock vkcube selected the 4700S and a private X display captured a visible cube. The six-frame run did not finish. GFXHUB reported several read faults identifying TCP, the process exceeded its external deadline, and the kernel deferred release with one module reference outstanding. The private WSI wait limit does not cover every application or kernel wait.

The [kernel patch](../tools/round202-vm.patch) addresses a separate initialization gap. The early return in amdgpu_device_init skips GMC late initialization. The patch calls the normal VM invalidation engine allocator before exposing the native queues. It checks that graphics and compute receive distinct engines and records a page-table root comparison if a fault occurs. The snapshot can race a context switch. The missing allocation has not been established as the cause of the faults. The module built and [log checker](../tools/round202-engines.py) passed synthetic controls. Hardware verification is pending.

Luanti 5.18.1 loaded Minetest Game in a local 3D world through Zink and software Vulkan as a control. This is not a 4700S gameplay result. No system graphics libraries were replaced.

## Round 203 graphics and inference

The 4700S completed native compute and graphics submissions. Each returned the expected marker with all 1,023 guards intact. The small Vulkan inference check matched 1,024 FP32 values and 32 of 32 steering decisions.

Luanti selected the 4700S through Zink and RADV on a private X server. It loaded shaders and selected the local world, then crashed before joining. The kernel reported GFXHUB faults with a TCP read report. The driver blocked further submissions and deferred release on VM and graphics fences. A module reference remained outstanding. Mesa reported buffer allocation failures. These observations do not establish that the system ran out of RAM.

The fault snapshots reported VMID 3, matching hardware and software root values, and a clear valid bit. Both values could have been zero. A snapshot after a fault cannot establish what the job used at submission.

The previous build timed out on the larger SqueezeNet model. Its CPU and BC-250 controls agreed on the top five predictions. The 4700S has no verified SqueezeNet result yet. The small inference result does not establish general model support.

The [Round 203 exit patch](../tools/round203-drain.patch) adds a bounded wait during process exit and holds references for pending VM fences. Its [offline checks](../tools/round203-check.py) use simulated fences. This protects cleanup while a fence is pending and does not guarantee recovery.

The [Round 204 diagnostic patch](../tools/round204-vmid.patch) checks the job root before VMID allocation and requests pipeline synchronization and a VM flush on reuse. It records whether each sampled root was zero without publishing addresses. Hardware validation is pending. Apply the patches in order to the corresponding experimental tree.

## Round 204 queue and inference results

Native compute and graphics passed on the 4700S. Each fence completed with its expected marker and 1,023 intact guards. The small Vulkan model matched all 1,024 FP32 values and 32 steering decisions.

SqueezeNet v1.1 used one queue family for transfer and compute. Three graphics jobs reached VMID allocation with ID 7 and a valid page directory. All three already requested a flush. The application returned no predictions within 25 seconds. The captured kernel window showed no page fault or GEM page-table cleanup error. Release was deferred for both VM and graphics fences and a module reference remained. A valid root at scheduling time cannot establish whether all later memory accesses succeeded.

The [layer-by-layer ncnn runner](../tools/round205-infer.cpp) retains GPU tensors between submissions and checks each completion. On the BC-250 it completed the input upload and 74 subsequent layer checks. All 1,000 output probabilities agreed with the CPU control within 3.4 × 10⁻⁷ and the top five indices matched. This is a reference result only.

The [Round 205 patch](../tools/round205-vmid.patch) blocks new diagnostic submissions when an exiting process has exhausted or interrupted its wait and its VM reservation still has pending fences. It logs the emitted, software-completed and writeback fence sequences. A false positive can leave this diagnostic binding unavailable until restart. No fence is forcibly signaled.

An optional scheduler setting limits GFXHUB user VMIDs to 1–3 on the experimental 13fd binding. Previous faults reported different IDs on different runs. There is no evidence yet that limiting IDs fixes the stall. The [offline checks](../tools/round205-check.py) covered 1,024 scheduler configurations and 192 exit cases. Hardware validation is pending.

## Round 205 first convolution and fence accounting

On the 4700S, native graphics and compute both completed on VMID 3. The small Vulkan model matched 1,024 FP32 values and 32 steering decisions. SqueezeNet v1.1 completed its input upload but did not report completion of layer 2, the first convolution, before the 45-second deadline. There were no predictions. No new GPU page fault appeared in the captured interval.

At exit, the graphics ring had emitted sequence 10. Software completion and hardware writeback both showed 9. The compute ring showed 13 for all three values. A missed completion interrupt alone would not explain the sampled writeback. The driver blocked further submissions and deferred release. The pending reference prevented an in-place reload.

## Round 206 Mesa compute mask

The experimental Mesa fork still forced a single CU bit in shader array 0 for each engine in its GFX10 compute preamble. RADV uses this preamble on graphics and compute queues. The [Mesa patch](../tools/round206-mask.patch) preserves that default and honors an explicit mask accepted by Mesa. It applies on top of the experimental tree. The [offline check](../tools/round206-check.py) verifies the mask calculation using the patched ac_cmdbuf.c file.

With the private library and AMD_CU_MASK=0xf, the BC-250 reported four eligible CUs per shader array across four arrays. It completed all 74 layer checks after upload. The 1,000 output probabilities matched the CPU control within 2.65 × 10⁻⁷ and the top five indices agreed. The BC-250 uses a different PCI ID, so this control cannot validate the 4700S-specific branch on hardware. Mask eligibility does not measure actual CU utilization. The later 4700S run used the revised mask below.

## Rounds 207 to 209, game input and SqueezeNet

The [revised experimental Mesa mask](../tools/round207-mask.patch) replaces the Round 206 change on the same baseline. With the tested explicit mask it makes both halves of WGP0 in shader array 0 eligible on each engine. Four eligible CUs do not establish actual occupancy. The [offline mask check](../tools/round207-check.py) reads the patched ac_cmdbuf.c alongside it.

On the 4700S, native graphics and compute markers passed. The steering model matched all 1,024 FP32 values and 32 decisions. Dungeon Crawl Stone Soup ran in an isolated profile. Its terminal game logic ran on CPU and a custom Vulkan renderer drew the glyphs on the 4700S. Seven arrow-key events in a private X display produced eight matching frame hashes against the CPU control, including opening a door on turn four. SDL handled presentation and F10 exited cleanly. Native 3D game compatibility remains open.

**The 4700S hung during SqueezeNet.** The durable trace records 72 completed layers (2 through 73) and submission of layer 74. No completion or probability output was recovered. This identifies the last recorded operation. The cause remains unknown. Avoid repeating that run.

The [alternate ncnn client](../tools/round209-infer.cpp) replaces global average pooling for this particular SqueezeNet v1.1 model with a Vulkan shader. Each invocation averages 256 samples for four channels without a shared reduction. The BC-250 completed all 74 stages with the same top five as the CPU and maximum absolute error of 1.20e-7 or less across 1,000 probabilities. Local software Vulkan failed during LLVM compilation at layer 2. The replacement remains unverified on the 4700S.

## Rounds 210 to 212, inference and stalled waits

**Avoid the earlier 4700S pooling workloads.** A separate run used CPU-generated SqueezeNet features as input to the alternate pooling shader. The BC-250 matched all 1,000 pooled values exactly and all final probabilities within 1.87 × 10⁻⁹ of CPU. The 4700S logged the upload and layer 74 submission, then the boot changed without a saved result. That log has no checkpoint between the dispatch wait and readback. The last line cannot establish which operation stopped or why the board restarted.

The [hybrid client](../tools/round211-infer.cpp) runs the model through layer 73 on Vulkan, downloads the features and finishes global average pooling and softmax on CPU. The BC-250 matched the top five CPU indices and all 1,000 probabilities within 2.58 × 10⁻⁷. The 4700S has no verified end-to-end result yet.

The [experimental driver patch](../tools/round212-wait.patch) targets the Round 205 tree. On the special 13fd binding, a capped WAIT_CS timeout can now block later submissions when ring 0 has outstanding work and neither its completion sequence nor its hardware writeback advanced between samples. A software dependency by itself does not trigger this check. More queued work with no completion still counts as stalled. A legitimate long job could also trip this conservative guard. It does not force completion, reset the board or cover other wait APIs and system freezes.

The [offline test](../tools/round212-check.py) takes the patched amdgpu source directory as its argument and checks 22 simulated waits. The previous VMID, exit and reference-handling checks also passed. Hardware validation of this guard is outstanding.

## Round 213, scheduler timeout handling

Vulkan applications can wait through DRM sync objects and bypass WAIT_CS. The [scheduler patch](../tools/round213-scheduler.patch) applies after Round 212. It blocks subsequent native submissions after scheduler timeout handling reaches a failed full recovery or suspends timeout handling without recovery. It preserves existing successful recovery paths and does not change the reset policy. This is limited to the experimental 13fd binding and the first graphics and compute rings. A frozen kernel may never reach the timeout handler.

The [offline branch test](../tools/round213-check.py) checks 192 combinations of device, ring, previous fault state, binding, activation and recovery state. The earlier offline checks passed on the combined source too. No deliberate GPU hangs were used to validate either guard.

Both modules built for Fedora kernel 6.19.10. The build used GCC 16.2.1 while the kernel used 16.0.1. BTF generation was skipped because vmlinux was unavailable. The new modules have not been loaded on the 4700S.

## Rounds 214 and 215, 4700S handwritten digit inference

**1,724 of 1,797 held-out digits classified correctly (95.94%).** The 4700S matched every CPU prediction on [UCI handwritten digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits). The BC-250 control reached the same result. See the [training code, Vulkan shader and verifier](../tools/digits215/README.md).

The CPU trained a 64–32–10 network on 3,823 examples. The 4700S evaluated both dense layers on its dedicated compute queue. All 57 single-workgroup dispatches completed. Every batch matched 1,024 hidden activations and 320 output scores, with 64 intact guard words. The final batch used five new examples and 27 repeated rows for padding. Only the five new examples counted toward accuracy. Peak sampled Tctl was 68.25 °C in the full run. Tctl does not measure VRM temperature.

The combined Round 213 module loaded on the 4700S. Native compute and graphics markers passed with 1,023 intact guard words each. The steering model matched all 32 decisions. Dungeon Crawl Stone Soup again passed seven keyboard moves and eight frame comparisons through the custom Vulkan terminal renderer on a private X display. Checks after exit found zero outstanding module references and no flagged GPU errors. The new timeout branches were tested offline only.

These runs do not establish native 3D game compatibility or full SqueezeNet support. The earlier pooling workloads remain excluded.

## Rounds 216 to 218, windowed 3D and graphics fault containment

**Windowed 3D passed on the 4700S and BC-250.** A [Vulkan XCB renderer](../tools/window216/README.md) presented eight 128 × 96 frames on a private X display using a three-image swapchain. The GPU drew the geometry with depth testing and a storage-buffer pattern. The X11 readback matched the saved reference at all 98,304 pixel positions. Presentation used a host copy. This does not establish physical display output or native 3D gameplay.

In the separate sampled-image run the BC-250 matched the same reference. The 4700S completed the texture upload but timed out on the first draw before presentation. The kernel reported a GFXHUB TCP read fault on VMID 1. Nearby graphics allocation messages logged ID 3. These records are rate limited and cannot establish the exact job responsible. Graphics emitted 70 with completion and writeback at 69. Compute reported 129 for all three counts. The existing fault handler blocked subsequent native submissions and deferred release. One module reference remained. No forced unload was attempted.

The [Round 218 diagnostic](../tools/round218-preference.patch) applies after Round 213. It logs the software VMID and fence sequence before ring commit, subject to rate limiting. The default-off preference changes the initial order of the three user IDs on the experimental 13fd GFXHUB binding. It leaves normal ownership, reservations, active-fence checks and later scheduler decisions intact. It neither pins an ID nor shares page tables. The [offline check](../tools/round218-check.py) covered 480 cases. No hardware fix is claimed.

## Round 219, offline fault and submission audit

The six saved windows below contain TCP read reports. The GC 10.1 fault-status VMID field uses mask `0x00f00000` and shift 20. Both VMID 1 and VMID 3 appear. Neither ID is established as safe or defective. Status and interrupt counts differ in two windows, so rows describe sets of observed values rather than paired events. No count below represents a number of independent failed jobs.

Round | IRQ VMIDs | IRQ records | Status VMIDs | Status records | CID | RW | Walker | Mapping | Permissions
---|---|---|---|---|---|---|---|---|---
196 | 3 | 1 | 3 | 1 | 8 | 0 | 6 | 1 | 3
197 | 3 | 1 | 3 | 1 | 8 | 0 | 6 | 1 | 3
201 | 1 | 1 | 1 | 1 | 8 | 0 | 6 | 1 | 3
202 | 3 | 10 | 3 | 2 | 8 | 0 | 6 | 1 | 3
203 | 3 | 10 | 3 | 1 | 8 | 0 | 6 | 1 | 3
217 | 1 | 1 | 1 | 1 | 8 | 0 | 6 | 1 | 3

The Round 218 module built successfully. Its VMID preference is unverified on hardware. The [marker checker](../tools/round219-markers.py) requires exactly one allocation and matching precommit record in each isolated marker window, along with a completed fence, expected marker and 1,023 intact guards. The userspace sequence and hardware fence number have different scopes. They are never compared for equality.

The runner now checks for an outstanding reference or a kernel error between compute and graphics. Missing or ambiguous evidence stops the run without resubmitting. The checker passed 90 simulated cases. A saved clean hardware window passed the health filter and a saved fault window was rejected. These are offline checks only.

## Rounds 219 to 222 on hardware

The new driver build passed separate compute and graphics writes on the 4700S. Both isolated windows recorded VMID 1 at allocation and before submission. Each fence completed with the expected marker and 1,023 intact guard words. The VMID preference remains experimental. These results do not establish why earlier draws faulted.

On the same boot, the storage-buffer Vulkan 3D window matched all 98,304 reference pixels across eight frames. The handwritten digit classifier scored 1,724/1,797 (95.94%). Dungeon Crawl Stone Soup passed the keyboard and exit check with eight matching frame inputs using the custom Vulkan terminal renderer. The first game launcher lacked local package links and stopped before game startup. Restoring those links allowed the check to run.

The final health check found zero outstanding module references and no flagged kernel errors in the test window. The previously faulting sampled-image draw and stalled pooling workload were excluded. Native textured games and general model compatibility remain unverified.

## Rounds 223 to 226, image descriptor audit

On the 4700S, a setup-only Vulkan client created the 16×16 R32_UINT image and pipeline. It contained no upload, draw, queue submission or presentation calls. A private RADV build checked the descriptor against the current allocation. The base address matched the expected encoding, the 4,096-byte surface fit the 4,096-byte buffer object, and the tile swizzle and DCC flag were zero. The combined descriptor fit the set. Its image and sampler bytes matched the source objects.

| Setup-only observation | Default | With RADV nobolist |
| --- | --- | --- |
| Global buffer list enabled | Yes | No |
| Image marked local for kernel tracking | Yes | No |
| Image referenced directly in the set's buffer list | No | Yes |

The default path skips per-set tracking by design in Mesa 26.0.3 (radv_descriptors.h, radv_device_memory.c and radv_amdgpu_bo.c). The alternate path is conditional on enabled Vulkan features. No missing reference was established. These CPU-side checks cannot verify a GPU page-table entry or identify the allocation in an earlier run.

With the alternate setting the separate storage-buffer 3D control matched all 98,304 pixels over eight frames. The final health check found zero outstanding module references. No sampled-image draw was retried. The earlier fault remains unresolved.

## Rounds 227 and 228, experimental RADV texture path

The [Mesa 26.0.3 research patch](../tools/radv-linear227.patch) changes how RADV lays out and reads a narrow class of 2D textures. It uses a bounded raw buffer descriptor and the actual row pitch. It leaves the native image descriptor in place. The normal branch remains available when the shader or sampler is outside the supported case.

The BC-250 reference rendered all eight frames with the existing Vulkan client. Every one of the 98,304 pixels matched. A BC-250-only control build replaced the native fallback with a zero result and still matched every pixel. Both runs used identical client, angle and reference files. The control build is excluded from the patch.

On the 4700S, setup without submission reported a 64-texel row pitch for a 16×16 R32_UINT image and compiled the guarded fragment shader. No texture upload or draw was submitted on the 4700S. The reference result does not establish a fix for its page faults.

This patch is for review, disabled by default, and separate from the other local Mesa changes. The experimental RADV_CYAN_LINEAR227 option changes image layout and shader compilation together. The test used a private driver with shader caching disabled. Do not mix cached pipelines or shared images across configurations. Coverage is limited to a single mip and layer, direct combined sampler binding, explicit LOD, normalized nearest sampling and edge clamping. No general game compatibility is claimed.

## Rounds 229 to 231, RGBA8 and pipeline cache isolation

The [updated research patch](../tools/radv-linear231.patch) replaces the Round 227 patch on the same Mesa 26.0.3 base. It adds RGBA8 UNORM, implicit texture LOD and independent repeat or clamp-to-edge addressing for nearest sampling. The option remains off by default. It now changes the pipeline cache UUID so the two configurations are distinguishable. Shader caching was disabled for these comparisons. Cache reuse was not tested.

The BC-250 compared the same Vulkan client with the option off, with it on, and with a separate control build that returns zero in the native fallback. The texture was 13×11 with a 64-texel linear pitch in experimental mode. The first design sampled at texel centers and could not distinguish linear filtering from nearest. The final shader used quarter-texel and three-quarter-texel positions and sampled across both edges. Each row covers eight frames.

| BC-250 mode | Pixels matching native | Pixels changed by zeroing native fallback |
| --- | ---: | ---: |
| Nearest, repeat U and clamp V | 98,304 / 98,304 | 0 |
| Nearest, clamp both | 98,304 / 98,304 | 0 |
| Nearest, repeat both | 98,304 / 98,304 | 0 |
| Linear, repeat U and clamp V | 98,304 / 98,304 | 25,611 |

All four native outputs were distinct. The nearest cases passed through the buffer implementation, while linear filtering still depends on native sampling. This is a limited single-level, single-layer combined sampler path. Mip chains, compressed textures and general game rendering remain unverified.

The 4700S completed setup with the option on and off, produced distinct pipeline cache IDs and compiled the new shader path. The setup client contained no upload, draw, queue submission or present calls. There is no 4700S rendering result for this change. The earlier sampled-image fault is unresolved.

## Rounds 232 and 233, textured frames on the 4700S

The 4700S rendered a textured cube in a private 128×96 Vulkan window. The CPU filled a host-visible, coherent, linear 13×11 RGBA8 image with a 256-byte row pitch. The GPU executed the graphics pipeline, including coordinate addressing, texel reads through a raw buffer, shading and depth testing. Xvfb supplied the window. No GPU texture upload was used.

![Eight captured 4700S frames in submission order](frames233.png)

The initial frame matched 12,288 pixels. A separate eight-frame run matched all 98,304 pixels against native sampling on the BC-250. The first and seventh frames used the same angle in opposite face order and matched each other. The last frame used a different angle. The SHA-256 of the eight consecutive raw RGBA frames was `58a817f7269763ec30b58ed9d2fed7b49ca15ad4ce5ae175a3df1e03c35c4496`. The final health check found zero outstanding module references and no flagged kernel errors in the test window.

The [lab sources](../tools/window233/) use a special diagnostic build. For the selected shader operations the native fallback returns zero. This would give incorrect output on unsupported inputs. LLVM decoded the actual graphics shader binaries before the client was allowed to submit. The fragment program contained one buffer_load_dword and neither graphics stage contained an image instruction. A separate compute shader with an image load also appeared during setup, byte-identical to the one in the storage-buffer control setup.

This establishes one working route for textured graphics. Native sampled-image reads on the 4700S, GPU texture uploads, full games and resolution of the earlier fault remain unverified.

## Rounds 234 and 235, bilinear filtering and a stalled graphics fence

The experimental RGBA8 path blends four buffer reads. The BC-250 matched its native output exactly on 98,304 pixels per configuration for three bilinear addressing cases and a nearest-filter control. The 4700S presented **one** bilinear frame. Its 12,288 pixels matched the native BC-250 capture. The second draw timed out and testing stopped. This does not establish repeatable bilinear rendering.

The last recorded graphics precommit used VMID 1 for fence 140. The subsequent TCP read fault reported VMID 3. The sampled valid-ID mask was 0x2. Graphics completion and writeback both stopped at 139, while compute had completed its recorded work. Cleanup deferred release and one module reference remained. These observations do not establish which job generated the fault or why.

The [Mesa experiment](../tools/preamble235.patch) labels a single initial graphics preamble on the target device. The [kernel experiment](../tools/context235.patch) requests graphics context reload for a matching pair of preamble and ordinary IBs on same-context reuse. Both options default off. The changes preserve VMID allocation and fence completion rules. The context hypothesis is unverified. The isolated predicates passed 8,192 kernel and 128 Mesa cases. Those tests do not establish hardware recovery.

## Rounds 236 and 237, offline submission checks

The graphics supervisor now selects the patched Mesa build explicitly, checks the shader bytes and releases one nearest-filtered frame at a time. Before another frame is allowed, it requires the previous pixels to match the saved reference and checks the corresponding kernel records. The [frame checker](../tools/frame237.py) expects two graphics jobs per frame for this specific window path. It checks allocation and precommit IDs, fence progression, and the tagged reload decision on context reuse. A reload message records driver intent only. It cannot confirm that hardware applied a context change.

Offline verification accepted 12 synthetic record windows and rejected 187 invalid windows including the saved fault. A simulated eight-frame run passed. All 41 simulated early stops withheld the next frame. No hardware workloads were submitted during these checks. Context reload and the cause of the earlier timeout remain unverified.

## Rounds 236 to 239, context reload on the 4700S

The new kernel module loaded and both native queue markers completed on VMID 1 with 1,023 intact guard words each. The private Mesa build tagged graphics preambles for the following checks on the same boot.

- The nearest-filtered textured cube matched all 98,304 saved reference pixels across eight paced frames. The kernel logged 16 graphics precommits on VMID 1 and 15 tagged context reload decisions. These logs confirm the software path ran. They do not prove which hardware state was reloaded.
- The Vulkan digit classifier completed 57 batches on the dedicated compute queue. It classified 1,724 of 1,797 held-out examples correctly (95.94%). The sampled peak CPU temperature during the full run was 65.625 °C.
- Dungeon Crawl Stone Soup passed the keyboard and exit check with eight matching displayed frame inputs and 16 graphics frames through the custom Vulkan terminal renderer.

The final health check found no flagged kernel errors or outstanding driver references. The cube used the experimental buffer path with CPU-filled image memory. The nearest-filtered workload also passed on the older build. The bilinear workload that timed out was excluded, so these results cannot establish that the context change fixed the earlier fault. General native 3D game compatibility remains unverified.

## Round 241 — WoodenEye 008 through SDL3 Vulkan

The 4700S matched the BC-250 on six distinct 192 × 144 split-screen frames, byte for byte across 165,888 captured RGBA pixels. Each board used the same SDL3 library, private RADV build and scripted player inputs. The game projects its 3D scene on the CPU and SDL's Vulkan backend draws it. The game ran in a private X11 virtual display with software presentation. The selected Vulkan devices were AMD 13fd and 13fe.

The harness adapted the [public-domain SDL game](https://examples.libsdl.org/SDL3/demo/02-woodeneye-008/) from [SDL 3.4.0](https://github.com/libsdl-org/SDL/blob/release-3.4.0/examples/demo/02-woodeneye-008/woodeneye-008.c). It uses fixed steps and omits the textured FPS overlay. The supervisor verified player state, vertex counts and the bound vertex and fragment machine code before releasing each presentation. All 44 traced draws matched, with no image instructions detected in those shaders. The kernel logged two graphics precommit records per frame. The final check found zero outstanding module references and no monitored fault or timeout.

The six frames below are in row order. The [adapted game source](woodeneye-241.c) depends on a separate supervisor and the experimental driver. This deliberately paced check does not establish interactive frame rates, direct display output, sampled texture stability or compatibility with arbitrary games.

![Six consecutive 4700S captures of WoodenEye 008](woodeneye-241.png)

## Rounds 242–244 — SDL texture support and submission guard

The private RADV changes cover BGRA8 channel ordering, optional transfer-source usage and explicit gradients for supported single-level views with matching minification and magnification filters. WoodenEye's restored SDL text overlay uses a frame label to keep the comparison deterministic. On the BC-250 the six captures matched native rendering byte for byte. The first implementation left an image instruction in the shader. After the gradient change, all 54 traced reference draws passed the instruction check.

**4700S result:** No textured frame was verified. The one-frame client did not reach the supervisor's presentation checkpoint. The kernel recorded a graphics precommit on VMID 1, GFXHUB faults including a TCP report, an incomplete graphics fence and one outstanding driver reference. The kernel blocked further native work. These observations do not identify the responsible operation or establish a cause. The earlier untextured result stands separately.

The presentation checkpoint missed work issued during setup. A new private diagnostic build checks for a one-use graphics permit inside the RADV submission path. Fourteen isolated checks passed. On the BC-250 it withheld a submission before the first ready marker with no permit supplied. This is a containment measure in that build only. It has not been run on the affected 4700S boot and does not resolve the fault.

## Round 245 — DMA texture upload on the BC-250 reference

SDL's Vulkan renderer can submit a texture upload before the first presentation checkpoint. The private RADV build now uses command processor DMA for eligible linear, single-level RGBA8 and BGRA8 uploads. It checks row pitches, dimensions, buffer and image bounds, alignment and layout before copying. The existing submission guard remains in place.

On the BC-250, the driver copied the 140 × 140 text atlas from a 140-texel source pitch into a 192-texel destination pitch. One graphics submission occurred before the first ready marker. The previous extra three-vertex draw disappeared. The other 53 traced draws matched the saved vertex counts and shader bytes. All six captured frames matched the native reference across 663,552 bytes.

The initial guard rejected the reference board's SDMA presentation submission. A separate SDMA permit now applies only to the BC-250. The revised guard passed 19 isolated checks. The 4700S retains the graphics-only guard. No new GPU workload ran on the 4700S in this round. Whether the upload change improves stability there remains unknown.

## Rounds 246–247 — recovery and repeat inference

After a new boot, the experimental driver bound again. It verified 43,520 vector sums. The native compute and graphics checks each completed their fence, wrote the expected marker and preserved 1,023 guard words. The previous stalled boot was not recovered in place.

The dedicated Vulkan compute queue completed a 32-example check and then all 57 batches of the digit classifier. The full run correctly classified 1,724 of 1,797 examples (95.94%). The post-run health check found no flagged kernel errors or outstanding driver references.

Separately, a CPU harness exercised the Round 245 upload helper with simulated memory and DMA calls. All 6,912 checks passed, including 256 full memory comparisons covering row padding and partial copies. This checks address calculations and rejection conditions only. No textured game ran on the 4700S in these rounds. The cause of the earlier fault remains unresolved.

## Round 248 — GPU upload and CPU readback on both boards

The 4700S and BC-250 each completed one guarded Vulkan graphics-queue submission using the private RADV DMA upload path. The [copy check](../tools/upload248.c) writes a 140 × 140 BGRA8 rectangle into a host-visible linear image with a one-pixel border. The source pitch was 144 texels and the destination pitch was 192 texels. The check requires a separate supervisor to authorize submission.

After fence completion, the CPU verified all 19,600 copied pixels, all 564 untouched border pixels and the original source bytes. The 4700S kernel recorded one graphics precommit in the submission window. The final health check found no flagged kernel errors or outstanding module references. An earlier preflight stopped before submission on a clock-frequency warning. GPU timestamps were not used.

This confirms one linear image upload and readback. The check does not sample the image, draw the game, verify repeated bilinear filtering or establish the cause of the earlier fault.

## Rounds 249–250 — WoodenEye with the SDL font texture on the 4700S

The first isolated frame passed. In a separate process, six paced frames with scripted movement matched all 663,552 bytes of the native BC-250 reference capture. The 4700S recorded one graphics-queue submission for the DMA upload and two per frame for rendering and presentation. The supervisor checked the 140 × 140 BGRA8 atlas upload before granting a submission permit, then checked the game state, vertex counts and bound shader bytes for all 53 draws. The post-run health check found no flagged kernel errors or outstanding module references.

The first frame differed from the earlier untextured capture at 149 pixels, all in the frame label. The game uses CPU projection and Vulkan line drawing for its arena. The texture here is the changing text overlay, sampled through the experimental buffer path. These 192 × 144 captures from a virtual display do not measure interactive frame rates, textured 3D geometry, native hardware image sampling or compatibility with commercial games. The earlier fault's cause remains unconfirmed.

![Six consecutive 4700S frames with the SDL font atlas](woodeneye-250.png)

## Rounds 251–252 — instanced textured geometry, partial result

The 4700S rendered four distinct 128 × 96 frames of five depth-tested, rotating cubes. Every captured pixel matched the corresponding BC-250 native reference. The scene uses a staging-buffer upload and nearest-filtered RGBA8 reads through the experimental buffer path. On the BC-250, the native and modified paths agreed over all 32 frames. The first 4700S preflight stopped before submission because the vertex shader bytes differed. Simplifying vertex selection preserved the reference pixels and produced matching shader bytes.

**The fifth frame timed out.** The kernel recorded nine graphics precommits on VMID 1. The GFXHUB fault report named VMID 11 and TCP. Graphics completion and writeback stopped one fence behind the emitted sequence, cleanup was deferred and one module reference remained. Those observations do not identify the faulting operation or establish a cause. No further submissions were issued. This is a partial rendering result, with sustained stability still unresolved.

![The four verified 4700S captures in order](geometry-252.png)

## Round 253 — stopping queued work after a fault

The experimental kernel module now checks the existing native fault flag before preparing a queued VM job and again after reserving ring space. If the second check fails, the driver undoes the reservation before emitting commands. This narrows the window in which a job could progress after a fault. It cannot cancel previously committed work or guarantee exclusion of faults arriving after the final check. Outstanding hardware fences and their resource holds remain intact.

The module built with matching kernel release, vermagic and parameter list. The build used a different GCC minor version from the kernel and skipped BTF generation because vmlinux was unavailable. A CPU harness using the patched checks and simulated ring state passed 64 cases. The new module has not been loaded.

In three saved fault windows, the last logged graphics precommit used VMID 1. The fault reports named other IDs. No later precommit appeared after the fault block in those windows. The messages are rate-limited. They do not prove which command faulted, whether any work slipped through or what caused the stall.

## Round 254 — graphics wave scheduling on the reference board

The experimental Mesa build has a diagnostic option that disables late allocation for the four-CU test mask on the two Cyan devices. It leaves graphics CU masks unchanged. This option is off by default. It targets graphics shader scheduling, independently of the dedicated compute queue.

On the BC-250 the compiler reported six good CUs per shader array, a four-CU requested mask and two eligible CUs for the logged geometry stage. The diagnostic changed the calculated late allocation values from 60 and 24 to zero. These are compiler settings, not measured wave counts. All 32 frame hashes matched across native sampling, the DMA and buffer path, and the same path with late allocation disabled. The policy helper also passed 512 simulated input combinations.

The 4700S remained on the stalled boot. Its next boot checks were prepared and correctly refused the current state. No new GPU work ran on that board. The reference result does not establish that late allocation explains the fault or that the change would improve 4700S stability.

## Rounds 255–257 — inference, graphics and inference again on one boot

The 4700S loaded the Round 253 kernel module and passed 43,520 vector sums and the native graphics and compute queue checks. These runs exercised normal operation. Fault handling remains unverified on hardware.

One private Mesa Vulkan build handled the following sequence in separate processes without reloading the driver.

1. The dedicated compute queue passed a 32-image check, then completed 57 batches covering 1,797 handwritten digits. The model classified 1,724 correctly (95.94%), matching the BC-250 score. All per-batch numerical and guard checks passed. The BC-250 used its graphics queue for compute because this build hides its dedicated compute queues.
2. WoodenEye rendered six paced frames with scripted movement and the textured text overlay. All 663,552 captured bytes matched the earlier native BC-250 reference across 53 draws. The 4700S used the restricted four-CU mask and disabled graphics late allocation for the logged stages. The test used a virtual display.
3. Back on the dedicated compute queue, the same 32-image check again scored 30 correct and passed the numerical and guard checks.

The monitored runs ended with zero outstanding module references and no detected GPU page faults or fence timeouts. A separate CPU harness passed 384 submission permission cases. The Vulkan build still requires supervised submissions. These results cover sequential workloads only. They do not establish that the earlier fault is fixed, that long sessions are stable, or that unmodified games can run.

## Rounds 258–260 — running WoodenEye from unchanged upstream source

The game was built from the [SDL 3.4.0 WoodenEye 008 source](https://github.com/libsdl-org/SDL/blob/release-3.4.0/examples/demo/02-woodeneye-008/woodeneye-008.c) without editing it. The game binary was identical on both boards. A separate preloaded SDL test library set a 192 × 144 window, captured X11 pixels and paced presentation. The Vulkan driver still required permission for each submission.

With real elapsed time, the 4700S produced different first-frame vertex counts from the BC-250. The supervisor stopped before submitting GPU work. A deterministic replay then supplied 50 ms game time steps and W key events through SDL. Six distinct 4700S frames matched the BC-250 byte for byte across 30 draws. No driver reload was needed.

**The extended run stopped on frame 24.** The first 23 distinct captures matched the BC-250 byte for byte, including three frames with the game's FPS overlay. The final capture repeated frame 23 while the reference advanced. The driver logged 47 graphics precommit records and reported that it blocked further native work. The last precommit named VMID 1. The GFXHUB read fault named TCP and VMID 3. Graphics completion and writeback were one fence behind, cleanup was deferred and one module reference remained. Those observations do not identify the cause. The late allocation change did not prevent this failure.

The test used a virtual display and an external supervisor. It provides no interactive frame rate measurement or evidence of sustained stability. No further GPU work was submitted after the fault.

## Rounds 261–265 — reporting device availability during presentation

The private 4700S binding now reports acceleration unavailable through the standard AMDGPU status query when its native fault flag is set. The previous query could still report acceleration available after submissions had been blocked. The private Vulkan driver checks that status before a software presentation fence wait and again after a successful wait. An unavailable device or failed query returns device loss. This is a point-in-time check and cannot prevent a later fault.

The kernel module and Mesa library built successfully. The kernel build used a different GCC minor version and skipped BTF generation because vmlinux was unavailable. A CPU harness passed 168 cases using the extracted checks, including a simulated status change during a wait. No fence completion or resource release logic changed.

On a new boot the module passed 43,520 vector sums and independent native graphics and compute marker checks. With the new Vulkan library the dedicated compute queue completed 57 batches and classified 1,724 of 1,797 digits correctly (95.94%). The six-frame upstream WoodenEye replay matched the saved BC-250 reference across 30 draws and 663,552 captured bytes. All six frames differed from each other. The monitored runs ended with zero outstanding references and no detected GPU page fault or fence timeout.

The earlier extended failure was not replayed. The new status checks improve error reporting. The underlying fault remains unresolved and the hardware fault path is unverified.

## Rounds 266–267 — Quake shareware and Vulkan initialization

**Software rendering.** vkQuake 1.13.1 ran the original shareware data with a private Mesa 25.0.7 software Vulkan library and LLVM 19. The Necropolis demo produced 12 distinct captures. A separate local single-player run loaded The Slipgate Complex at 320 × 240, moved forward on keyboard input and exited through the game console. The frame limit was set to 15 FPS. This is a configuration value, not a measured frame rate. A previous 640 × 480 software run reached the thermal stop. The lower-load gameplay check peaked at 73.5 °C CPU Tctl.

**Experimental 4700S GPU.** vkQuake selected the 4700S RADV device and reached pipeline creation. The supervisor deliberately supplied no submission permits. The first graphics submission was refused before reaching DRM, and the engine reported a failed queue submission. No graphics precommit was observed in the test window. The post-run health check found zero outstanding module references. No native Quake frame has been verified.

The shareware files and engine binaries are not included in this repository.

## Rounds 268–274 — vkQuake startup transfers on the 4700S

The unmodified vkQuake 1.13.1 executable ran under a Vulkan trace and submission supervisor. A software reference identified two transfer submissions before the first draw. The private Mesa driver now has an opt-in preference for CP DMA on eligible aligned graphics-queue copies up to 1 MiB. Mandatory compute copies keep their existing handling.

On the first GPU pass, both transfer fences completed but the supervisor failed to collect its final stop record. That run also showed no bounded raw texture views. vkQuake requested explicit red, green, blue and alpha components. The experimental texture path previously recognized only the default identity encoding. It now accepts either identity spelling independently per channel. A CPU check of all 2,401 combinations accepted exactly 16 identity mappings and rejected the remaining mappings. A null mapping was also rejected.

With the updated driver and log reader, the 4700S completed the 252-byte buffer copy, then a 196,608-byte copy and 16 single-level texture uploads. All 16 RGBA views were recognized. Both application fences returned success and exactly two kernel precommits were recorded. The supervisor deliberately refused the third submission before its three draws. The engine reported a submit error as expected. The final health check found no monitored GPU fault or timeout and zero outstanding references.

**No native Quake frame has been verified.** Fence completion alone does not validate texture pixels. The software gameplay trace also contained 191 mipmapped RGBA image creations with sampled and transfer-destination usage. These remain outside the single-level texture path.

## Rounds 275–279 — vkQuake first-frame results

**The first graphics submission timed out on the 4700S.** Both startup transfers completed. No native Quake frame was captured.

The application trace counted three direct draws. RADV instrumentation recorded 552 shader bindings on the 4700S, including three distinct vertex and fragment shader pairs. The application count alone understated the work. The difference in counts remains unexplained.

An experimental RADV path reads single-layer linear A2B10G10R10 input attachments through a bounded buffer descriptor. On the BC-250, the captured startup console matched the previous experimental build byte for byte. Against stock RADV, 188 of 76,800 pixels differed by at most one level per channel. This comparison covers one startup image only.

The first 4700S preflight stopped before graphics submission because the final vertex shader differed from the BC-250 build. It matched an earlier local capture. After checking that variant, all observed shader pairs matched the reviewed set. No native image instruction appeared in the six disassembled stages. Buffer accesses remained.

The kernel reported GFXHUB page faults naming TCP and blocked further submissions. Graphics completion stayed one fence behind and cleanup deferred release. The submission log recorded VMID 1 while the fault reports named VMID 3. These observations do not identify the failing instruction, prove a VMID programming error or establish the cause. The run ended without a forced unload or reset. Further analysis should use the saved trace before any new hardware work.

## Rounds 280–281 — recovery and repeat inference

After a reboot, the verified driver registered the 4700S render node again. Graphics and compute each completed a marker write with all 1,023 guard values intact. The digit classifier then completed 57 batches on the dedicated Vulkan compute queue. It classified 1,724 of 1,797 examples correctly (95.94%), matching the earlier result. Each batch passed its output and guard checks. The final health check found no outstanding module references or new fault markers.

This verifies recovery after reboot and repeat inference on one model. In-place recovery and native vkQuake gameplay remain unverified. The stalled frame was not replayed.

Reviewing the saved graphics logs clarified a diagnostic ambiguity. In both rounds 260 and 279, the fault snapshot for VMID 3 showed zero hardware and software roots. The driver reports equality as a match even when both roots are zero. The validity bit was clear. This post-fault sample cannot establish which mapping the GPU used earlier.

## Rounds 282–285 — vkQuake draw accounting and mip uploads

The original logger missed draws that vkQuake obtained through SDL and the Vulkan device dispatch table. The corrected BC-250 trace counted 524 calls through that table and three linked calls. RADV emitted one additional three-vertex draw while clearing a render target. Those 528 records account for the complete first-frame draw trace on the reference machine. Both reference captures matched their earlier images byte for byte. The earlier 4700S run used a different draw count and was not repeated.

The software Vulkan run reached The Slipgate Complex. Its 191 multi-level RGBA8 textures with sampled and transfer-destination usage had 43 distinct combinations of width, height and level count. The experimental upload path now uses Mesa's per-level byte offsets and row pitches. Level zero can start above other levels in memory. The first readback succeeded through the fallback path, so the final check also required a DMA record for each level.

**BC-250 only.** Synthetic textures covering all 43 combinations passed 294 level uploads, with 5,013,664 bytes checked on readback and guard padding intact. The test added transfer-source usage for readback. This verifies upload geometry on that reference GPU. Shader sampling across mip levels, 4700S operation and native gameplay remain unverified. No stalled 4700S workload was replayed.

## Rounds 286–288 — vkQuake level rendering on the BC-250 reference

**The patched Vulkan driver rendered The Slipgate Complex and responded to movement on the BC-250.** The 4700S was excluded from these game runs. Its earlier graphics timeout remains unresolved.

The opt-in shader path now supports bounded reads from eligible multi-level RGBA8 images. On the BC-250, synthetic sampling covered 43 texture shapes with explicit integer and fractional LOD, explicit gradients and implicit derivatives. Point filtering matched stock RADV exactly. Linear filtering differed by at most one unit per 8-bit channel. The test inspected the bound shader code and verified the expected view and upload counts.

The first level run exposed a separate issue. The HUD and weapon appeared, but 68,321 of 76,800 starting pixels were black. One sampled RGBA8 image with storage and transfer-destination usage lacked a bounded view. Extending linear allocation to that single-level usage combination restored the scene. The starting frame then had 82 black pixels in both builds, mean absolute RGB error 0.044 on a 0–255 scale and maximum channel difference five. The patched run recorded 191 multi-level views, 1,253 mip uploads and 102 successful Vulkan submission returns. The movement captures show different camera positions, so they cannot establish pixel equivalence. The short reference run does not establish sustained stability or performance.

## Rounds 289–291 — client waits after GPU faults

**The graphics fault remains unresolved.** These changes let selected waits notice when the kernel has already blocked the native device. They do not reset the GPU, retire an outstanding fence, release live mappings or restore acceleration.

The [kernel patch](../tools/round289-wait.patch) targets the Round 261 experimental tree. It checks the existing fault flag between interruptible waits on the original fence or GEM reservation. Only the private 13fd binding uses these checks. Each wait slice requests at most 50 ms rounded to kernel ticks. The existing overall deadline and outer timeout limits remain in force. Scheduling and driver overhead can extend elapsed time.

The module built for the running kernel with matching vermagic and parameters. The compiler minor version differed, and missing vmlinux prevented BTF generation. Reapplying the patch reproduced the built source. The [CPU harness](../tools/round289-check.c) passed 3,544 simulated cases across four timer frequencies. **The new module has not been loaded.**

Vulkan clients can bypass those two kernel wait ioctls through DRM synchronization objects. The [RADV patch](../tools/round290-radv-wait.patch) adds health checks around application fence and timeline semaphore waits on the private 13fd configuration. It uses the acceleration status exposed by Round 261. The [simulation](../tools/round291-check.c) passed 20 cases with mocked status and time. It covers the two wrapper functions and their shared helper. Other Vulkan waits, including queue and device idle, are outside this result.

The [host-only client](../tools/round290-host-wait.c) ran on the 4700S using the new private RADV library and the unchanged Round 261 kernel module. Zero polls, wait-any, wait-all, host signaling and finite timeouts passed. The two 120 ms waits took about 178 and 167 ms with synchronous per-slice logging. The first runner missed its final health check because of its working directory. The separate check passed. With the runner corrected and detailed logging off, both waits took about 122 ms. No submission permits were issued. The kernel log showed no precommit or new fault, and the final module reference count was zero. This does not measure real fault-response latency.

The [offline checker](../tools/round291-offline.sh) extracts the tested code directly from both patches and compiles the CPU simulations. It requires a C compiler and Vulkan headers.

## Rounds 292–293 — graphics and inference on the 4700S with one RADV build

The private Round 290 Vulkan library passed both bounded workloads on the same boot with the Round 261 kernel module. The Round 289 kernel changes remain untested on hardware.

* The dedicated compute queue completed 57 batches of handwritten digit inference. All 64 guard values per batch passed. The classifier got 1,724 of 1,797 predictions right (95.94%).
* WoodenEye rendered six offscreen frames through SDL Vulkan. All six full frame hashes matched the BC-250 reference. The kernel recorded 12 graphics submissions. Both runs ended with zero outstanding module references and passed the kernel log checks.

These checks cover successful work. They do not establish fault recovery or sustained gameplay. The previous longer graphics timeout remains unresolved. No vkQuake frame was submitted on the 4700S in these runs.

## Round 294 — distinguish invalid GPU page-table snapshots from mismatches

The old diagnostic reported a match when both roots were zero. The [diagnostic patch](../tools/round294-root.patch) now reports whether both roots are valid and comparable. Only comparable, equal roots count as a match. When comparable is zero, a zero match flag says nothing about a mismatch. The snapshot can race a context switch.

The compiled predicates classified 11 saved zero pairs from rounds 260 and 279 as incomparable. They also passed 49 synthetic combinations. These are offline checks. The change does not modify address translation, resolve the graphics stall, or establish which context was executing at the time of a fault.

The separate kernel module built for the running kernel with debug sections stripped during linking. The compiler minor version differed, and missing vmlinux prevented BTF generation. The patch also reapplied cleanly to the previous source and reproduced the compiled source byte for byte. The module has not been loaded or tested on hardware.

## Rounds 295–299 — rebuilt kernel and Vulkan driver on the 4700S

The Round 294 kernel module loaded on the 4700S and verified 43,520 vector sums. The thermal check paused the runner before userspace submissions. After cooldown the remaining checks ran on the same module. Both the graphics and compute queues completed a marker write with 1,023 guards intact.

The [updated private RADV patch](../tools/round296-radv-wait.patch) supersedes the Round 290 wait patch against the same source. It checks device availability on fence polls and uses one temporary fence for immediate queue idle waits. Mesa's device idle path dispatches through queue idle. Threaded and deferred queues retain Mesa's wait path after an initial health check because pending submissions may still reference the synchronization object. This change cannot interrupt a blocked submission ioctl.

The compiled wait logic passed 32 offline simulations. The 4700S passed host fence and timeline checks. Those host checks did not submit GPU work or exercise recovery from a fault.

* The dedicated compute queue completed 57 inference batches with 64 guards per batch. The classifier got 1,724 of 1,797 handwritten digits right (95.94%).
* WoodenEye rendered six offscreen frames. All six hashes matched the BC-250 reference across 12 graphics submissions.

The driver had zero outstanding module references after each run. These results establish short runs on this driver combination. The previous sustained graphics stall remains unresolved. The failed workload was not repeated.

## Rounds 300–301 — classification from a drawing

The desktop now accepts strokes and shows the normalized 8 × 8 input. The private Vulkan client sends one digit replicated across the same 32 lanes used by the earlier classifier. It checks all 1,344 hidden and output values against a CPU implementation, and checks 64 guard words. A prediction is displayed only after the client exits, the kernel log confirms one compute submission, and the health check succeeds.

A synthetic loop passed through the drawing rasterizer and classification function while the desktop window stayed open. Both the 4700S and the private LLVM 19 software reference predicted zero. The system LLVM 22 software reference aborted during shader compilation on the initial sample. The UI now draws with Cairo so it holds no idle reference on the 4700S. This exercise verifies the drawing path for one input. The earlier 95.94% result applies to the dataset only.

## Rounds 302–307 — WoodenEye on the desktop

The 4700S presented six scripted 192 × 144 WoodenEye frames in a desktop X11 window. The standard buffer path recorded 12 graphics submissions. Forcing Mesa's linear presentation path reduced that to six. Both desktop runs matched all 663,552 captured bytes from the reference. The game used the Vulkan renderer on PCI ID 1002:13fd. The desktop compositor and scanout remain separate from the 4700S renderer. The replay uses fixed game time and pacing, so the counts do not measure FPS.

The [private WSI patch](../tools/linear305/linear.patch) against Mesa 26.0.3 includes the earlier presentation wait fix. With RADV_CYAN_LINEAR_PRESENT305 enabled, it checks X11 surface type, format, sharing, usage, alignment and reported image capabilities before selecting a linear swapchain on the two Cyan devices. The normal buffer selection remains available for unsupported cases and an explicit buffer preference. This is an opt-in experimental path. The [selection test](../tools/linear305/test.c) passed 22 synthetic cases.

The conditional path passed all six frames on the BC-250. On the 4700S desktop, three frames matched before the child output stream closed unexpectedly. The runner did not capture the child exit status. There was no GPU fault or timeout in the recorded window. A separate run on an isolated X server passed all six frames on the 4700S with six kernel graphics submissions, identical pixels and zero remaining module references.

The prior longer-run fault remains unresolved. Neither replay establishes sustained play or a performance gain.

## Rounds 308–312 — Two moves in WoodenEye

The BC-250 rendered all 16 scripted pairs of W, A, S and D. Each pair produced a distinct final frame. In an early keyboard test, the 4700S supervisor stopped before submitting the second frame because its draw counts differed from the reference. On the BC-250, those keyboard runs produced only four distinct final frames. A software-rendered trace showed the first key assigning a keyboard ID while movement stayed zero.

The input wrapper now initializes the entire SDL event and sets the keyboard ID explicitly. With simulated keyboard input, W then A and D then A both matched their scripted draws and pixels on the BC-250. On the 4700S, W then A passed in an isolated X server using Vulkan on 1002:13fd. Six graphics jobs completed. All six 192 × 144 RGBA frames matched the reference hashes across 663,552 bytes. The kernel checks found no new fault or timeout and zero remaining driver references.

This test uses fixed game time, paced submissions and a six-frame limit. Physical keyboard play on the desktop and sustained gameplay remain unverified. The earlier longer-run fault remains unresolved.

## Rounds 313–315 — Faster input demo and vkQuake draw counts

The desktop WoodenEye run with S then W passed all six frame checks on the 4700S. Two other desktop sessions ended early, one at an X11 capture check and one when the child exited with status zero. Neither counts as a pass.

For the same isolated W then A input, the elapsed time between the first and sixth capture files fell from 10.778 seconds to 5.834 seconds after shorter waits, bounded X11 resampling and caching shader validation by exact bytes. Grouping diagnostic writes at submission and frame boundaries brought the interval to 3.091 seconds. Each version had one timed run. The new launcher still commits its checks to a synchronous log before granting each graphics submission. All six frames in the final run matched on the first sample. Six kernel graphics jobs were recorded and no outstanding module reference remained. This measures the paced test harness, not sustained GPU frame rate.

A separate Vulkan loader layer counted direct draws on the third vkQuake startup submission. The original application logger reported three on both renderers. The layer counted 546 on llvmpipe and 527 on the BC-250. On the BC-250, 526 six-vertex draws used successive vertex-buffer offsets spaced 144 bytes apart, followed by one three-vertex draw. RADV logged 528 shader records including an additional leading three-vertex record. Each renderer matched its own earlier startup capture. The application logger missed most draws in these captures. The exact count varies by run, so these results cannot assign an exact application count to the earlier 4700S failure. Quake was not resubmitted to the 4700S.

## Round 316 — vkQuake console batching

The vkQuake 1.13.1 console issues separate glyph draws through a device function pointer. This explains why logging only calls through the exported draw symbol missed many draws. The [optional source patch](../tools/vkquake316/) groups adjacent console glyphs and flushes before the input prompt. A host test compared the vertex bytes of both paths across 50 cases.

| Renderer | Direct draws before | Direct draws after | Vertices in both runs |
| --- | ---: | ---: | ---: |
| BC-250 with experimental RADV | 526 | 8 | 3,153 |
| llvmpipe | 545 | 9 | 3,267 |

For each renderer, the same rebuilt executable ran with batching off and on. Both startup captures matched byte for byte within each pair at 320 × 240. The supervisor stopped further submissions after the capture. These counts describe the first graphics command buffer. No gameplay speedup was measured. The previously failing 4700S GPU workload was not rerun.

A separate review of the saved 24-frame WoodenEye reference found identical shader bytes and draw counts in the last three frames. The 4700S matched the first two of those images and repeated the penultimate image on the final capture. The additional fragment shader appeared four frames from the end. Its presence alone does not distinguish success from failure.

## Round 317 — Native submission and fence observations

The supervisor counted kernel precommit messages from a rate-limited log site. This kernel defines a default burst of 10 messages in five seconds. At higher submission rates the log alone can undercount jobs. This limitation does not explain the earlier TCP read faults or missing fence progress.

The [incremental driver patch and host checks](../tools/progress317/) maintain separate graphics and compute counts and sample fence progress without relying on message delivery. The patch built for the installed 6.19.10 kernel. BTF generation was skipped because the build lacked vmlinux. The running module was left unchanged.

Host checks covered 40,000 concurrent counter updates, sequence wraparound, missing samples, malformed records and inconsistent windows. Using synthetic counters with saved logs, a separate replay checked all 64 subsets of six graphics precommit lines. Both saved fault windows were rejected even with their precommit lines removed. Hardware validation of the new counters remains pending. They do not replace fence waits or output validation.

## Rounds 318–320 — Checking both applications against native counters

The staged validation path checks a graphics marker and a compute marker against independent before and after counter samples. The WoodenEye and digit recognition launchers retain their existing shader, output and kernel error checks. They also compare each expected job with the corresponding ring count, VMID and observed fence sequences. Any available precommit messages must agree with the recorded sequence order.

Offline replay used synthetic counter snapshots and saved kernel logs and frames. All 64 subsets of the six graphics messages passed with matching counter samples, including the empty subset. The pixel audit checked all 663,552 captured bytes with both the complete log and no precommit messages. The negative checks rejected mismatched sequences, missing samples, extra traffic, quarantine and fault records. These results validate the checker only. A new boot is required to evaluate the new driver on hardware.

## Round 323 — Cold boot validation on the 4700S

The new kernel counters passed separate graphics and compute marker checks. Each marker matched and all 1,023 surrounding guard values stayed intact. The driver reported no blocked submissions or outstanding module references at the end of the checks.

WoodenEye rendered six 192 × 144 frames for the W then A input sequence. All 663,552 captured bytes matched the BC-250 reference. The kernel recorded six graphics submissions and no compute submissions in that window. The first and last captured files were 3.36 seconds apart. Each submission through first sample took 22–23 ms. The launcher includes deliberate pacing, input waits and synchronous checks, so these timings do not measure sustained frame rate.

In a separate Vulkan compute submission the digit model recognized the zero sample. All 1,344 checked values and 64 guards passed. These checks cover short workloads. The earlier vkQuake graphics timeout remains unresolved on the 4700S.

## Round 324 — GPU rendering comparisons on the BC-250

These runs used the reference GPU only. The 4700S driver and launchers remain on the cold-boot validated versions.

The experimental RADV software texture path now shares the first buffer read between nearest and bilinear sampling. The remaining three reads stay inside the filtered branch. All 24 WoodenEye frame hashes, cropped hashes, vertex counts and vertex shaders matched the previous driver. The overlay fragment shader shrank from 17,228 to 16,284 bytes, with 100 versus 80 static single-dword buffer loads. This does not measure runtime memory traffic or frame rate.

For vkQuake the console fragment shader dropped from five to four static single-dword buffer loads. The startup image matched with either texture path, with console batching both enabled and disabled. All four runs used GPU rendering and stopped before the fourth queue submission. This comparison covers one startup image per run.

A second comparison used an [experimental vertex attribute patch](../tools/radv324/vs.patch) against Mesa 26.0.3. It replaces a full, aligned RGBA8 UNORM vertex read with an integer load and explicit channel conversion. This is a private build experiment that affects matching attributes across applications. No system driver was replaced.

In the batched startup trace through the third fence, one vertex shader changed. The compiler combined two reads at offsets 12 and 20 into a single 12-byte read at offset 12, using the same index and descriptor registers. Vertex shader size increased from 1,388 to 1,416 bytes. The fragment shaders were unchanged. The four startup captures for this comparison matched the original reference hash with and without batching. The code change has no measured speed benefit yet. It does not establish a cause or fix for the earlier 4700S timeout.

## Rounds 325–326 — Native 4700S pacing and saved fault evidence

The WoodenEye supervisor now counts the time spent checking the prior frame and recording its counters toward the 200 ms minimum delay before the next graphics submission. It also groups the shader check summary with the synchronous pre-submit log. The six-frame cap, shader checks, per-frame permissions, kernel counters, journal checks and pixel comparisons remain in place.

Two isolated W then A runs on the same boot used the same GPU driver. The interval between the first and sixth frame file timestamps fell from 3.356 to 2.167 seconds. All 663,552 bytes matched between runs and against the BC-250 reference. The second run recorded six graphics jobs and zero compute jobs, with no outstanding module references afterward. This measures launcher pacing over one pair of runs, with input delays included. It gives no sustained frame rate.

Separately, an offline audit compared four archived fault windows. In each, the last logged graphics precommit used VMID 1. The interrupt and fault-status records agreed as sets within each window. Rounds 234, 260 and 279 reported VMID 3 and round 252 reported VMID 11. Round 279 contained ten interrupt records and two status records, so these cannot be paired one to one. In all four logs the sampled graphics completion and writeback lagged the emitted fence by one, and the sampled compute values agreed. The checker rejected 36 modified records with missing, ambiguous or inconsistent evidence.

The job ID comes from the software job structure. The interrupt ID comes from bits 27–24 of interrupt word zero and the status ID from bits 23–20 of the GCVM fault register. These are separate observations. None proves which mapping was active for the earlier request. No faulting workload was repeated.

## Round 327 — Interactive Dungeon Crawl Stone Soup on the 4700S

The private launcher runs the console game with a persistent local character. Its custom Vulkan renderer uses the 4700S graphics queue to draw two 384 × 400 glyph panels per changed screen. The host checks pixels, joins the panels and presents the image through SDL. The game logic and terminal parser run on the CPU. This is a custom graphics path for the console edition.

Each panel requires a separate submission permit, a matching kernel counter increment, completed fence progress and exact output pixels. The launcher checks temperature, fan speed and the kernel log. Input drives updates with no fixed move count. The launcher now answers the specific save confirmation prompt before waiting for a clean exit.

- Seven keyboard moves produced eight matching screen inputs and 16 graphics submissions.
- A separate temporary profile moved once, saved with F10, reopened in a second process at turn one and saved again. This took six more graphics submissions.
- The two checks used an isolated X11 display. All 22 graphics jobs completed with no compute jobs or outstanding module references afterward. The tests do not establish long-session stability or native vkQuake compatibility.

## Round 328 — Loading external neural-network weights on the 4700S

The [SafeTensors adapter and Vulkan worker](../tools/mlp328/) accept a batch of up to 32 independent inputs. The shader remains the fixed FP32 two-layer ReLU network. Smaller networks are padded to the original dimensions.

Two hardware submissions completed on the 4700S compute queue. The four XOR inputs returned the expected classes. The digit model classified 30 of 32 distinct examples correctly. All 328 requested raw output scores matched a separate software Vulkan reference exactly. Each GPU submission also passed the internal scalar check of 1,344 hidden and output values, unchanged input checks and 64 guard checks. Kernel counters recorded two compute jobs and no graphics jobs during validation.

The offline adapter rejected 14 malformed or unsupported model and input examples. These results cover the two tested model files. They do not establish support for arbitrary models.

## Rounds 329–332 — vkQuake shader and presentation checks on BC-250

With the same small-constant inlining threshold as the 4700S build, the baseline BC-250 driver reproduced all six archived 4700S startup shader stages byte for byte. Direct presentation removed the separate SDMA copy in four startup captures. All four matched the earlier startup image.

In The Slipgate Complex, the normal reference trace included native image sampling, loads and stores. Rasterized water and CPU lightmap updates removed the explicit compute dispatches in the captured section. One native image sampler remained, alongside 12 blits.

The [optional single-level water experiment](../tools/vkquake332/) eliminated those 12 blits. The run logged 3,615 shader bindings and 18 distinct stage binaries. Disassembly found no image instructions in this set. Two vertex shaders still used typed buffer loads. The trace recorded 124 successful queue submission returns, no explicit compute dispatches and no SDMA submissions. Queue return codes alone do not certify GPU completion.

The 320 × 240 starting frame was byte-identical to the preceding raster-water run. Against the separate stock-driver starting capture, the mean absolute RGB difference was 0.384 on a 0–255 scale. Movement changed the captured image. Movement timing differed across runs, so the moving frames were not compared for equality.

All tests here used the BC-250. The earlier 4700S timeout occurred at startup, before this water path. These changes do not explain or resolve that timeout.

## Rounds 333–335 — vkQuake compute masks and vertex loads on BC-250

The private 4700S and BC-250 drivers emitted different compute masks for the same requested 0xf. With two modeled shader engines the original host packet check found 0x00000003 versus 0x000f000f on SE0 and SE1. A separate BC-250 build matched 0x00000003 for this request. Each build passed 3,060 host packet checks. Pixel shader masks stayed at 0xf. The host NGG case using scratch returned 0xf while the case without scratch returned 0x3. All 25 logged NGG policy decisions per R334 mode used 0x3 with final late allocation zero.

The first raster-water frame matched R332. The compute-water comparison against the older R330 stock capture differed in 14,012 RGB channels with a maximum difference of 49. Multiple settings differed between those runs, so the cause remains open.

Keeping the R334 settings fixed, R335 changed normalized byte vertex fetches in the private Mesa compiler. Both BC-250 runs reached the Slipgate Complex, captured different frames after movement and exited cleanly.

| R335 path | Successful submission returns | Explicit dispatches | Unique bound binaries | Starting frame vs same R334 mode |
|---|---:|---:|---:|---|
| Compute water | 102 | 77 | 20 | Identical |
| Raster water | 125 | 0 | 18 | Identical |

Only two vertex binaries changed in each set. In each disassembly set 13 typed loads became 13 byte loads. The raster set had zero image instructions. The compute set retained eight. Counts are static across unique binaries. Moving frames were timing dependent.

These results establish a reference comparison only. The 4700S has not demonstrated vkQuake GPU rendering. No causal link to the earlier stalled fence has been established. No live 4700S configuration changed.

See [the packet checks and incremental Mesa patches](../tools/masks334/).

## Round 336 — Linear texture bounds in private RADV

The R335 byte-fetch change did not alter any of the six R329 candidate startup shader binaries. The archived 4700S startup had used a full RGBA vertex load, already changed by R324.

R336 added a whole-level bounds check for the private linear sampler and input attachment. A host arithmetic test passed 1,563,852 cases. In BC-250 startup disassembly the two fragment shaders that read texture data gained comparisons and conditional branches before the buffer loads. The checks increased their disassembled instruction counts from 200 to 213 and 50 to 68. All other startup stages matched.

On the BC-250, all four 320 × 240 startup captures matched with the guard and console batching independently enabled or disabled. Each reached three successful fences before the supervisor withheld further submissions. Separate level runs returned success for 102 submissions with compute water and 124 with raster water. Both starting frames matched their respective R335 captures exactly. Seven fragment binaries changed in each level run. No moving-frame equality or performance claim is made.

The 4700S stayed on its existing build and passed its health check. These results do not establish that the earlier fault involved an invalid texture extent or that the guard resolves it.

[Incremental patch and arithmetic check](../tools/bounds336/)

## Round 337 — Four-layer inference on the 4700S

A 64 → 32 → 24 → 16 → 10 digit classifier trained on 1,500 examples ran on the dedicated 4700S Vulkan compute queue. The held-out 297 examples took ten batches and 30 verified submissions. Every one of the 2,970 raw scores matched the separate scalar calculation exactly. The classifier predicted 273 of 297 labels correctly (91.92%). The result measures this split only. The earlier digit classifier used a different evaluation setup.

Each pass checked 1,344 intermediate and output values, unchanged input bytes and 64 guard words. Journal and fence counters agreed for all ten batches. The two older two-layer examples produced the same output as R328. No new fault or pending reference appeared in the closing health check.

The [updated SafeTensors worker](../tools/mlp337/) accepts two through seven dense layers. Software Vulkan checks covered every supported depth. Hardware verification covers two and four layers. The CPU stages intermediate GPU results and checks arithmetic. This experiment provides no throughput measurement or support for arbitrary model graphs.

## Rounds 338–340 — WoodenEye presentation pacing on the 4700S

Three isolated runs of the existing six-frame W then A sequence matched all 663,552 captured bytes from the earlier R326 run. Each completed six graphics jobs. All six frames in the final run also matched the BC-250 references. One earlier launch stopped at the temperature check before the game started. The updated launcher waits for the existing start threshold and retains the independent supervisor check.

| Run | Change | First to sixth saved frame |
|---|---|---:|
| R326 | Earlier supervisor | 2.167 s |
| R338 | In-process kernel journal reader | 2.000 s |
| R339 | Synchronous preparation log before waiting, final check before permit | 1.989 s |
| R340 | Scan session during play with full history checks at both ends | 1.722 s |

R340 checked each of 19 journal snapshots against the closing capture. The last check before each graphics permit took 2.6–4.1 ms. The minimum pacing delay remained 200 ms after capturing the previous frame. The observed gaps between permits were 461, 255, 500, 266 and 233 ms. This comparison uses one run per version, includes input and storage delays and does not measure sustainable frame rate. The GPU driver and game binary stayed unchanged. The longer session limit remains unresolved.

[Journal reader and supervision notes](../tools/journal340/)

## Round 341 — Distinguishing VM setup from graphics completion

I checked the saved kernel module build IDs against the recorded IDs for the R234, R252, R260 and R279 sessions. In each associated tree, amdgpu_ids.c requests a flush on the native path. amdgpu_vm.c emits a setup fence when flushing. amdgpu_ib.c emits the final fence after the indirect buffers. amdgpu_fence.c increments the same ring sequence for each emitted fence.

| Saved run | Last two logged graphics targets | Last sampled processed and written sequence |
|---|---|---|
| R234 | 138, 140 | 139 |
| R252 | 52, 54 | 53 |
| R260 | 144, 146 | 145 |
| R279 | 46, 48 | 47 |

The pattern is consistent with the ring reaching a VM-stage fence while the final job remained outstanding. The old logs omitted the VM fence ID. This is an inference. It neither confirms a correct translation nor identifies the failing operation. The differing VMIDs in the precommit and fault records remain unexplained.

The [incremental R341 diagnostic patch](../tools/stages341/) records actual same-context setup and final fence targets and counts deferred file holds. It leaves GPU commands and completion semantics unchanged. The module compiled and linked with the expected kernel release. Kbuild warned about a compiler version difference and skipped BTF because vmlinux was unavailable. The module has not been loaded. The working R317 binding passed its closing health check.

Host tests preserved the prior output byte for byte, including 40,000 concurrent counter updates. The new reader accepted eleven paired fixtures and rejected forty malformed or changing pairs. Separate file and fence stubs covered duplicate closes, callback races, failed allocations and balanced releases. No historical fault workload was replayed.

## Rounds 342–343 — Recording vkQuake startup on the 4700S

The 4700S compiled all six R336 startup shader binaries byte for byte as observed on the BC-250. Two recording-only runs ended before submission. The first launcher's closing check used the wrong working directory and was repeated separately. After correcting that path the full wrapper passed. Both runs left graphics and compute progress records unchanged with no logged precommit. No 4700S Quake frame was rendered.

| Device and console text | Unbatched draws | Batched draws | Total batched vertices |
|---|---:|---:|---:|
| BC-250 original | 527 | 9 | 3,156 |
| BC-250 with 24 extra visible characters | 551 | 10 | 3,300 |
| 4700S original, recording only | Unmeasured | 10 | 3,300 |

The displayed 4700S device name contains 24 more non-space characters. Six vertices per glyph account for the difference of 144. The longer reference label reproduced the exact recorded sequence of ten draw lengths and shader pairs. On the BC-250, batched and unbatched captures matched within each label choice. This resolves the draw-count discrepancy and leaves the earlier graphics timeout unexplained.

[Recording and label controls](../tools/record343/)

## Rounds 344–345 — vkQuake graphics state recorded by Mesa

The private ICD recorded two streams on both GPUs. The BC-250 used the matching compute-mask policy and longer console label from earlier experiments. Its three startup fences succeeded and its 320 × 240 capture matched the R343 padded reference. The 4700S used the recording-only engine with submissions denied. Graphics and compute progress stayed unchanged.

| Stream | Dwords | Packet headers | Register packet destinations | Selected writes | Distinct registers |
|---|---:|---:|---:|---:|---:|
| Initial graphics state before padding | 166 | 47 | 45 | 19 | 19 |
| Startup draw chunk before finalization | 1,163 | 286 | 221 | 75 | 34 |

All compared fields matched in order, including ten direct draw lengths and their recorded shader pairs. The compute destination words for SE0 through SE3 were 3, 3, 0, 0. SPI_SHADER_PGM_RSRC3_PS was 0x003f000f on both. These are software-generated settings. They do not measure physical CU occupancy. The checker rejected eight modified traces.

The selected fields show no difference explaining the prior graphics stall. GPU addresses, descriptor contents, memory mappings and the actual submission path remain unverified. No Quake pixels were rendered on the 4700S in this experiment.

[Trace patches and offline comparison](../tools/state345/)

## Rounds 346–347 — vkQuake startup texture and vertex bindings

The 4700S recorded ten draws under the submission filter. Its kernel progress counters stayed unchanged. The BC-250 completed the three permitted submissions and reproduced the expected startup image. The harness rejected subsequent submissions as designed.

All nine sampled or input image descriptors retained the same eight auxiliary words from update to draw recording. Each byte range fit its backing object and began at the binding base. All eight vertex draws fit the declared buffer ranges with a 24-byte stride. The selected graphics initialization and command records still matched.

Two diagnostic details mattered. RADV used global tracking with kernel-tracked local objects, so the per-set slot was inconclusive. The raw buffer descriptor stores 48 address bits. Sign-extending bit 47 for comparison with the full Mesa address corrected false range failures on both machines. No GPU addresses or commands were changed.

This narrows the search to issues the recording cannot observe, including GPU mapping visibility and execution-time synchronization. Neither is established as the cause. The 4700S has yet to render this frame. The [offline validator](../tools/bindings347) checks the selected profile.

## Round 348 — Preserve CPU page-table write errors

The experimental driver discarded a return value from the page-table update callback. A CPU reservation wait can return an interruption before any entries in that fragment are written. The old loop could advance past the fragment and report success. No saved Quake trace establishes that this happened during a stall.

The [incremental patch and host tests](../tools/vm348/) stop the native 13fd CPU walker at the first returned error, finish bookkeeping for earlier writes and preserve failed clears for retry. The SDMA path and other devices retain their existing behavior.

The module linked for the running kernel and its vermagic release matched. Reapplying the patch to the baseline reproduced the built sources. Extracted control flow passed 27 simulated failures, three successful ranges and four exclusions. Changing the return to suppress the error made the test fail. The module remains unloaded. There is no new GPU execution result.

## Round 349 — vkQuake final-pass synchronization

The default graphics stream already requested vector L0 and L1 invalidation, L2 writeback and L2 invalidation after draw nine and before the final fullscreen draw. The stronger experimental policy kept the same release control word and replaced the two-dword PFP synchronization packet with an eight-dword acquire requesting scalar invalidation. The recorded graphics chunk grew from 1,163 to 1,169 dwords.

Both 4700S recordings stopped before submission. Each matched the corresponding selected BC-250 graphics records, all nine image bindings and eight vertex ranges. The BC-250 completed three permitted submissions per variant and produced identical startup captures. The [comparison and patch](../tools/sync349/) cover this frame only. The optional policy remains off. The evidence gives no reason to attribute the earlier stall to a missing final-pass L2 request.

## Round 350 — Wider SafeTensors inference on the 4700S

The [tiled dense worker](../tools/mlp350/) accepts hidden layers up to 64 neurons. The Vulkan shader and dispatch shape stayed unchanged. The host stages pairs of GPU outputs for wider layers and checks the results. The six-submission limit still applies per batch.

The 64 → 64 → 48 → 32 → 10 classifier used 50 native compute submissions across ten batches on the 4700S. All 2,970 raw scores for the 297 held-out examples matched a separate untiled host evaluation exactly. Classification accuracy was 273/297 (91.92%). This establishes wider model support. It does not show an accuracy or speed improvement.

A synthetic case relying on hidden neuron 64 reproduced positive and negative scores. Three previous models and the default launcher check also matched. These checks brought the total to 59 compute submissions. Graphics counters stayed unchanged. No new Quake execution is claimed.

## Rounds 351–352 — Separate graphics stage masks

The [optional Mesa policy](../tools/split352/) narrowed the pixel shader mask from 0xf to 0xc. The recorded NGG mask stayed at 0x3. Among the selected vkQuake startup records, the only difference was SPI_SHADER_PGM_RSRC3_PS changing from 0x003f000f to 0x003f000c. Both variants matched the BC-250 records. The 4700S recorded vkQuake without submitting it.

The BC-250 rendered the Slipgate Complex with both tested rendering configurations under the split policy. The two starting captures matched their respective earlier references. Both views changed after movement. The runs logged 102 and 124 permitted graphics submissions.

The 4700S ran the six-frame WoodenEye movement sequence under the split policy. Its graphics preamble matched the selected split settings and the logged NGG masks were 0x3. All 663,552 captured bytes matched the reference. Graphics completion advanced by six jobs, compute counters stayed unchanged and the closing health check passed. The test does not establish physical wave placement, longer-session stability or a fix for vkQuake.

## Rounds 353–355 — Ordered X11 frame verification

The BC-250 ran four 120-frame WoodenEye sequences with scripted movement, a jump input and the FPS overlay. All 120 image hashes and draw signatures matched at corresponding positions across all four runs. Before explicit ordering, 232 of 240 initial checks needed another sample because the current upload and window contents had not yet been verified together. After ordering, all 240 passed on the first read.

On the 4700S the same [ordered capture library](../tools/present355/) passed the existing six-frame movement check with zero retries. All 663,552 captured bytes matched the independent reference, and all six graphics jobs completed. The permit-to-capture interval was 2–3 ms compared with 22 ms under the previous fixed-delay check. The 200 ms minimum pacing remains. This timing is not game FPS.

This resolves a measurement ambiguity for future runs. It cannot explain the earlier GPU fault or establish sustained rendering on the 4700S. The reference runs used a deterministic game clock and the target retained its six-frame limit.

## Round 356 — Checking fence progress before releasing work

The experimental native graphics and compute rings now resample writeback values outside the interval from the last processed sequence to the latest issued sequence. If the second sample is still outside that interval, the consumer leaves the outstanding slots alone and reports a rate-limited warning. The check handles 32-bit wraparound and retries if a concurrent consumer advances the sequence.

The module built locally and stayed unloaded. The extracted fence processing function passed 4,480 simulated ring cases plus checks for a transient bad sample, a competing consumer and an ambiguous sequence interval. The patch also reapplied cleanly to the preceding source.

The archived stall with 48 issued and 47 written and processed is inside the allowed interval. There is no evidence that a bad writeback caused the observed page faults. This change protects against false completion and cannot make an unfinished job complete. No faulting workload was repeated.

## Round 357 — Graphics command VMIDs and first fault reporting

The last logged graphics precommit used VMID 1 across four archived stalls. The interrupts reported 3 in three windows and 11 in one. The GC 10.1 fault status field uses bits 23 through 20. The kernel graphics and compute IB emitters encode the job VMID beginning at bit 24 of a different word. The preemption and compute validity flags in these trees are outside that four-bit ID field.

Host checks of both emitters passed 5,376 control combinations per source tree across the four archived builds and the new candidate. This weakens the hypothesis that ordinary control construction alone changed the ID. The checks cannot reconstruct the hardware execution of the old jobs.

The new experimental module records the top-level IB control IDs and freezes the latest graphics and compute summaries on the first qualifying fault. Host checks covered all 16 IDs, mixed controls, interleaved rings, abandoned staging, access restrictions and first-snapshot retention. The module was built but not loaded. No faulting workload was repeated. The page fault and stalled fence remain unresolved.

## Rounds 358–359 — Mixed texture filters in the experimental Vulkan driver

On the BC-250 the previous private sampler returned all-zero images when the minification and magnification filters differed. An opt-in change selects the appropriate filter using the sampler-clamped level of detail and handles point-coordinate rounding when truncation is disabled. The initial implementation still had large discrepancies near texel boundaries. The revised path passed both mixed combinations.

Across 43 mipmapped and seven single-level RGBA8 shapes, four filter pairs and 1,024 output pixels per case, all 819,200 channel comparisons against stock RADV were within one 8-bit step. The two equal-filter modes retained byte-identical output relative to the private control. Tests covered explicit integer and fractional levels, gradients and implicit level selection. This is a limited reference comparison.

BC-250 vkQuake completed the two level runs with 102 and 124 permitted submissions. Both starting images matched the corresponding Round 351 captures. In a separate startup comparison, the 4700S recorded ten draws with matching shader binaries and selected command records. The BC-250 completed the three permitted submissions before the harness withheld further work. The 4700S submitted no Quake work and its progress counters stayed unchanged.

This is a rendering correctness fix on the reference path. It does not explain the earlier GPU page faults or establish native Quake gameplay on the 4700S.

## Round 360 — Native convolutional inference on the 4700S

The SafeTensors adapter now accepts small convolutional networks. A trained digit model used six 4×4 filters with stride two, ReLU, and a 54-to-10 linear classifier. The host expanded the shared weights and staged intermediate results. The 4700S ran the arithmetic on its dedicated Vulkan compute queue with the existing shader.

All 2,970 output scores for 297 held-out images matched an independent direct convolution calculation exactly. The classifier predicted 274 labels correctly (92.26%). All 30 GPU submissions across ten batches passed output, guard, journal and fence checks. Graphics counters stayed unchanged. The final health check reported no outstanding module references.

Offline checks covered 343 convolution layouts and identical packing for five older dense models. The adapter retains the 64-feature limit at each convolution boundary and the six-pass limit per batch. It does not provide general model support or address the graphics fault.

## Rounds 362–364 — Narrowing the vkQuake startup fault

Two independent 4700S startup recordings used the older shader path with GPU submission blocked. Each matched the three shader pairs from Round 279 and recorded 551 draws, one fewer than the archive. One initial build omitted the range instrumentation and was excluded.

In both instrumented recordings all ten distinct archived fault page values overlapped the same 640×512 RGBA8 texture range. No overlap appeared in the other sampled images, input attachment, inspected descriptor ranges, vertex spans or executable shader ranges. The engine archive contains a console background of that size. The original failing allocation map was not captured. These later recordings cannot identify the original object, the faulting instruction or the cause of the VMID discrepancy.

Changing the saved filter preference did not change the startup sampler. An [optional engine patch](../tools/vkquake364/) changed just the console background sampler in the ten-draw startup comparison. The BC-250 produced a different startup image and completed the level runs with 102 and 124 permitted submissions. Both starting level captures matched their earlier counterparts byte for byte. Movement images varied with timing.

The 4700S and BC-250 matched on the selected startup records and bound shader binaries. Only the BC-250 submitted Quake work. The 4700S progress counters remained unchanged, so this is not a verified fix for the page fault.

## Rounds 365–366 — vkQuake address comparison and nearest filtering

On the 4700S, two recordings checked 46 selected memory spans apiece with submissions blocked. The shader binaries and selected descriptor records matched. With buffer presentation, all ten archived page values fell within the recorded console texture, spanning parts of rows 289–306. With linear presentation, none fell within any checked span. The original allocation map is missing. This comparison shows how strongly the overlap depends on allocation layout. It cannot identify the original faulting resource.

The optional RADV [nearest-filter path](../tools/point366/) retains the level bounds check. In the recorded console fragment shader, the first texture load moved from instruction 245 to 58. The short branch waits for one load and skips the fallback loads. Total static instruction count rose from 505 to 565. No timing improvement has been established.

On the BC-250, point samples matched stock exactly across seven texture shapes. Other tested filters differed by at most one channel level. All sampled output bytes matched Round 359. The startup capture and both initial level images matched Round 364 exactly. The two level runs completed with 102 and 124 submissions. Moving frames depend on timing.

The 4700S recorded matching startup shader binaries and selected descriptors. Its submission counters stayed unchanged. Native Quake rendering and fault recovery remain unverified on that board.

## Round 367 — Archived vkQuake upload ordering

Both saved Round 279 traces include 16 DMA recording messages before submission two, including the 640×512 copy. The submission wrapper logged a successful fence wait for submission two before requesting submission three on the same queue. The third wait timed out. Earlier draw messages indicate command recording and do not establish early GPU execution.

The build uses the Round 256 image copy helper, which requests a DMA idle wait after copying the rows. The Mesa general queue emits PFP synchronization for a synchronized DMA. This weakens the hypothesis that the host failed to wait for the upload submission. The logs do not prove which allocation was read, whether its mapping remained valid, or whether the shader saw the copied bytes. No new GPU work was issued.

## Round 368 — Accounting for vkQuake startup draws

Two 4700S recordings matched individual engine draw calls to RADV records, with a separate marker around the driver’s render clear. Both blocked GPU submission and left the kernel progress counters unchanged.

| Source | Individual glyphs | Batched glyphs |
| --- | ---: | ---: |
| Driver clear | 1 | 1 |
| Picture draws | 2 | 2 |
| Individual character draws | 547 | 2 |
| Character batches | 0 | 4 |
| Final pass | 1 | 1 |
| Total | 551 | 10 |

The original symbol logger counted the two pictures and the final pass. The engine used a cached function pointer for glyphs. Expanding the batches into six-vertex records reproduced the individual recording’s call categories, vertex counts and shader pairs in order. This comparison does not check vertex contents or pixels.

The Round 279 archive contains one additional six-vertex binding with the same shader pair used for pictures and text. Its precise source remains unknown. The archived first shader pair matches the recorded driver clear and has no explicit shader loads in the disassembly. The picture and text pair has buffer loads in both stages, and the final pass has fragment loads. These are static instructions. The trace cannot tell which ran at the fault or establish a cause.

## Rounds 369–373 — First native vkQuake startup capture

**The 4700S rendered the vkQuake 1.13.1 console at 320×240.** The graphics queue completed two uploads and the first render. The supervisor stopped before submission four. The raw RGBA capture has SHA-256 `10fe92d2099f384ecdd10ed35df559df42399aed41a2e099dbdf3ab25a32361c`.

![vkQuake startup console showing the AMD 4700S RADV device](vkquake372.png)

With the smaller 128×128 console image, batched text, linear presentation and separate pixel and geometry masks, Round 370 still lost the device at fence three. The job named VMID 1 and TCP read faults named VMID 3. After a reboot, the [first-pair experiment](../tools/first372/) selected mask 0x3 for both stages. Six WoodenEye frames matched the BC-250 across 663,552 bytes. The new vkQuake startup run then passed. A single success across different boots cannot establish causation or stability. Earlier software Vulkan movement checks are excluded from these GPU results.

## Rounds 374–375 — Two board hangs during vkQuake level loading

**Both attempts required a restart. No gameplay frame was verified on the 4700S.** The first log preserved 15 successful fence waits, 11 for submissions with presentation waits. Its last saved event was the request for submission 16. The second test skipped the console, spaced submissions by at least 200 ms and synced evidence more often. Three upload fences completed with matching driver counters. The last saved event was the request for submission four, before a recorded permit or completion.

Neither log establishes the last command executed by the GPU. The second recording includes a 1024×1024 integer image view and a three-vertex draw during upload preparation. The descriptor logger could not classify that draw. No surviving kernel fault record identifies a cause.

## Rounds 376–377 — Integer texture uploads on the BC-250

vkQuake stores surface indices in R32_UINT images. The private driver allowed linear storage for that format but excluded it from its four-byte DMA copy path. The [optional upload patch](../tools/upload377/) extends that path to eligible single-level images. Host tests passed a full copy, a padded subregion, an RGBA8 control and 12 rejection cases.

On the BC-250, readback matched every byte for 1024×1024, 13×11 and 65×63 images. The direct level test logged a 1024×1024 integer DMA copy before submission four, which completed. The Slipgate Complex loaded. All 23 submissions completed, 12 captures had distinct hashes, and the player's Y coordinate moved from −352 to −219.6. GPU lightmap updates and compute water warp were disabled.

These are reference-board results. The patch has yet to demonstrate stable gameplay on the 4700S.

## Round 378 — Native vkQuake level and movement on the 4700S

**The 4700S rendered 12 distinct frames of The Slipgate Complex and completed a scripted walk.** The player moved from (480, −352, 88.03) to (480, −219.6, 72.03). Eleven of the twelve raw 320×240 RGBA captures matched the corresponding BC-250 frames byte for byte, including the first and last. Frame two differed. [Frame hashes](quake378.sha256)

| First frame | After moving forward |
| --- | --- |
| ![Starting room](quake378-start.png) | ![Approaching the corridor](quake378-walk.png) |

The patched RADV driver logged a direct 1024×1024 integer texture upload before submission four. No direct draw was logged during those first four uploads. All 23 graphics submissions completed. Independent event logging on the BC-250 confirmed the sequence through the last fence. Graphics progress rose from 1 to 24 jobs, the compute counter stayed at 1, and the final check found no outstanding references or reported GPU faults.

The test used vkQuake 1.13.1 with the shareware data, a virtual X display, scripted forward movement, a 200 ms minimum delay before each permit, first-pair shader masks, the [integer upload change](../tools/upload377/) and a direct level start that skipped loading-console frames. GPU lightmap updates and compute water warp were disabled. This run establishes a short native gameplay sequence. It does not isolate the cause of the two earlier hangs or establish sustained performance.

## Round 379 — Keyboard movement repeated on the 4700S

Two separate vkQuake processes loaded The Slipgate Complex on the same boot. Both completed 36 gameplay frames and 58 graphics submissions, then exited cleanly. The first run sent progress events to the BC-250. The second ran independently. The 4700S rendered both runs using the Round 377 private driver.

On an isolated X display, the test pressed and released W, A and S through XTest. Player coordinates and captured pixels changed. The table shows the second run, in game units.

| Frame | Input just tested | X | Y |
| --- | --- | ---: | ---: |
| 2 | Initial position | 480.0 | −352.0 |
| 13 | W | 480.0 | −234.6 |
| 22 | A | 424.0 | −205.0 |
| 32 | S | 424.0 | −296.8 |

Graphics progress advanced from 24 to 140 jobs. The compute counter stayed at 1. Both runs passed closing fence, kernel log and module reference checks. These tests used a 35 ms delay before each permit after the first five submissions. They do not measure unrestricted game speed or long-session stability.

## Round 380 — 360 gameplay frames on the 4700S

The isolated X11 run completed **360 vkQuake gameplay frames and 570 fenced graphics submissions**. All 17 sampled images had distinct SHA-256 hashes. The input sequence included movement, turning, jumping and firing. The driver reported 710 total graphics jobs at exit, up from 140, with processed and written fences equal to the target. No GPU fault, reset or outstanding module reference appeared in the closing checks.

![The Slipgate Complex on the 4700S at frame 60](quake380.png)

The measured rate was 13.45 gameplay frames per second between the first and last frame reports at 320×240. This includes capture overhead, a 15 FPS game cap and a 35 ms wait before each permit after the first five submissions. It does not establish uncapped throughput, long-session stability or reliable operation on other levels.

## Round 381 — Desktop vkQuake and a second game on the same driver

The 4700S ran vkQuake on the desktop X display for 90 gameplay frames. The 320×240 window test disabled mouse capture and exited automatically after 135 successful graphics submissions. It averaged 13.94 FPS under the 15 FPS cap. The earlier isolated test covered keyboard movement. [Engine changes and conditions](../tools/vkquake381/)

Without reloading the kernel driver, the same private Vulkan library rendered six WoodenEye frames using SDL Vulkan. All 663,552 captured bytes matched the BC-250 reference. No X11 read retry was needed. Both closing checks passed. The two programs use different rendering options and supervised submissions. These results do not imply general Vulkan compatibility.

## Round 382 — 1,800 vkQuake gameplay frames on the 4700S

**The Slipgate Complex ran for 1,800 gameplay frames at 27.30 FPS under a 30 FPS cap.** The 4700S completed all 2,301 graphics submissions. Each submission had a successful fence wait and a corresponding increase in driver progress. All 65 sampled 320×240 frames had distinct hashes. [Raw RGBA hashes](quake382.sha256)

![Moving and firing in The Slipgate Complex on the 4700S](quake382.png)

The isolated X11 test repeated keyboard movement, turning, jumping and firing. A separate 90-frame desktop window check with mouse capture disabled completed 115 submissions at 29.34 FPS. Both runs passed the closing driver checks. The desktop check counted frame reports and fences without capturing the display.

The driver binary was unchanged from Round 377. Relative to Round 380, the game cap rose from 15 to 30 FPS, the wait before each permit after the first five submissions fell from 35 to 10 ms, and the isolated exit threshold rose from 360 to 1,800 frames. Measurements use the elapsed monotonic time between the first and last game frame reports. Rendering used the private buffer-based texture path and a supervised graphics queue. The earlier board hangs remain relevant. This covers about 66 seconds of one level, with sound, GPU lightmap updates and compute water warp disabled.

## Round 383 — Normal launcher, movement and console exit

The standard 30 FPS launcher ran without an automatic exit threshold in an isolated X11 window. The test left the client at spawn for most of the run, then held W for 1.3 seconds and entered `quit` through the game console. The player moved from (480, −352, 88.03) to (480, −50.08, 36.55). The before and after captures differed. The application exited normally after 1,620 gameplay frames and 1,981 successful fence waits, averaging 28.21 FPS.

Across eight separate vkQuake processes on this boot, the 4700S completed **4,044 gameplay frames and 5,241 graphics submissions**. This aggregate includes the two short desktop checks. It is not a continuous endurance test. One graphics marker and six WoodenEye submissions account for the remaining seven graphics jobs. At the final check the driver reported 5,248 graphics jobs, matching target, processed and written fence values of 10,496, no blocked submissions and zero outstanding module references. The compute counter stayed at its initial marker value.

The tested scope remains the shareware E1M1 map, a 320×240 window, the experimental per-submission supervisor, and the private RADV library. Other maps and resolutions, long play sessions, sound and networking remain unverified.

## Follow-up to Round 383 — Longer vkQuake session

A subsequent user play session hung the board. The saved log contains 3,437 gameplay frame reports, 4,230 completed submissions and a request for submission 4,231. The final request is not proof of execution. The incomplete log cannot identify the cause. The earlier finite tests remain valid, but this build can still hang during ordinary play.

## Rounds 384–385 — Quake II on the BC-250

The first Yamagi Quake II Vulkan run reached Outer Base from the original demo. All 212 submissions completed but three captures showed the HUD over a black scene. Both full-screen effects sampled in pixel coordinates. Changing the sampler and the two shaders together to use normalized coordinates restored the world. The [renderer and RADV changes](../tools/quake2-385/) also select single-level textures, a shared graphics and transfer queue, and linear sampled color attachments for this test.

The second BC-250 run completed 213 submissions with 115 presentation waits. Three captures at 320×240 showed the room, forward movement and changes in lighting. F9 exited cleanly. These are reference results, with the 4700S test still pending.

## Round 386 — Quake II on the 4700S

Yamagi Quake II loaded the original demo map demo1 (Outer Base) on 1002:13fd with the Round 385 Vulkan changes. The test ran in an isolated X display at 320×240 with sound disabled. The supervisor held W between frames 35 and 69 and sent F9 at frame 115. The graphics count advanced from 1 to 217 with all 216 submissions completed and the compute count unchanged at 1. The final sampled graphics fence values all matched at 434. Peak sampled Tctl was 67.5 °C.

![Outer Base, first capture](quake2-386.png)

This establishes a short run with input and visible 3D geometry. The 30 FPS setting is a cap. No sustained frame rate or long-session stability claim follows from this test.

## Round 387 — Separate game output from submission requests

With SDL sound enabled, buffered game output ended partway through the loading message immediately before Q2READY 28. The combined line failed the supervisor's prefix check and the game waited for permission. All 27 preceding jobs had completed and the counters agreed at 488. The test process was stopped without rebooting. The [supervisor](../tools/quake2-385/client.py) now directs standard output to a separate file and reads the submission protocol from standard error. This finding concerns the Quake II launcher only. It does not explain the earlier board hang.

## Round 388 — Quake II with sound and input

The interactive launcher ran under an isolated X display on the 4700S. Yamagi selected RADV GFX1013, loaded Outer Base from the free demo and initialized SDL PulseAudio at 44.1 kHz. Captures showed movement and weapon impacts. The test sent keyboard and mouse input, then exited with F9. Audio initialization was checked in the log. Playback quality was not assessed.

![Weapon impacts in Outer Base](quake2-388.png)

All 2,395 graphics submissions completed, including 1,401 frame submissions. After movement and firing, the supervisor counted 1,220 frame requests in 45.003 seconds, or 27.1 FPS at a 30 FPS cap. This measures the game loop in a stationary view at 320×240. Desktop presentation and extended gameplay remain untested. Peak sampled Tctl was 67.25 °C and the lowest sampled fan speed was 2,960 RPM. The post-run device, fence, kernel log and cooling checks passed.

## Round 389 — Quake II desktop renderer restarts

Two desktop sessions stopped after 10 and 91 completed submissions. In both traces, a new Vulkan initialization with the expected CU mask preceded a renderer sequence reset to 1. The supervisor still expected the preceding sequence to continue. It rejected the request before granting permission. This was an application exit and does not establish a cause for any board hang.

The supervisor now keeps the total completed count separate from the renderer sequence. It accepts a reset to 1 only immediately following verified initialization with no outstanding request. Both recorded failures passed offline replay through that check. Missing initialization, invalid numbering and a duplicate outstanding request were rejected. A separate live desktop run on RADV GFX1013 reached at least 370 frame requests with audio initialized. That run did not exercise the restart, so live restart verification remains open.

## Round 390 — Desktop Quake II and stock baseline

A desktop Quake II session completed 8,192 frame submissions and 13,086 graphics jobs. Sampled peak CPU Tctl reached 70 °C and the lowest sampled fan reading was 2,960 RPM. The player reported occasional stutter. The launcher deliberately waits 12 ms per submission after startup and periodically syncs the log. The trace lacks the timing needed to assign a cause. The module reference count returned to zero, and the health and fence checks passed.

With the GPU idle, a Q3-only telemetry snapshot returned PLL multiplier 40, requested and locked DID 0x20, and graphics VID 0x68 (500 MHz, nominal 0.900 V). No settings changed. The previous Round 134 raw-placement and guard audit passed again for all 40 individual selections. Those 1,740,800 checked sums belong to the earlier kernel tests. They do not establish per-WGP Vulkan compute or graphics health.

## Round 391 — First single-pair Vulkan compute check

All 20 requested pairs passed a pre-submit dry run with unchanged GPU counters. A thermal stop at 77.375 °C CPU Tctl prevented the first live attempt from starting. A later submission completed but was excluded because repeated preamble diagnostics interrupted the observer. The revised observer allows only identical mask reports in that position.

With SE0 mask 0x3 and SE1 mask zero, the next run matched 1,344 CPU reference values, preserved the input and 64 guard words, and reproduced the saved output. The compute fence reached 15 and the graphics counter stayed unchanged. Peak sampled CPU Tctl was 74.125 °C. The post-run reference count was zero. This GPU has no VRM temperature reading. [Test sources and limits](../tools/wgp391/).

## Round 392 — Graphics mask scope and compute progress

The 4700S exposes two shader engines with two shader arrays each. All four arrays had the low five WGP locations enabled at driver startup. The Quake II pixel stage used a CU_EN field of 0x3. It makes the first pair eligible in each array, giving four eligible WGPs for that stage. Neither occupancy nor the exact geometry-stage placement follows from this trace. The two compute destination words of 0x3 target a different set, SA0 on each engine. Only the graphics counter advanced during the game.

Mesa 26.0.3 src/amd/common/ac_gpu_info.c, set_custom_cu_en_mask, applies one graphics mask to all shader arrays and warns that a zero mask can make hardware ignore non-compute masks. Selecting one local pair cannot by itself isolate one physical WGP for a frame comparison. The graphics column stays unverified.

The first six Vulkan compute selections passed, including index 05 in SE0 SA1. The updated observer checks the short per-job journal window during each test and retains the full health checks before and after. After CPU temperature pauses the pre-launch cooling target was lowered to below 63 °C. These readings are CPU Tctl only. No scaling or clock changes were made.

## Round 393 — SE0 Vulkan compute selections

All ten SE0 requests completed on both arrays, one requested pair per submission. Each dispatch checked 1,344 numerical results and 64 guard words. The graphics count stayed fixed at 15,826. The selected engine and pair are the driver programming, with raw location IDs from the earlier kernel captures. The Vulkan shader does not read hardware IDs.

| WGP | SE | SA | Raw ID | Prior kernel CU pair | Vulkan compute | Isolated 3D | Peak CPU Tctl (°C) | Fence |
|---:|---:|---:|---:|---|---|---|---:|---:|
| 00 | 0 | 0 | 0 | Pass | Pass | Unverified | 74.125 | 15 |
| 01 | 0 | 0 | 1 | Pass | Pass | Unverified | 61.875 | 17 |
| 02 | 0 | 0 | 2 | Pass | Pass | Unverified | 62.125 | 19 |
| 03 | 0 | 0 | 8 | Pass | Pass | Unverified | 61.5 | 21 |
| 04 | 0 | 0 | 9 | Pass | Pass | Unverified | 61.75 | 23 |
| 05 | 0 | 1 | 0 | Pass | Pass | Unverified | 62.75 | 25 |
| 06 | 0 | 1 | 1 | Pass | Pass | Unverified | 62.625 | 27 |
| 07 | 0 | 1 | 2 | Pass | Pass | Unverified | 62.25 | 29 |
| 08 | 0 | 1 | 8 | Pass | Pass | Unverified | 62.875 | 31 |
| 09 | 0 | 1 | 9 | Pass | Pass | Unverified | 61.375 | 33 |

## Round 394 — All 20 stock Vulkan compute selections

One accepted dispatch per requested WGP passed at stock settings. The 20 runs verified 26,880 floating-point outputs against CPU calculations, 1,280 guard words, unmodified inputs and exact saved output. Every consecutive compute window advanced one job. Graphics stayed at 15,826. The module reference count returned to zero with no detected GPU faults. Before and after Q3 readings agreed at 500 MHz locked and nominal 0.900 V. The highest accepted workload sample was 74.125 °C CPU Tctl. A separate cooling check stopped at 83.5 °C before index 04 was submitted. That test resumed after cooling.

Each raw ID and individual CU result comes from the earlier hardware-ID kernel audit. The Vulkan test verified its programmed mask and exact result without sampling wave placement. A pair pass cannot independently certify both CUs. The graphics test will use balanced four-array slot groups.

| WGP | SE | SA | Raw ID | Prior kernel CU pair | Vulkan compute | Isolated 3D | Peak CPU Tctl (°C) | Fence |
|---:|---:|---:|---:|---|---|---|---:|---:|
| 00 | 0 | 0 | 0 | Pass | Pass | Unverified | 74.125 | 15 |
| 01 | 0 | 0 | 1 | Pass | Pass | Unverified | 61.875 | 17 |
| 02 | 0 | 0 | 2 | Pass | Pass | Unverified | 62.125 | 19 |
| 03 | 0 | 0 | 8 | Pass | Pass | Unverified | 61.5 | 21 |
| 04 | 0 | 0 | 9 | Pass | Pass | Unverified | 61.75 | 23 |
| 05 | 0 | 1 | 0 | Pass | Pass | Unverified | 62.75 | 25 |
| 06 | 0 | 1 | 1 | Pass | Pass | Unverified | 62.625 | 27 |
| 07 | 0 | 1 | 2 | Pass | Pass | Unverified | 62.25 | 29 |
| 08 | 0 | 1 | 8 | Pass | Pass | Unverified | 62.875 | 31 |
| 09 | 0 | 1 | 9 | Pass | Pass | Unverified | 61.375 | 33 |
| 10 | 1 | 0 | 0 | Pass | Pass | Unverified | 62.375 | 35 |
| 11 | 1 | 0 | 1 | Pass | Pass | Unverified | 62.75 | 37 |
| 12 | 1 | 0 | 2 | Pass | Pass | Unverified | 61.5 | 39 |
| 13 | 1 | 0 | 8 | Pass | Pass | Unverified | 62.125 | 41 |
| 14 | 1 | 0 | 9 | Pass | Pass | Unverified | 61.875 | 43 |
| 15 | 1 | 1 | 0 | Pass | Pass | Unverified | 62.75 | 45 |
| 16 | 1 | 1 | 1 | Pass | Pass | Unverified | 61.875 | 47 |
| 17 | 1 | 1 | 2 | Pass | Pass | Unverified | 62.5 | 49 |
| 18 | 1 | 1 | 8 | Pass | Pass | Unverified | 61.5 | 51 |
| 19 | 1 | 1 | 9 | Pass | Pass | Unverified | 62.875 | 53 |

A replay of the BC-250 reference walk matched the earlier BC-250 run at ten of twelve frame indices. Frames 2 and 9 each have two observed hashes. The [reference set](../tools/wgp391/bc250.sha256) was fixed before grading the graphics sweep. Each hash applies only to its listed frame number.

## Round 395 — Balanced slot 0 renders vkQuake

The first slot test used the low pair (0x003) across all four shader arrays. The graphics preamble reported pixel CU_EN 0x003 and hull CU_EN 0x003. All 24 logged NGG register calculations had the same final mask and zero late allocation. The driver preserved the upper register fields and left the separate compute destination words alone. This makes eight CUs eligible. The pre-existing LATE254 line describes a calculation before the final field override.

All 12 frames matched the frozen BC-250 reference set at their respective indices. All 23 graphics submissions completed. Sampled CPU Tctl peaked at 67.25 °C and the lowest sampled fan speed was 2,960 RPM. The post-run health check passed with zero outstanding references. This is a short group test and cannot attribute a pixel to a single CU. [Graphics changes and checks](../tools/wgp394/).

## Round 396 — Slot 1 graphics fault at stock

With 0x00C across the four arrays, five vkQuake submissions completed. Submission 6 returned VK_ERROR_DEVICE_LOST before the first frame capture. The kernel reported GFXHUB page faults including VMID 3. The last graphics fence was 31710 with completion and writeback at 31709. The compute fence stayed settled at 53. Native work was blocked with a deferred release and one outstanding module reference. Peak sampled CPU Tctl was 67.625 °C. Work stopped for reboot.

| Slot | Mask | WGP indices | Individual Vulkan compute | Balanced vkQuake |
|---:|---:|---|---|---|
| 0 | 0x003 | 0, 5, 10, 15 | 4/4 pass | 12/12 frames pass |
| 1 | 0x00C | 1, 6, 11, 16 | 4/4 pass | Failed before frame 1 |
| 2 | 0x030 | 2, 7, 12, 17 | 4/4 pass | Pending |
| 3 | 0x0C0 | 3, 8, 13, 18 | 4/4 pass | Pending |
| 4 | 0x300 | 4, 9, 14, 19 | 4/4 pass | Pending |

Exclude slot 1 from cumulative testing. The failure does not isolate a defective WGP or establish a cause. No clock or voltage changes were made.

## Round 397 — Slot 1 fault correlation

The six logged precommits were all for VMID 1. All five captured GFXHUB fault messages identified VMID 3. The detailed status was 0x0030113D (TCP read), and the fault-time VMID 3 observations reported zero hardware and software roots with valid_ids 0x2. The trace confirmed PS and HS mask 0x00C and 24 NGG calculations at 0x00C with late allocation zero. This mismatch between submission and fault IDs leaves the cause unresolved. Treat the slot as excluded from scaling, without labeling its four WGPs defective.

## Round 398 — Slot 2 passed after reboot

Fresh marker and guard tests completed on both rings. Q3 readback confirmed 500 MHz locked and nominal 0.900 V. The balanced 0x030 selection for WGP indices 2, 7, 12 and 17 matched the requested PS and HS fields and all 24 final NGG fields with zero late allocation. All 23 vkQuake submissions completed and all 12 captures matched their BC-250 reference sets. The graphics fence reached 48, compute stayed settled at 11 and the final module reference count was zero. Peak sampled CPU Tctl was 68 °C with minimum fan speed 2,986 RPM. Slot 1 remains excluded.

## Round 399 — Slot 3 passed at stock

With mask 0x0C0 on all four arrays, WGP indices 3, 8, 13 and 18 were eligible. The preamble PS and HS fields and 24 final NGG mask calculations agreed. All 23 graphics submissions completed, and 12 of 12 captures matched the BC-250 reference set. The module reference count returned to zero with clean fault checks. Peak sampled CPU Tctl reached 67.625 °C and the minimum fan reading was 2,986 RPM.

## Round 400 — Stock WGP map and slot 4 pass

Slot 4 (0x300) completed all 23 submissions, matched all 12 reference captures and passed the kernel, fence and module checks. Its sampled Tctl peak was 68.25 °C with minimum fan 2,986 RPM. All four passing groups had the requested PS and HS fields and 24 matching final NGG fields with late allocation zero.

The rows below pair the individual compute tests with the outcome of the four-WGP graphics group containing that index. The raw ID comes from the earlier kernel audit. Individual graphics placement and simultaneous use of every eligible CU are unmeasured.

| WGP | SE | SA | Raw ID | Vulkan compute | Slot mask | vkQuake group |
|---:|---:|---:|---:|---|---:|---|
| 00 | 0 | 0 | 0 | Pass | 0x003 | 12/12 pass |
| 01 | 0 | 0 | 1 | Pass | 0x00C | Failed, VM fault |
| 02 | 0 | 0 | 2 | Pass | 0x030 | 12/12 pass |
| 03 | 0 | 0 | 8 | Pass | 0x0C0 | 12/12 pass |
| 04 | 0 | 0 | 9 | Pass | 0x300 | 12/12 pass |
| 05 | 0 | 1 | 0 | Pass | 0x003 | 12/12 pass |
| 06 | 0 | 1 | 1 | Pass | 0x00C | Failed, VM fault |
| 07 | 0 | 1 | 2 | Pass | 0x030 | 12/12 pass |
| 08 | 0 | 1 | 8 | Pass | 0x0C0 | 12/12 pass |
| 09 | 0 | 1 | 9 | Pass | 0x300 | 12/12 pass |
| 10 | 1 | 0 | 0 | Pass | 0x003 | 12/12 pass |
| 11 | 1 | 0 | 1 | Pass | 0x00C | Failed, VM fault |
| 12 | 1 | 0 | 2 | Pass | 0x030 | 12/12 pass |
| 13 | 1 | 0 | 8 | Pass | 0x0C0 | 12/12 pass |
| 14 | 1 | 0 | 9 | Pass | 0x300 | 12/12 pass |
| 15 | 1 | 1 | 0 | Pass | 0x003 | 12/12 pass |
| 16 | 1 | 1 | 1 | Pass | 0x00C | Failed, VM fault |
| 17 | 1 | 1 | 2 | Pass | 0x030 | 12/12 pass |
| 18 | 1 | 1 | 8 | Pass | 0x0C0 | 12/12 pass |
| 19 | 1 | 1 | 9 | Pass | 0x300 | 12/12 pass |

The planned cumulative masks are 0x003, 0x033, 0x0F3 and 0x3F3. This excludes the failed slot and caps the sweep at 32 eligible CUs. Slot 1 is unresolved, so no individual CU is classified as defective.

## Round 401 — Stock scaling with 8 eligible CUs

The balanced mask 0x003 excludes slot 1. Both compute destination words were 0x00C03. A single dispatch of 32 workgroups with one invocation each matched 1,344 CPU values and preserved all 64 guard words. vkQuake completed 23 graphics submissions and matched all 12 indexed BC-250 frame references. PS, HS and 24 NGG mask calculations agreed. Both workload windows passed fault, fence and module reference checks. Peak sampled CPU Tctl was 61.375 °C during compute and 67.375 °C during graphics. Minimum sampled fan speed was 2986 RPM. The settings measure eligibility. Concurrent physical occupancy was not measured.

## Round 402 — Stock scaling with 16 eligible CUs

The balanced mask 0x033 excludes slot 1. Both compute destination words were 0x0CC33. A single dispatch of 32 workgroups with one invocation each matched 1,344 CPU values and preserved all 64 guard words. vkQuake completed 23 graphics submissions and matched all 12 indexed BC-250 frame references. PS, HS and 24 NGG mask calculations agreed. Both workload windows passed fault, fence and module reference checks. Peak sampled CPU Tctl was 62.75 °C during compute and 68.0 °C during graphics. Minimum sampled fan speed was 2986 RPM. The settings measure eligibility. Concurrent physical occupancy was not measured.

## Round 403 — Stock scaling with 24 eligible CUs

The balanced mask 0x0F3 excludes slot 1. Both compute destination words were 0x3CCF3. A single dispatch of 32 workgroups with one invocation each matched 1,344 CPU values and preserved all 64 guard words. vkQuake completed 23 graphics submissions and matched all 12 indexed BC-250 frame references. PS, HS and 24 NGG mask calculations agreed. Both workload windows passed fault, fence and module reference checks. Peak sampled CPU Tctl was 62.25 °C during compute and 67.125 °C during graphics. Minimum sampled fan speed was 2986 RPM. The settings measure eligibility. Concurrent physical occupancy was not measured.

## Round 404 — Stock scaling with 32 eligible CUs

The balanced mask 0x3F3 excludes slot 1. Both compute destination words were 0xFCFF3. A single dispatch of 32 workgroups with one invocation each matched 1,344 CPU values and preserved all 64 guard words. vkQuake completed 23 graphics submissions and matched all 12 indexed BC-250 frame references. PS, HS and 24 NGG mask calculations agreed. Both workload windows passed fault, fence and module reference checks. Peak sampled CPU Tctl was 62.0 °C during compute and 69.125 °C during graphics. Minimum sampled fan speed was 2986 RPM. The settings measure eligibility. Concurrent physical occupancy was not measured.

## Round 405 — Geometry 0x003 and pixels 0x003 at stock

With geometry and hull mask 0x003 and pixel mask 0x003, the 12 vkQuake captures matched the indexed BC-250 references. All 23 graphics submissions completed with zero outstanding references and clean fault checks. Peak sampled CPU Tctl was 69.25 °C and the lowest sampled fan speed was 2986 RPM. The graphics fields are shared across the four arrays. This test cannot determine which physical WGP processed any given fragment.

This was the control for a separate pixel-mask build. Q3 readback after the cumulative sweep still showed locked 500 MHz and nominal 0.900 V. The [stage split and cumulative compute changes](../tools/wgp405/) use separate private builds. The PS change is relative to Round 372 and the combined compute change is relative to Round 256. The cumulative shader dispatch uses 32 groups of one invocation, one per output row.

## Round 406 — Slot 1 fault reproduced with slot 0 pixels

At stock 500 MHz and nominal 0.900 V, the control with both masks set to 0x003 had just passed. Changing NGG and HS to 0x00C while keeping the pixel mask at 0x003 reproduced the failure on submission 6. The PS field was 0x003, the HS field was 0x00C, and all 24 NGG calculations ended at 0x00C with late allocation zero.

The first five submissions completed. All six precommits were for VMID 1. Two GFXHUB fault messages identified VMID 3 and the detailed status was again 0x0030113D (TCP read). The graphics fence stalled at 381 of 382 with one outstanding module reference. Compute stayed settled at 19. Peak sampled CPU Tctl was 67.125 °C. Submissions stopped for reboot.

Slot 1 pixel eligibility is unnecessary to reproduce the observed failure. This does not identify a defective CU, prove the fault originated in geometry, or establish that slot 1 pixels work. The reciprocal test remains pending.

## Round 407 — Slot 1 pixel-only retest and stage comparison

The fresh boot passed both marker checks. Q3 readback showed a locked 500 MHz and nominal 0.900 V. The reciprocal test set PS to 0x00C, HS to 0x003 and all 24 final NGG fields to 0x003 with late allocation zero. The first five submissions completed. Submission 6 returned VK_ERROR_DEVICE_LOST before the first capture. Peak sampled CPU Tctl was 67 °C and the minimum fan reading was 2,986 RPM.

All six recorded precommits used VMID 1. Of ten GFXHUB page-fault messages, nine named VMID 3 and one named VMID 11. All three detailed status samples were 0x0030113D (TCP read). The graphics fence remained at 13 of 14 and compute stayed settled at 11. The driver blocked further submissions and retained one module reference. No clock or voltage writes were issued.

| NGG and HS | PS | vkQuake result |
|---|---|---|
| 0x003 | 0x003 | 12/12 indexed reference frames passed |
| 0x00C | 0x00C | Device lost on submission 6 |
| 0x00C | 0x003 | Device lost on submission 6 |
| 0x003 | 0x00C | Device lost on submission 6 |

The slot 1 association reproduced with either stage assignment across three boots. The tests do not isolate an individual defective WGP or establish the underlying fault mechanism. Individual Vulkan compute requests for WGPs 1, 6, 11 and 16 passed. Keep 0x00C excluded from graphics. The largest clean short stock run to date used 0x3F3 (32 eligible CUs), with no claim of sustained stability.

## Round 408 — Static masking preflight

The 13fd initialization path cleared GC_USER_SHADER_ARRAY_CONFIG immediately after the normal per-array mask setter. The later WGP wake check also expected zero in every bank. A stock disable_cu parameter alone would not preserve a per-array selection in this test build.

The [separate diagnostic patch and checker](../tools/slot408/) apply only local WGP 1, selected by one bit per SE × 2 + SA bank, using the existing indexed initialization path. Readback is checked again after wake. The existing hardware-ID vector-add survey requests every physical position with 4, 8, 16 and 32 workgroups. Its destination mask stays wide. The offline check requires exact raw ID coverage of the remaining locations and intact guards. A mask readback alone cannot pass the test. The pilot requests bank 0 only. Q3 readback before loading the test build confirmed 500 MHz locked and nominal 0.900 V. Hardware results pending.

## Round 409 — Offline placement-check validation

An offline fixture assembled from archived control logs caught a false positive where a case-insensitive kernel bug check matched the end of the word debug. The corrected audit requires a word boundary. It accepted a synthetic 19-location fixture and rejected three alterations covering a forbidden raw ID, a bad register readback and a guard change. These are parser tests only.

## Round 410 — Hardware-ID proof of a single static exclusion

The pilot disabled only local slot 1 in SE0/SA0 (index 1). The active WGP bitmaps at initialization were 0x1D, 0x1F, 0x1F and 0x1F in SE-major order. After wake, indexed GC_USER_SHADER_ARRAY_CONFIG read back 0x00020000, 0, 0 and 0. Before and after Q3 readings agreed at 500 MHz locked and nominal 0.900 V.

The hardware-ID shader offered one CU selection in every WGP on both engines (0x55555 each). It checked 1,920 vector additions with intact guard words and no misplaced lanes. Each bit below represents one raw (SA << 4) | WGP_ID location. The disabled location never appeared. The 32-group dispatch alone reached all 19 remaining WGPs.

| Workgroups | SE0 raw mask | SE1 raw mask |
|---:|---:|---:|
| 4 | 0x0010304 | 0x0000000 |
| 8 | 0x0000000 | 0x1070306 |
| 16 | 0x3060305 | 0x2030307 |
| 32 | 0x3070305 | 0x3070307 |

The compute and graphics marker windows then passed with zero outstanding references. Peak CPU Tctl across the monitored initialization was 70.625 °C. These measurements establish one static exclusion in compute. They do not establish that 38 CUs work in graphics. The four graphics candidates require distinct boot-time configurations.

## Round 411 — Static-mask graphics control

With WGP 1 still disabled, the private graphics build checked all four kernel CU bitmaps (0x3F3, 0x3FF, 0x3FF, 0x3FF) and the 38-CU count. The control selected only slot 0 for graphics (0x003). The recorded PS and HS fields matched, as did all 24 NGG calculations with zero late allocation. All 23 submissions completed and all 12 indexed captures matched the BC-250 reference set. The graphics fence reached 48, compute remained at 19, and health checks found zero outstanding module references. Peak sampled CPU Tctl was 66.25 °C and the minimum fan reading was 2,986 RPM.

This control tests a restricted graphics mask on an asymmetrically harvested configuration. A 38-CU graphics pass has not been demonstrated. The [Mesa topology check](../tools/slot408/graphics-topology.patch) is relative to Mesa 26.0.3 and replaces the earlier mask patch in the private graphics build.

| Pending test | Only enabled slot 1 WGP | SE/SA | Disabled banks (hex) | Requested graphics mask |
|---|---:|---|---:|---:|
| A | 1 | 0/0 | E | 0x00F |
| B | 6 | 0/1 | D | 0x00F |
| C | 11 | 1/0 | B | 0x00F |
| D | 16 | 1/1 | 7 | 0x00F |

Each profile requires fresh initialization and a 17-location hardware-ID pass before vkQuake. No clock or voltage changes were made.

## Round 412 — Profile checks before Test A

All four staged profiles passed an offline consistency check. Synthetic variations of the pilot log modeled exactly one remaining slot 1 location (1, 6, 11 or 16). The checker accepted the intended profile and rejected the other three in each case. The [fixture script](../tools/slot408/check-profiles.py) requires the local lab captures.

Test A initially stopped before loading the test module. The expected framebuffer verification and preflight module were absent, and the first Q3 telemetry read returned status 0xFD. This is a startup condition. No WGP result was recorded, no graphics job was submitted, and no clock or voltage changes were made.

## Round 413 — Test A passes with WGP 1 eligible

Stock Q3 readings before and after initialization confirmed locked 500 MHz and VID 0x68 (nominal 0.900 V). Static profile 0xE excluded WGPs 6, 11 and 16. The indexed register checks passed. The compute shader observed exactly 17 WGPs (SE0 0x03050307, SE1 0x03050305), including WGP 1 in SE0/SA0. All 1,920 sums and guards passed.

Mesa confirmed the 34-CU topology. Graphics requested only slots 0 and 1 (0x00F), with slot 0 available in every array. PS and HS fields matched and all 24 NGG calculations reported 0x00F with zero late allocation. All 23 vkQuake submissions completed, including submission 6. All 12 indexed frames matched the BC-250 reference set. No GPU page faults appeared in the test window. Graphics and compute fences finished at 48 and 19 with zero outstanding module references. Peak sampled CPU Tctl was 65.875 °C and the minimum fan speed was 3,000 RPM.

This passes the mixed-slot test with WGP 1 as the sole eligible slot-1 candidate. Compute directly measured placement. The graphics test established eligibility and output correctness without logging physical graphics wave IDs. It does not qualify all 34 enabled CUs together. Tests B, C and D remain pending.

## Round 414 — Test B passes with WGP 6 eligible

Static profile 0xD excluded WGPs 1, 11 and 16. Q3 confirmed locked 500 MHz and nominal 0.900 V before and after initialization. Indexed readback and all 1,920 sums and guards passed. Hardware IDs covered exactly the expected 17 WGPs (SE0 0x03070305, SE1 0x03050305), with WGP 6 in SE0/SA1 the only slot-1 location observed.

Mesa checked the 34-CU topology. PS and HS fields matched the requested 0x00F graphics mask and all 24 NGG calculations matched with zero late allocation. All 23 vkQuake submissions completed, including submission 6. All 12 indexed captures matched the BC-250 references. No GPU page faults appeared in the test window. Graphics and compute fences finished at 48 and 19, with zero outstanding references. Peak sampled CPU Tctl was 67.75 °C and minimum fan speed was 3,000 RPM.

Tests A and B both passed with slot 0 available across all four shader arrays. Graphics eligibility is verified, while physical wave IDs were measured only for compute. Neither result establishes the maximum combined graphics count. Tests C and D remain pending.

## Round 415 — WGP 11 profile reproduces the submission 6 fault

Test C used static profile 0xB to exclude WGPs 1, 6 and 16. Stock Q3 readings before and after initialization confirmed locked 500 MHz and nominal 0.900 V. Indexed readback and all 1,920 sums and guards passed. Physical compute IDs covered exactly the expected 17 WGPs (SE0 0x03050305, SE1 0x03050307), including WGP 11 in SE1/SA0.

Mesa confirmed 34 CUs. PS and HS fields matched the requested 0x00F graphics mask and all 24 NGG calculations matched with zero late allocation. With slot 0 available everywhere and only WGP 11 eligible in slot 1, vkQuake submissions 1–5 completed. Submission 6 returned -4 (device lost). GFXHUB recorded VMID 3 TCP faults with status 0x0030113D. Graphics fence 14 remained outstanding at 13, compute was at 19, the driver blocked further work and one module reference remained. Testing stopped without a live retry or forced unload. Peak sampled CPU Tctl was 69.75 °C and minimum fan speed was 3,000 RPM.

The same mixed-slot workload passed profiles A and B. WGP 11 is the first isolated candidate associated with this failure. This does not distinguish a silicon fault from a graphics configuration or routing issue. Test D and combined verification are pending.

## Round 416 — Test D passes and completes slot 1 isolation

Profile 0x7 excluded WGPs 1, 6 and 11. Q3 confirmed locked 500 MHz and nominal 0.900 V before and after initialization. Indexed readback, 1,920 sums and guards passed. Physical compute IDs matched all 17 expected locations (SE0 0x03050305, SE1 0x03070305). Mesa confirmed 34 CUs. PS, HS and all 24 NGG checks matched 0x00F with zero NGG late allocation. All 23 submissions completed without a logged GPU page fault. Fences finished at graphics 48 and compute 19 with zero outstanding references. Peak sampled CPU Tctl was 64.125 °C and minimum fan speed was 2,986 RPM.

| Test | Sole slot 1 candidate | SE/SA | Hardware ID and math | vkQuake with slot 0 available |
|---|---:|---|---|---|
| A | 1 | 0/0 | Pass | 12/12 indexed frames |
| B | 6 | 0/1 | Pass | 12/12 indexed frames |
| C | 11 | 1/0 | Pass | Submission 6 device loss, VMID 3 TCP fault |
| D | 16 | 1/1 | Pass | 12/12 indexed frames |

Only the WGP 11 profile reproduced the failure. Physical ID coverage was measured in compute. The graphics tests checked eligibility and output, so the exact hardware cause remains open. Next candidate is 38 CUs with only WGP 11 disabled (profile 0x4). The largest combined graphics pass so far remains 32 CUs.

## Round 417 — 38 CUs pass stock compute and vkQuake together

The largest configuration verified so far is 19 WGPs (38 CUs). Static profile 0x4 disabled only WGP 11 at SE1/SA0, local slot 1. Indexed inactive register values were 0, 0, 0x20000, 0 in bank order. Read-only Q3 checks before and after initialization showed locked 500 MHz and VID 0x68 (nominal 0.900 V).

| SE/SA | Enabled WGP IDs | Excluded | CU bitmap | CUs |
|---|---|---|---|---:|
| 0/0 | 0, 1, 2, 3, 4 | None | 0x3FF | 10 |
| 0/1 | 5, 6, 7, 8, 9 | None | 0x3FF | 10 |
| 1/0 | 10, 12, 13, 14 | 11 | 0x3F3 | 8 |
| 1/1 | 15, 16, 17, 18, 19 | None | 0x3FF | 10 |

* The physical ID survey saw all 19 expected WGPs and no others (SE0 0x03070307, SE1 0x03070305). All 1,920 sums and guards passed.
* The [private compute preamble](../tools/slot408/compute38.patch) checks the exact 38-CU topology and requests both SE masks at 0x000FFFFF under the static exclusion. Vulkan compute matched 1,344 CPU reference values and 64 guards. Sampled CPU Tctl peaked at 62.125 °C.
* On the same boot, Mesa verified profile 4 and 38 CUs. Graphics requested 0x3FF across all arrays. PS and HS fields matched, and all 24 NGG calculations matched with zero late allocation. All 23 vkQuake submissions completed, including submission 6. All 12 indexed 320×240 RGBA captures matched the BC-250 reference set. Sampled CPU Tctl peaked at 64.25 °C. Minimum sampled fan speed across both workloads was 2,973 RPM.
* No GPU page faults appeared in the journal windows. Graphics fence 48 and compute fence 21 completed. Final driver state was unblocked with zero outstanding module references.

WGP 11 passed compute and was the only isolated slot-1 candidate associated with the graphics fault. The successful combined test supports excluding it for 3D. Physical wave IDs were collected for compute only. This short sequential test establishes a working 38-CU configuration, without establishing long-session stability, VRM temperature or a permanent silicon defect. The profile applies to the test boot only. No clock or voltage changes were made.

> **Clock correction (Round 424).** PLL0 selector 7 does not establish GFXCLK. Disregard the MHz labels below and do not repeat the sweep. Host filesystem errors occurred.

## Round 418 — 38 CU sweep at 500.00 MHz and nominal 0.900 V

Static profile 4 excluded WGP 11. Q3 confirmed lock, DID 0x20 and VID 0x68 before, between and after the two workloads. Final status was `pll=0x28 ctrl=0x20 live=0x2090053 tel=0x68000000 svi=0xf mp=0x80000000 DID=0x20 VID=0x68`. Vulkan compute passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures matched the BC-250 set. The test window was free of GPU page faults and outstanding references returned to zero.

CPU Tctl before / between / after was 62.125 / 66.25 / 62.625 °C. Maximum sampled Tctl was 66.25 °C and minimum monitored fan speed was 2960 RPM. VRM temperature is unmeasured. Median host time from release to observed settlement was 68.576 ms across 23 submissions and 68.634 ms across the 12 frame submissions (maximum 91.061 ms). These times include remote witness acknowledgments and host synchronization. They cannot establish GPU speedup or gameplay FPS.

## Round 419 — 38 CU sweep at 500.00 MHz and nominal 0.850 V

Static profile 4 excluded WGP 11. Q3 confirmed lock, DID 0x20 and VID 0x70 before, between and after the two workloads. Final status was `pll=0x28 ctrl=0x20 live=0x2090053 tel=0x70000000 svi=0xf mp=0x80000000 DID=0x20 VID=0x70`. Vulkan compute passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures matched the BC-250 set. The test window was free of GPU page faults and outstanding references returned to zero.

CPU Tctl before / between / after was 61.875 / 66.25 / 72.75 °C. Maximum sampled Tctl was 72.75 °C and minimum monitored fan speed was 2960 RPM. VRM temperature is unmeasured. Median host time from release to observed settlement was 68.333 ms across 23 submissions and 68.465 ms across the 12 frame submissions (maximum 69.108 ms). These times include remote witness acknowledgments and host synchronization. They cannot establish GPU speedup or gameplay FPS.

## Round 420 — 38 CU sweep at 500.00 MHz and nominal 0.800 V

Static profile 4 excluded WGP 11. Q3 confirmed lock, DID 0x20 and VID 0x78 before, between and after the two workloads. Final status was `pll=0x28 ctrl=0x20 live=0x2090053 tel=0x78000000 svi=0xf mp=0x80000000 DID=0x20 VID=0x78`. Vulkan compute passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures matched the BC-250 set. The test window was free of GPU page faults and outstanding references returned to zero.

CPU Tctl before / between / after was 62.5 / 65.75 / 72.25 °C. Maximum sampled Tctl was 72.25 °C and minimum monitored fan speed was 2960 RPM. VRM temperature is unmeasured. Median host time from release to observed settlement was 68.508 ms across 23 submissions and 68.557 ms across the 12 frame submissions (maximum 157.681 ms). These times include remote witness acknowledgments and host synchronization. They cannot establish GPU speedup or gameplay FPS.

## Round 421 — 38 CU sweep at 500.00 MHz and nominal 0.775 V

Static profile 4 excluded WGP 11. Q3 confirmed lock, DID 0x20 and VID 0x7c before, between and after the two workloads. Final status was `pll=0x28 ctrl=0x20 live=0x2090053 tel=0x7c000000 svi=0xf mp=0x80000000 DID=0x20 VID=0x7c`. Vulkan compute passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures matched the BC-250 set. The test window was free of GPU page faults and outstanding references returned to zero.

CPU Tctl before / between / after was 62.0 / 66.5 / 73.0 °C. Maximum sampled Tctl was 73.0 °C and minimum monitored fan speed was 2960 RPM. VRM temperature is unmeasured. Median host time from release to observed settlement was 57.632 ms across 23 submissions and 57.638 ms across the 12 frame submissions (maximum 68.708 ms). These times include remote witness acknowledgments and host synchronization. They cannot establish GPU speedup or gameplay FPS.

## Round 422 — 38 CU sweep at 571.43 MHz and nominal 0.900 V

Static profile 4 excluded WGP 11. Q3 confirmed lock, DID 0x1c and VID 0x68 before, between and after the two workloads. Final status was `pll=0x28 ctrl=0x1c live=0x1c90053 tel=0x68000000 svi=0xf mp=0x80000000 DID=0x1c VID=0x68`. Vulkan compute passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures matched the BC-250 set. The test window was free of GPU page faults and outstanding references returned to zero.

CPU Tctl before / between / after was 61.625 / 68.25 / 61.5 °C. Maximum sampled Tctl was 68.25 °C and minimum monitored fan speed was 2960 RPM. VRM temperature is unmeasured. Median host time from release to observed settlement was 68.599 ms across 23 submissions and 68.62 ms across the 12 frame submissions (maximum 68.845 ms). These times include remote witness acknowledgments and host synchronization. They cannot establish GPU speedup or gameplay FPS.

## Round 423 — Stop at 666.67 MHz after host filesystem errors

The 38-CU run at nominal 0.900 V reached locked DID 0x18 (live 0x01890053, VID 0x68) with WGP 11 excluded. The short compute check passed at peak sampled CPU Tctl 62 °C. Between workloads Tctl read 66.25 °C. The independent witness received the first frame hash and success through vkQuake submission 7. The host then reported a read-only filesystem, Btrfs checksum failures, application crashes and lost journal messages. Both root and home were read-only. Last observed graphics and compute fences were complete at 292 and 33 with zero module references and no driver block.

This point is incomplete and unsuitable for use. The cause of the system errors is unknown. A clean GPU fault window cannot be certified. No further workloads or live clock writes were attempted on the compromised host. Stock restoration is unconfirmed. The 800 and 1000 MHz points were skipped. Earlier short passes up to 571.43 MHz do not establish safe sustained operation. Return to stock and check system and storage integrity before any further testing.

## Round 424 — Correction to clock identification and cold boot storage checks

**Withdraw the GFXCLK labels derived from PLL0 selector 7 throughout this log. Do not repeat that sweep.** The previous helper used 0x0005B22C and the corresponding PLL0 status. The selector is suspected to affect SoC I/O. It cannot establish GPU frequency. This includes the earlier 500 MHz labels, the purported 571.43 MHz pass and the incomplete 666.67 MHz point. The nominal GFX VID readings and the recorded correctness tests remain observations at their original settings. No GPU frequency gain was established.

After a cold cycle both Btrfs subvolumes mounted read-write. All five device counters were zero. Journald reported unclean or damaged journal files. SMART passed overall with zero pending and offline-uncorrectable sectors, but historical reallocations and interface CRC errors are present. These observations cannot establish a single cause. A read-only filesystem scrub is in progress. The previous sweep helper and launchers have been retired. No clock changes were made this boot.

## Round 425 — Cold boot storage scrub passes, stock frame 4 differs by one byte

The read-only Btrfs scrub completed in 26 minutes 33 seconds over approximately 110.35 GiB with no errors found. Both subvolumes remained read-write. All five device counters were zero. SMART reallocation and interface CRC counts stayed unchanged through the scrub, with no pending or offline-uncorrectable sectors. This cannot exclude intermittent storage issues or establish the cause of the earlier incident.

Fresh static profile 4 excluded WGP 11. All 19 expected locations were observed, with 1,920 correct sums and clean guards. Vulkan compute passed 1,344 checks and 64 guards. The stock graphics test stopped after submission 10. Frames 1–3 matched. Frame 4 differed from the prior BC-250-matched capture in one of 307,200 bytes. At zero-based (152, 194) the blue channel was 11 instead of 10. The reference hash starts with 308723b93c80 and the new capture starts with 980d5459ad92. No tolerance or new reference was added. Graphics fence 22 and compute fence 21 completed, the driver was unblocked with zero outstanding references and the test window showed no GPU page fault or storage error. Peak sampled CPU Tctl was 62.25 °C in compute and 64 °C during graphics.

Three read-only Q3 snapshots after the stop returned identical values.

| SMN | Raw value | Interpretation under the proposed PLL7 mapping |
|---|---|---|
| 0x0005F834 | 0x0000001E | Multiplier 30, VCO 3,000 MHz |
| 0x0005F8FC | 0x00000018 | Control DID 24 |
| 0x0005F910 | 0x00000005 | Deep sleep divisor 32 |
| 0x0005F91C | 0x00000000 | Bypass field zero |
| 0x0005F920 | 0x01890053 | Locked, live DID 24, divisor 6 |
| 0x0005A058 | 0x68000000 | VID 0x68, nominal 0.900 V |

The indicated PLL7 divided frequency is 500 MHz. The snapshots alone cannot establish clock routing or sustained in-game frequency. No clock or voltage writes were made. The exact stock graphics baseline remains unresolved and the frequency sweep is on hold.

## Round 426 — PLL7 profile at 500.00 MHz and nominal 0.900 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x18 ds=0x5 bypass=0x0 live=0x01890053 tel=0x68000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 103 µs for one compute batch and a median of 275.5 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 63.125 °C across the checks and 62.0 °C during workloads. VRM temperature remains unmeasured.

## Round 427 — PLL7 profile at 600.00 MHz and nominal 0.900 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x14 ds=0x5 bypass=0x0 live=0x01490053 tel=0x68000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 87 µs for one compute batch and a median of 231.5 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 70.75 °C across the checks and 64.5 °C during workloads. VRM temperature remains unmeasured.

## Round 428 — PLL7 profile at 500.00 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x18 ds=0x5 bypass=0x0 live=0x01890053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 101 µs for one compute batch and a median of 274.5 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 67.25 °C across the checks and 67.25 °C during workloads. VRM temperature remains unmeasured.

## Round 429 — PLL7 profile at 600.00 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x14 ds=0x5 bypass=0x0 live=0x01490053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 86 µs for one compute batch and a median of 232.0 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 70.75 °C across the checks and 63.5 °C during workloads. VRM temperature remains unmeasured.

## Round 430 — PLL7 profile at 666.67 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x12 ds=0x5 bypass=0x0 live=0x01290053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 78 µs for one compute batch and a median of 214.5 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 69.125 °C across the checks and 62.375 °C during workloads. VRM temperature remains unmeasured.

## Round 431 — PLL7 profile at 750.00 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0x10 ds=0x5 bypass=0x0 live=0x01090053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 71 µs for one compute batch and a median of 192.0 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 68.25 °C across the checks and 64.75 °C during workloads. VRM temperature remains unmeasured.

## Round 432 — PLL7 profile at 857.14 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0xe ds=0x5 bypass=0x0 live=0x00e90053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 71 µs for one compute batch and a median of 173.0 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 65.375 °C across the checks and 63.375 °C during workloads. VRM temperature remains unmeasured.

## Round 433 — PLL7 profile at 1000.00 MHz and nominal 0.850 V

Profile 4 excluded WGP 11 throughout. Q3 readback after the run was `pll=0x1e ctrl=0xc ds=0x5 bypass=0x0 live=0x00c90053 tel=0x70000000 busy=0xf`. The 38-CU compute test passed 1,344 values and 64 guards. All 23 vkQuake submissions completed and all 12 indexed captures passed the per-channel tolerance of one code value. 12 frames matched exactly and 0 channel values differed by one. No larger differences were accepted. No new GPU faults or Btrfs/SATA errors were found and outstanding module references returned to zero.

AMD hardware-ring fence initialization to signal took 56 µs for one compute batch and a median of 152.0 µs across 12 frame submissions. These intervals include queue and interrupt overhead and exclude network acknowledgments. Single short runs are insufficient to establish sustained performance. Maximum sampled CPU Tctl was 65.875 °C across the checks and 64.75 °C during workloads. VRM temperature remains unmeasured.

## Round 434 — 38-CU PLL7 sweep and verified stock restoration

The PLL7 divider followed all six targets. Each point passed one compute batch (1,344 CPU comparisons and 64 guards) and all 23 vkQuake submissions. No new GPU faults or Btrfs/SATA errors were detected during the runs. CPU Tctl peaks include checks before, between and after workloads. VRM temperature was unavailable. The 12 frame-bearing submissions per point were matched to their AMD hardware-ring fence IDs. Times include scheduling and interrupt overhead and exclude remote witness acknowledgments. Speedups compare the same voltage at 500 MHz.

| MHz | Nominal V | Live DID | Exact frames | ±1 channels | Compute µs | Compute speedup | Median frame µs | Frame speedup | Peak Tctl °C |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 500.00 | 0.900 | 0x18 | 12/12 | 0 | 103 | 1.00× | 275.5 | 1.00× | 63.125 |
| 600.00 | 0.900 | 0x14 | 12/12 | 0 | 87 | 1.18× | 231.5 | 1.19× | 70.75 |
| 500.00 | 0.850 | 0x18 | 12/12 | 0 | 101 | 1.00× | 274.5 | 1.00× | 67.25 |
| 600.00 | 0.850 | 0x14 | 12/12 | 0 | 86 | 1.17× | 232.0 | 1.18× | 70.75 |
| 666.67 | 0.850 | 0x12 | 12/12 | 0 | 78 | 1.29× | 214.5 | 1.28× | 69.125 |
| 750.00 | 0.850 | 0x10 | 12/12 | 0 | 71 | 1.42× | 192.0 | 1.43× | 68.25 |
| 857.14 | 0.850 | 0x0E | 12/12 | 0 | 71 | 1.42× | 173.0 | 1.59× | 65.375 |
| 1000.00 | 0.850 | 0x0C | 12/12 | 0 | 56 | 1.80× | 152.0 | 1.81× | 65.875 |

Stock was restored by lowering the clock first. Final Q3 readback was locked DID 0x18, status 0x01890053 and VID 0x68. This verifies short-run scaling only. The prior single-channel deviation from Round 425 is recorded separately. No persistent clock or voltage configuration was installed.

## Round 435 — Host hang reported after the stock verification

The stock 500 MHz, nominal 0.900 V verification completed all 23 submissions and 12 exact captures, independently acknowledged by the witness. Graphics fence 436 and compute fence 37 were settled, with zero outstanding references. Peak sampled CPU Tctl was 65.125 °C. The last graphics submission was logged at 15:52:40 local time. The new benchmark executable finished building at 15:53:01 and ordinary desktop journal entries continued through 15:53:46. No timed benchmark or new clock change had started.

A host hang and reboot followed. No GPU fault, storage error, machine check or persistent crash dump explains it. The gap after the test prevents attributing it to a particular cause. One kernel callback suppression notice was present. A short correctness pass cannot establish idle or long-session stability.

## Round 436 — A second host hang after the stock verification

Fresh profile 4 initialization confirmed the 19 expected physical WGPs, with WGP 11 excluded. The short compute check passed at peak sampled CPU Tctl 62.25 °C. Q3 readback before graphics was PLL7 DID 0x18 locked, nominal 0.900 V. No clock or voltage writes were issued.

The independent BC-250 witness recorded all 23 completed graphics submissions, fence 48 settled, all 12 indexed hashes matching exactly and the final pass marker. The supervisor emits that marker only after vkQuake exits successfully. The local progress record also showed compute fence 21 settled with no driver block. The final capture was timestamped 16:06:51 local time. The saved kernel journal stops earlier, so the final fault window, post-run reference count and graphics temperature peak cannot be certified.

The board hung again before any uncapped or higher-resolution trial. After reboot, Btrfs counters were zero and SMART reallocation, pending, offline-uncorrectable and CRC counts were unchanged. Persistent crash storage contained no report. The repeated observation warrants checking driver cleanup and idle behavior independently of rendering. No root cause is established. Higher-load testing is suspended.

## Round 437 — Two-minute idle control after initialization and markers

Fresh 38-CU profile 4 at locked PLL7 DID 0x18 and nominal VID 0x68. The standard initialization includes a physical-ID compute survey and one userspace marker on each engine. All 19 expected locations were observed. A separate BC-250 process acknowledged and saved samples at approximately four per second. During the first 120 seconds of idle, graphics fence 2 and compute fence 19 stayed settled. Module references were zero, Linux runtime PM stayed active with zero suspended time, and peak CPU Tctl was 62.375 °C. No monitored fault or Btrfs error was observed.

This control includes the initialization work. It does not isolate a completely unused device or rule out internal clock gating.

## Round 438 — Two-minute idle control after Vulkan compute

On the same stock profile 4 boot, all 1,344 CPU comparisons and 64 guards passed. The compute workload sampled peak CPU Tctl of 62.25 °C. For 120 seconds after compute, graphics fence 2 and compute fence 21 stayed settled, module references were zero, and runtime PM remained active with no suspended time. Remote samples showed peak idle-window CPU Tctl of 64.25 °C. No monitored fault or Btrfs error was observed. This did not reproduce either prior hang within the observed window.

## Round 439 — Monitored post-vkQuake idle did not reproduce the hang

The stock 38-CU profile with WGP 11 excluded completed 23 graphics submissions and 12 exact frame matches. The separate exit observer saw graphics fence 48 settled, then module references fall from one to zero, then the vkQuake process disappear. The module reference was already zero about 0.31 seconds before the first observation of process exit. The BC-250 also received the successful exit marker.

The [telemetry CSV](../tools/idle437/telemetry.csv) contains 2,499 samples cross-checked against the independent BC-250 log. The maximum sample gap was 251 ms. Rows below include the full interval carrying each phase label, including housekeeping after each timed hold.

| After | Observed seconds | Graphics / compute fences | Median / peak CPU Tctl °C |
|---|---:|---|---|
| Initialization and markers | 133.901 | 2 / 19 | 52.125 / 62.375 |
| Vulkan compute | 134.399 | 2 / 21 | 52.125 / 71.000 |
| vkQuake | 246.017 | 48 / 21 | 52.125 / 66.875 |

No fence drift, residual module reference, runtime suspend, GPU fault or storage warning appeared in any idle interval. Final checks confirmed zero Btrfs counters, unchanged SMART counts, an unblocked driver, locked PLL7 DID 0x18 and VID 0x68. No clock or voltage writes were issued.

The prior hangs remain unexplained. This pass provides no evidence of a stuck final fence, leaked reference or Linux runtime suspend in this run. Software runtime status cannot resolve internal clock gating. Regular monitoring and the extended pauses changed activity relative to the earlier failures. No higher-load benchmark was run during this diagnostic.

## Round 440 — Correction to the timeline of both host hangs

The previous conclusion that benchmark startup had not begun was too strong. A later search found separate benchmark run directories with a durable pre-launch journal cursor on **both** boots. In the surviving launcher the cursor is saved before starting Xvfb or vkQuake. It does not show whether any later draw was submitted. Neither directory retained a render log, frame, configuration or fence trace. The exact workload, clock and rail state at the instant of the hangs are unknown.

| Boot | Last verified workload | Last surviving graphics evidence | Later surviving setup artifact (local time) |
|---|---|---|---|
| First | 320×240, 38 CUs, 500 MHz, nominal 0.900 V, 200 ms pacing | Fence 436 and 12 exact captures, successful exit | Benchmark cursor saved 15:53:50, after the last desktop journal message at 15:53:46 |
| Second | 320×240, 38 CUs, 500 MHz, nominal 0.900 V, 200 ms pacing | Fence 48 and 12 exact captures, successful exit | Benchmark cursor saved 16:07:03 after the final capture at 16:06:51 |

The second cursor references a kernel record at 16:06:50.842 that was absent from the persisted kernel journal. Several recent intermediate files were empty after the abrupt shutdowns. The surviving logs cannot distinguish a power event from a driver, allocation or other host failure. They do not prove a 1 GHz run. The cold-start diagnostic will use capped rendering only. Current checks found both mounts read-write, five zero Btrfs counters, unchanged SMART counts and no current kernel storage errors. The last completed scrub predates both hangs.

## Round 441 — Capped benchmark stopped at preflight

The current boot showed a stock driver discovery failure (-22), an unbound GPU and no verified GFXHUB framebuffer or expected preflight module. The first read-only Q3 readiness check returned status 0xFD. Neither the live clock nor the rail VID could be verified. No test module was loaded, no graphics work was submitted and no clock or voltage writes were attempted.

Both Btrfs mounts were read-write. All five device counters remained zero, SMART counts were unchanged, and the current kernel log showed no new storage errors. The 60 FPS harness passed offline file and synthetic timing checks only. There are no measured low-CU performance or power results for this boot.

## Round 442 — Capped vkQuake at 320x240, 8 graphics CUs requested

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x003. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed stock PLL7 DID 0x18 and nominal VID 0x68. The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.74 FPS. Frame times were 16.089 / 16.748 / 17.445 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 2 → 684. CPU Tctl peaked at 66.25 °C and the final one-second median was 58.9375 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.17 MiB VRAM and 131.11 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 443 — Capped vkQuake at 640x480, 8 graphics CUs requested

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x003. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed stock PLL7 DID 0x18 and nominal VID 0x68. The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.72 FPS. Frame times were 15.757 / 16.744 / 17.694 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 684 → 1366. CPU Tctl peaked at 62.875 °C and the final one-second median was 52.5 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 135.8 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 444 — Capped vkQuake at 1280x720, 8 graphics CUs requested

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x003. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed stock PLL7 DID 0x18 and nominal VID 0x68. The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.73 FPS. Frame times were 15.912 / 16.761 / 17.563 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 1366 → 2048. CPU Tctl peaked at 63.0 °C and the final one-second median was 55.6875 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 148.33 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 445 — Capped vkQuake at 1920x1080, 8 graphics CUs requested

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x003. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed stock PLL7 DID 0x18 and nominal VID 0x68. The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 54.52 FPS. Frame times were 16.175 / 18.076 / 25.625 ms (minimum / median / maximum). The run completed 344 graphics submissions, with fence counter 2048 → 2736. CPU Tctl peaked at 62.375 °C and the final one-second median was 54.4375 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 446 — Capped vkQuake at 1920x1080, 16 graphics CUs requested

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x033. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed stock PLL7 DID 0x18 and nominal VID 0x68. The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.75 FPS. Frame times were 15.32 / 16.691 / 18.0 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 2736 → 3418. CPU Tctl peaked at 62.125 °C and the final one-second median was 55.0 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 447 — Capped vkQuake at 1920x1080, 38 graphics CUs at 500.00 MHz

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x3ff. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed locked PLL7 DID 0x18 and VID 0x68 (0.900 V nominal). The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.76 FPS. Frame times were 15.579 / 16.743 / 18.304 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 3418 → 4100. CPU Tctl peaked at 66.5 °C and the final one-second median was 55.75 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 448 — Capped vkQuake at 1920x1080, 38 graphics CUs at 500.00 MHz

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x3ff. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed locked PLL7 DID 0x18 and VID 0x70 (0.850 V nominal). The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.76 FPS. Frame times were 15.308 / 16.723 / 18.622 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 4100 → 4782. CPU Tctl peaked at 67.5 °C and the final one-second median was 60.25 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 449 — Capped vkQuake at 1920x1080, 38 graphics CUs at 600.00 MHz

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x3ff. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed locked PLL7 DID 0x14 and VID 0x70 (0.850 V nominal). The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.76 FPS. Frame times were 15.355 / 16.735 / 18.517 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 4782 → 5464. CPU Tctl peaked at 63.0 °C and the final one-second median was 55.75 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 450 — Capped vkQuake at 1920x1080, 38 graphics CUs at 666.67 MHz

The 38-CU static profile excluded WGP 11. PS, HS and NGG requested mask 0x3ff. This tests eligible graphics CUs, without measuring per-wave occupancy or rail power. Q3 readbacks before and after the test confirmed locked PLL7 DID 0x12 and VID 0x70 (0.850 V nominal). The E1M1 run used a 60 FPS cap with synchronous fence checks, Xvfb and no per-frame capture.

Across 300 presentation intervals the measured rate was 59.75 FPS. Frame times were 15.178 / 16.736 / 18.498 ms (minimum / median / maximum). The run completed 341 graphics submissions, with fence counter 5464 → 6146. CPU Tctl peaked at 64.0 °C and the final one-second median was 56.8125 °C. These readings cannot establish steady-state VRM temperature. Sampled peaks were 2.18 MiB VRAM and 172.22 MiB GTT. No new GPU fault or storage error was detected. Post-run idle checks held for 120 seconds with zero module references.

## Round 451 — Vulkan compute stress at 128 iterations per output

A preliminary 128-iteration run ended at the host time limit after 171 verified dispatches, before the next submission. All observed fences settled. The revised check copies mapped memory into CPU memory before comparing every word and ends at five seconds or 300 dispatches, whichever comes first.

At 500 MHz and nominal 0.900 V, mask 0x003 per array requested eight CUs with WGP 11 excluded. The shader ran 4,096 groups of 64 lanes per dispatch, rotating input indices between submissions. The CPU checked all 78,381,056 output words, source data, two controls and 190 guard words across 299 dispatches. All passed, covering 10,032,775,168 integer loop iterations. The shader also passed a software Vulkan check against the CPU reference.

One dispatch was outstanding at a time, capped at 60 per second. Elapsed time was 5.019 s. Median and maximum host submit-to-fence times were 1.425 and 1.557 ms. Compute fence targets advanced from 365 to 963. Sampled CPU Tctl peaked at 61.750 °C. VRAM and GTT peaked at 2.16 and 11.30 MiB. No new GPU faults or storage errors were detected. Module references held at zero during 120 seconds of monitored idle. These short bursts cannot establish full-load stability, GPU occupancy or VRM temperature.

## Round 452 — Vulkan compute stress at 512 iterations per output

A preliminary 128-iteration run ended at the host time limit after 171 verified dispatches, before the next submission. All observed fences settled. The revised check copies mapped memory into CPU memory before comparing every word and ends at five seconds or 300 dispatches, whichever comes first.

At 500 MHz and nominal 0.900 V, mask 0x003 per array requested eight CUs with WGP 11 excluded. The shader ran 4,096 groups of 64 lanes per dispatch, rotating input indices between submissions. The CPU checked all 78,118,912 output words, source data, two controls and 190 guard words across 298 dispatches. All passed, covering 39,996,882,944 integer loop iterations. The shader also passed a software Vulkan check against the CPU reference.

One dispatch was outstanding at a time, capped at 60 per second. Elapsed time was 5.004 s. Median and maximum host submit-to-fence times were 5.317 and 5.457 ms. Compute fence targets advanced from 963 to 1559. Sampled CPU Tctl peaked at 60.500 °C. VRAM and GTT peaked at 2.16 and 11.30 MiB. No new GPU faults or storage errors were detected. Module references held at zero during 120 seconds of monitored idle. These short bursts cannot establish full-load stability, GPU occupancy or VRM temperature.

## Round 453 — Vulkan compute stress at 1024 iterations per output

The workload doubles the previous arithmetic depth while retaining the same CU mask, dispatch rate limit and host checks. The host spent 49.9% of the measured interval submitting and waiting for fences. This includes driver overhead and does not measure GPU utilization directly.

At 500 MHz and nominal 0.900 V, mask 0x003 per array requested eight CUs with WGP 11 excluded. The shader ran 4,096 groups of 64 lanes per dispatch, rotating input indices between submissions. The CPU checked all 62,390,272 output words, source data, two controls and 190 guard words across 238 dispatches. All passed, covering 63,887,638,528 integer loop iterations. The shader also passed a software Vulkan check against the CPU reference.

One dispatch was outstanding at a time, capped at 60 per second. Elapsed time was 5.009 s. Median and maximum host submit-to-fence times were 10.494 and 10.645 ms. Compute fence targets advanced from 1559 to 2035. Sampled CPU Tctl peaked at 68.000 °C. VRAM and GTT peaked at 2.16 and 11.30 MiB. No new GPU faults or storage errors were detected. Module references held at zero during 120 seconds of monitored idle. These short bursts cannot establish full-load stability, GPU occupancy or VRM temperature.

## Round 454 — Hard hang at the 16-CU compute smoke-test boundary

Testing stopped after a hard hang and reboot. The planned smoke test was one 128-iteration dispatch at 500 MHz and nominal 0.900 V, requesting mask 0x033 per shader array with WGP 11 excluded. The test sequence required stock readback before the phase change. The local readback file did not survive.

The remote recorder retained 60 samples at 5 Hz. The last sample was the first tagged for the smoke test, before the launcher's phase acknowledgement completed. It recorded Tctl 61.25 °C, fan 2,986 RPM, zero module references, zero Btrfs error counters and no flagged kernel events. All samples showed unchanged graphics and compute precommit counts of 3,073 and 1,009. The corresponding fence targets, processed values and writebacks remained equal at 6,146 and 2,035. No subsequent sample or normal recorder termination marker arrived.

There is no confirmation that the first dispatch reached the GPU. Activity after the last sample remains unknown. Classify this attempt as inconclusive. Neither a defective WGP nor a power trip is established. The prior eight-CU bursts passed their short checks. Long-term stability remains unresolved.

After reboot both mounts were writable, Btrfs device counters were zero and SMART counts were unchanged. No persistent crash record was available. Several newly created local harness files had zero length. Keep GPU testing suspended and preserve launch, device-open, submission and fence milestones remotely before any future reproduction.

## Round 455 — Driver and native marker checks after the hang

The initial unbound probe returned -110 on both the hang boot and the subsequent boot. On the subsequent boot the diagnostic driver initialized successfully and its placement audit passed 1,920 sums, guards and readback across 19 WGPs, with WGP 11 excluded. The initial timeout alone does not distinguish the hang from a successful start.

The BC-250 acknowledged checkpoints on either side of driver initialization, GTT allocation and the two native marker submissions. Compute and graphics each completed one marker with 1,023 guards correct. Both used VMID 1. The observed fence targets were 19 for compute and 2 for graphics. Stock readback showed a locked 500 MHz and nominal 0.900 V. The following 120 seconds of monitored idle showed stable counters and zero module references. This isolates basic driver initialization from the later Vulkan device and submission path. No sustained workload ran.

## Round 456 — One instrumented 16-CU Vulkan dispatch passed

The BC-250 recorded 18 blocking checkpoints between launch and exit. The module reference count rose from zero to one during enumeration and returned to zero on exit. The compute precommit count advanced once and the fence went from 19 to 21. The processed and written values already matched 21 by the first sample after queue submission. Graphics counters stayed unchanged. See [the checkpoint data](../tools/round456-vulkan-checkpoints.csv). Checkpoint names identify the next operation except for the explicit return, verification and exit records.

The 4700S requested mask 0x033 in each array, with WGP 11 excluded. Stock Q3 readings before and after the test confirmed 500 MHz and nominal 0.900 V. One 128-iteration dispatch passed all 262,144 output comparisons, source and control checks, and 190 guard words. Workload Tctl peaked at 59 °C. The following 120 seconds of idle had stable counters and zero module references. No new GPU fault or storage error was detected.

Both successful eight-CU smoke tests from the prior boot opened and closed between adjacent samples about 200 ms apart. Their module reference counts were zero at both endpoints while their compute counts increased by one. This shows why the final sample of the failed attempt cannot locate the hang relative to submission. The new checkpoints change timing, and this boot started with a much shorter submission history. The hang remains unexplained. This one dispatch does not establish sustained stability.

## Round 457 — Last durable checkpoint was immediately before the 16-CU Vulkan submit

The host hung during the 500 MHz baseline. The sequence required a locked 500 MHz and nominal 0.850 V readback before launching Vulkan. The local target readback file did not survive. The planned 600 MHz step never ran.

The remote recorder kept 99 samples. The last acknowledged stage was vk-submit, after fence creation and upload. The program waits for this acknowledgement immediately before calling vkQueueSubmit. No submit-returned record arrived. The last sample showed CPU Tctl 56.125 °C, one driver reference, compute precommit count 2 and target, processed and written values all 21. No new fault appeared in that sample. This narrows the time window but cannot prove entry into the kernel, a voltage cause or a faulty CU.

After reboot both Btrfs mounts were writable, device error counters were zero and SMART counts were unchanged. Persistent crash storage was empty. Further 16-CU testing is suspended.

## Round 458 — Eight-CU Vulkan check at 500.00 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x18 and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 19 to 21. Sampled CPU Tctl peaked at 59.125 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 459 — Eight-CU Vulkan check at 600.00 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x14 and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 21 to 23. Sampled CPU Tctl peaked at 58.500 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 460 — Eight-CU Vulkan check at 666.67 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x12 and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 23 to 25. Sampled CPU Tctl peaked at 57.750 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 461 — Eight-CU Vulkan check at 750.00 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x10 and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 25 to 27. Sampled CPU Tctl peaked at 58.625 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 462 — Eight-CU Vulkan check at 857.14 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x0e and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 27 to 29. Sampled CPU Tctl peaked at 59.000 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 463 — Eight-CU Vulkan check at 1000.00 MHz and nominal 0.900 V

The 4700S requested compute mask 0x003 per array with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x0c and VID 0x68 before and after the single dispatch. All 262,144 output words, input data, controls and 190 guards passed. The compute fence progressed from 29 to 31. Sampled CPU Tctl peaked at 56.875 °C during the instrumented client run.

The board returned to 500 MHz and nominal 0.900 V. No new GPU fault or storage error was detected. Module references stayed at zero during 60 seconds of monitored idle. Remote checkpoints delay the client between Vulkan calls. This short compute check establishes neither sustained stability nor graphics correctness or VRM temperature.

## Round 464 — Hard hang on the timed eight-CU attempt at 1 GHz

The 20-second Vulkan compute run did not complete. The test requested eight CUs using mask 0x003 per array, excluded WGP 11 and reached the checkpoint requiring locked 1,000 MHz and nominal 0.900 V readback. The previous single dispatch used 128 loop iterations per output. This attempt used 512 and planned repeated dispatches. Both arithmetic depth and repetition changed.

The remote recorder retained 108 samples. At the first vk-submit checkpoint the compute count was 7 and the target was 31. At vk-submit-returned the count was 8 and the target, processed and written values were all 33. At the final vk-fence-returned checkpoint they still matched. CPU Tctl was 55.5 °C and the fan reported 2,960 RPM. The driver had one reference while the client was open. No monitored fault or storage error had been flagged.

The final checkpoint precedes the host copy and comparison. Later dispatches did not have blocking checkpoints, so the 200 ms sampling gap could also contain more work. Neither output verification nor a second dispatch was captured. The evidence cannot distinguish readback, later submissions or a power transient. The earlier single dispatch is insufficient evidence of gaming stability.

Testing stopped before the above-1-GHz point or vkQuake. The hard hang prevented a confirmed stock restore. After reboot both mounts were writable, Btrfs device counters were zero, SMART counts were unchanged and persistent crash storage was empty. No post-reboot clock reading was taken.

## Round 465 — Hard hang late in the 750 MHz eight-CU run

The 20-second check failed at 750 MHz and nominal 0.900 V, before the 857 MHz or game checks. The launcher required locked DID 0x10 and VID 0x68 before proceeding. The shader requested 0x003 per array with WGP 11 excluded and ran 512 iterations per output. See the [remote sample timeline](../tools/round465-750mhz.csv). The checkpoint column retains the last acknowledged stage while the timed loop runs.

Both initial copies and comparisons passed. The remote recorder kept another 18.616 seconds of telemetry from the second comparison checkpoint. The compute precommit count advanced from 3 to 1,107 over that interval, including 12 new submissions in the final 200 ms. Subtracting the earlier driver marker gives 1,106 test submissions overall. Since one dispatch must verify before the next, at least 1,105 passed host verification. The final observed target, processed and written fence values all matched at 2,231. No final comparison or clean exit was captured.

During that interval Tctl peaked at 56 °C and both VRAM and GTT usage remained constant at 2,269,184 and 11,845,632 bytes. The monitored fault and storage checks had no recorded errors. The crash occurred before the observed run could reach its normal timeout. At 1 GHz the last remote observation was the first fence return. Neither run establishes a single cause. The evidence leaves both power or clock instability and driver behavior under repeated submission open. CPU Tctl does not measure the graphics rail or VRM.

Testing stopped. The rebooted system had writable Btrfs mounts, zero device error counters, unchanged SMART counts and no persistent crash record. A matched 20-second run at 500 MHz has not been established. The prior 500 MHz checks were shorter.

## Round 466 — Matched 500 MHz control passed beyond the 750 MHz hang

The same eight-CU Vulkan executable, supervisor, RADV library and diagnostic kernel build used for round 465 passed at stock 500 MHz and nominal 0.900 V. Q3 was read-only. With two initial checkpointed dispatches and a 20.011 s timed loop, all 1,194 dispatches passed, covering 312,999,936 output words at 512 iterations each. The compute fence progressed from 19 to 2,407. Median and maximum host submit and wait times were 5.311 and 5.429 ms. Sampled CPU Tctl peaked at 58.625 °C. No new GPU or storage errors appeared, and module references stayed at zero during the 30 s idle check.

The driver records the precommit count before ring commit. Fence values and explicit host comparisons provide separate completion evidence. The 750 MHz attempt ended after 1,106 observed test precommits. This successful run weakens a deterministic count threshold hypothesis. Clock selection, clock transition history, timing and power transients are still confounded. The unsupported 0x21 query maps to AMDGPU_INFO_VIDEO_CAPS and also appears on passing graphics runs. Neither this query nor the available logs identify the cause of the hangs.

## Round 467 — Four-CU Vulkan compute at 500.00 MHz for 20 seconds

The 4700S requested one WGP in SA0 on each shader engine (compute register masks 0x3 and 0x3) with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x18 and VID 0x68 (nominal 0.900 V) before and after the run. Two initial dispatches included remote checkpoints for the first copy and comparison and the second fence. The timed interval then lasted 20.012 seconds with at most 60 dispatches per second and one outstanding fence at a time.

Including the two initial dispatches, all 949 dispatches passed. The host verified 248,774,656 outputs with 512 integer iterations each, along with inputs, controls and 190 guard words per dispatch. The compute fence progressed from 2407 to 4305. Median and maximum host submit and wait times were 10.433 and 10.563 ms. Sampled CPU Tctl peaked at 63.500 °C, with no VRM sensor available. The board returned to 500 MHz and nominal 0.900 V. No new GPU or storage errors were detected and references stayed at zero during 30 seconds of idle. This test does not establish long-term game stability.

## Round 468 — Four-CU Vulkan compute at 600.00 MHz for 20 seconds

The 4700S requested one WGP in SA0 on each shader engine (compute register masks 0x3 and 0x3) with WGP 11 excluded. Q3 readback confirmed locked PLL7 DID 0x14 and VID 0x68 (nominal 0.900 V) before and after the run. Two initial dispatches included remote checkpoints for the first copy and comparison and the second fence. The timed interval then lasted 20.009 seconds with at most 60 dispatches per second and one outstanding fence at a time.

Including the two initial dispatches, all 1,036 dispatches passed. The host verified 271,581,184 outputs with 512 integer iterations each, along with inputs, controls and 190 guard words per dispatch. The compute fence progressed from 4305 to 6377. Median and maximum host submit and wait times were 8.706 and 8.838 ms. Sampled CPU Tctl peaked at 58.500 °C, with no VRM sensor available. The board returned to 500 MHz and nominal 0.900 V. No new GPU or storage errors were detected and references stayed at zero during 30 seconds of idle. This test does not establish long-term game stability.

## Round 469 — Four-CU hang after the 666.67 MHz checkpoint

The four-CU 600 MHz test passed 1,036 dispatches and its 30-second idle check at stock. On the next attempt the launcher reached the checkpoint requiring locked PLL7 DID 0x12 and VID 0x68 (666.67 MHz, nominal 0.900 V). Both initial comparisons passed. The remote timeline continued for 2.002 seconds after the second comparison, then ended without a normal exit. The compute precommit count rose from 3,180 to 3,287 across the attempt. At least 106 dispatches passed host comparison because the next submission required that check. The last sample recorded fence target, processed and written values of 6,591, Tctl 54.5 °C and unchanged memory use.

The [same-boot fence comparison](../tools/round469-fence-comparison.csv) shows a one-count difference between target and both completion counters in 46 of 101 timed-loop samples at 600 MHz and 4 of 11 at 666.67 MHz. This is consistent with the driver counting a submission before ring commit and sampling completion separately. There was no growing backlog. No recorded GPU fault, watchdog report, storage error or persistent crash record established the cause. The last 200 ms sampling gap cannot exclude a sudden driver or hardware failure.

The 600 and 666.67 MHz runs used the same driver, mask, voltage and workload. Frequency, clock transitions and prior activity differed. A timing-dependent driver issue remains plausible alongside clock and power instability. No rail current, voltage transient or VRM temperature was measured. Testing stopped before the next step. Post-reboot Btrfs error counters were zero and SMART counts were unchanged.

## Round 470 — Driver audit of the hang reporting path

The tested amdgpu module matched the round 408 SHA-256 manifest. The installed DRM scheduler module matched the loaded scheduler build ID. In gfx_v10_0.c, gfx10_sched119 initializes the compute scheduler with one credit and MAX_SCHEDULE_TIMEOUT for the probe. compute122_native_prepare reuses that scheduler for userspace and sets the same timeout for graphics. Both settings were confirmed in the compiled module. In this kernel's drm_sched_run_job_work the MAX_SCHEDULE_TIMEOUT branch skips the delayed timeout work. A silent scheduler log cannot rule out a GPU stall.

Normal device initialization returns early at amdgpu_device.c:5011 on the diagnostic binding. The custom path acquires completion interrupts and allocates separate VM invalidation engines. The boot log confirms the initial interrupt test, engine IDs 0 and 1, and both native markers. The normal gmc_v10_0_late_init acquisition of the VM fault interrupt is outside this early path. The current telemetry does not establish which fault masks are effective. Previously delivered faults show that some reporting works.

The observed progress hook in amdgpu_fence.c runs after last_seq changes and before individual dma_fence_signal calls. Matching target, processed and written fields alone cannot confirm a userspace wakeup. The five-second native212 stalled-wait check only applies to capped WAIT_CS requests. It is not a universal watchdog for Vulkan's 500 ms fence waits. The retained journals for the last five hang boots contained no fence fallback expiry or scheduler timeout. Logs stopped short of the final remote samples.

These are gaps in what can be observed. They do not prove the driver caused a system hang. No module was loaded, no clocks were changed and no new hardware tests were run for this audit.

## Round 471 — Offline driver diagnostics and log replay

Built a separate diagnostic module for kernel 6.19.10 with build ID 0bb93d7c484f6801989f45fa4aab5fcbfe013679. The original driver manifest still verifies. The compiler minor version differs from the kernel build and BTF generation was skipped because vmlinux was unavailable. The new module was neither installed nor loaded. [The patch and decoder](../tools/events471/README.md) distinguish host commit returns, completion interrupts, fallback callbacks, fence signals and signal errors. Queue publication also records the scheduler timeout mode and the driver's completion and VM fault interrupt references.

The previous remote filter matched “timed out” but could miss “ring … timeout” and fence fallback warnings. Both updated filters passed synthetic checks and replay of 1,186 retained kernel messages following native queue startup across five prior boots. No matching fault was found there. Some boots retained only a few messages after startup, so the replay cannot exclude a late error. The new recorder targets 25 ms during Vulkan work. This rate and the diagnostic counters still need hardware validation.

The compute client requests coherent host-visible memory, issues a shader-write to host-read barrier and waits for the fence before checking results. Its 4,096 groups of 64 lanes cover the 262,144 outputs. The reviewed clock helper uses Q3 and the CLKB0 target at fixed nominal 0.900 V. Its checks bracket the workload and cannot detect a voltage transient during execution. Neither a driver race nor a hardware cause is confirmed. No new GPU workload was launched.

## Round 472 — Native queue markers at stock

Loaded the passive counter build 0bb93d7c484f6801989f45fa4aab5fcbfe013679 for this boot. Both queues reported flags 7 (ready, scheduler timeout disabled, completion IRQ reference held). Neither had the tracked VM fault IRQ reference. This does not establish hardware mask state or prove a missed fault.

Each isolated native marker added one tracked commit, two EOP handler entries and two successful fence signals on its own queue. No timer fallback or signal error was counted. Both marker and guard checks passed, invalidation engines were distinct, and module references returned to zero through the idle check. This validates the counters on short successful jobs only.

## Round 473 — Stock four-CU Vulkan compute with passive completion counters

The four-CU mask was requested on the WGP 11 exclusion profile. Actual occupancy was not independently measured. Before and after readbacks showed locked DID 0x18 on a 3000 MHz PLL7 (500 MHz nominal), VID 0x68 (0.900 V nominal). No clock or voltage change.

- Two checkpointed dispatches followed by 946 timed dispatches over 20.013 s. All 948 passed, including guards, across 248,512,512 output values. Median submit/wait 10.425 ms, maximum 10.567 ms. The previous stock run measured 10.433 ms median.
- Compute deltas were 948 commits, 1,896 EOP handler entries and 1,896 successful fence signals. Zero fallback timer entries or signal errors. Graphics counters stayed fixed. Final compute target, processed and written sequences all reached 1915.
- Peak Tctl during workload monitoring was 64.5 C. The wider launch through exit window reached 69.75 C. Neither measures the GPU power stage.
- See tools/round473-events.csv for asynchronous cumulative counters. The timed phase had 800 samples, median spacing 25 ms and maximum 26 ms. Equal aggregate counts do not associate individual interrupts with specific fences.
- The 30 s idle check passed. References returned to zero, memory use returned to baseline, both filesystems remained writable, and checks showed zero Btrfs device errors and no logged GPU or storage faults.

No hang reproduced here. A clean serialized compute run cannot clear the graphics path, prove fault delivery, or distinguish power loss from a higher-clock driver stall. Scheduler timeout and VM fault reporting remain open diagnostic issues.

## Round 474 — Native fence recheck and VM fault mask verification

The fallback callback runs after half a second. When it fires before writeback, timer_delete in amdgpu_fence_process can return false because the timer is already executing. The original callback then exits without ensuring another check. A later lost end-of-pipe interrupt could leave a pending fence unobserved on this binding. No captured hang proves that sequence occurred.

The candidate patch against round 471 rechecks outstanding native fences using the existing timer. Five seconds with no observed progress after the first pending sample, plus matching unchanged writeback, latches the existing submission block. It does not fake completion, reset hardware or turn on the normal DRM reset worker. It also acquires the standard GMC fault interrupt reference before queue publication and checks GFXHUB context masks for VMIDs 1 through 3. This does not test actual fault delivery.

Built module ID 5958b03ae3acd4d7642c2be9d6ab5df037e9a08e. The extracted C routines passed simulated early timer, late writeback, progress, stall, inactive binding, mask failure and IRQ reference tests. The test expects build-dir.txt pointing at a patched build root containing amd/amdgpu. Fresh-boot hardware validation is pending. No new stability claim.

## Round 475 — Patched driver boot and physical context readback

Loaded round 474 build 5958b03ae3acd4d7642c2be9d6ab5df037e9a08e at stock. GFXHUB VMID 1–3 fault interrupt mask readback passed. Both queue flags changed from 7 to 15, confirming the additional fault source reference. The normal DRM reset timeout remains disabled. No deliberate VM fault was injected. Placement verification passed on 19 WGPs with WGP 11 excluded. The isolated compute and graphics markers each passed with 1,023 guards, two EOP entries, two successful signals, zero fallback and no signal errors. References stayed at zero over 30 s idle.

The temporary read-only diode475 module uses the kernel amd_smn_read API for four blocks of eight sensor words. With the proposed bits 23:12 divided by eight minus 49 C, an idle sample ranged from 48.75 to 52.25 C. The sensor identities and absolute offset are provisional. These readings cannot establish VRM temperature.

## Round 476 — Five minutes of verified Vulkan compute on the patched driver

The round 474 module passed a timed 300.007639 s on the physical 1002:13fd device with the four-CU compute mask (0x003 per engine, WGP 11 excluded by the underlying profile). This checks programmed masks, without independently counting per-wave occupancy. Readbacks before and after the run showed PLL7 3000 MHz, locked DID 0x18 and VID 0x68 (500 MHz, nominal 0.900 V). No clock or voltage writes.

- Two checkpointed dispatches plus 14,185 timed dispatches passed. All 3,719,036,928 output values, inputs and guards checked. Each output used 512 iterations. One job at a time, capped at 60 submissions/s, with full host verification between jobs. Submit and wait occupied about 49.3% of elapsed time. This is not a GPU utilization measurement.
- Timed host submit and wait median 10.436 ms, p99 10.464 ms, maximum 10.593 ms. Compute deltas including checkpoints were 14,187 commits, 28,374 EOP handler entries and 28,374 successful signals. No fallback, signal error, reported GPU fault, timeout or storage error. Final target, processed and written all reached 28,393. Graphics counters stayed fixed during compute.
- Peak Tctl 67.0 C, minimum fan speed 2,973 RPM. Across 1,186 timed samples of 32 die sensors, SE0 peaked at 54.75 C and SE1 at 54.25 C. The final-minute mean of each sample's hottest sensor was 53.69 C. The board owner reports a factory offset of −49 C. The trace uses bits 23:12 times 0.125 minus 49, without independent fuse verification. No GPU VRM temperature measurement.
- The privilege timestamp expired after successful workload exit. Only the readback and idle checks were resumed. Memory returned to baseline, references returned to zero, and 30 s idle passed. The remote witness matched all 13,476 local monitor records after removing receipt times. See tools/round476-timed.csv and tools/round476-diodes.csv. Their time origin is the second checkpoint acknowledgement, slightly before timed dispatches begin.

This validates the stock compute configuration and earlier native graphics smoke check. No real stall or VM fault was injected. The timer recheck was tested with simulated failures. The historical higher-clock hangs and sustained 3D stability remain unproven.

## Round 477 — Uncapped vkQuake check at 320×240

The patched module ran vkQuake E1M1 in Xvfb on the 0x003 graphics mask (eight eligible CUs across four arrays, WGP 11 excluded). Stock clock and VID before and after. Removed host_maxfps and the supervisor pacing delay, with VSync off and render scale 1 verified at presentation. The scene includes a brief forward movement and camera rotation. The supervisor still checks every submission synchronously.

3,536 presentations over 5.050 s gave 699.95 FPS across 3,535 intervals. The median was 1.382 ms and p99 was 2.166 ms. All 3,554 submissions completed with 7,108 successful signals and zero fallbacks or signal errors. Peak Tctl 66.75 C, peak GPU diode 53.25 C. The 30 s idle check passed. This measures application presentations without pixel capture, not monitor refresh or a full playthrough. See tools/round477-320.csv.

## Round 478 — Uncapped 720p failed on the patched driver at stock

**Hard hang reported. The five-minute graphics test failed.** Testing stopped and the machine subsequently booted again. The earlier five-minute compute pass does not establish 3D stability.

vkQuake E1M1 was rotating the camera under Xvfb at 1280×720, VSync off, no FPS pacing, one checked submission in flight. PS, HS and NGG requested mask 0x003 across four arrays (eight eligible CUs), with WGP 11 statically excluded. Pre-run readbacks showed 500 MHz locked and nominal 0.900 V. No post-hang readback was possible.

- The remote recorder preserved 4,205 samples during the graphics phase. The last was 102.291 s after first presentation. Local presentation records covered only 65.545 s (8,785 presentations, 134.01 FPS over that partial interval).
- The graphics commit count advanced by 14,112. The final target was 35,334, processed and written both 35,333, up from 35,326 just 25 ms earlier. A one-fence gap occurred in 2,728 samples, so this endpoint alone is not evidence of a stuck fence. No fallback, signal error, submission block, or GPU or storage fault was recorded before telemetry stopped. The previous kernel journal ended 37.286 s before the remote trace. Persistent crash storage was empty.
- Tctl peaked at 67.5 C and was 54.375 C in the last remote sample. Preserved local die readings peaked at 54.25 C and ended 11.20 s before the remote log. VRM temperature and rail current were unavailable. Sampled VRAM peaked at 2.18 MiB, GTT at 148.33 MiB.
- After reboot both mounts were writable, five Btrfs error counters were zero and tracked SMART counts were unchanged. No workload was retried. See tools/round478-720p-interrupted.csv for cumulative counters.

A higher clock is not required for this failure. The evidence cannot distinguish driver, hardware, or power causes. The patch addresses two specific fault-handling gaps and has not resolved sustained graphics hangs.

## Round 479 — Driver audit after the interrupted 720p run

Sustained graphics remains unresolved. Round 476 covered compute only. No GPU work was restarted.

The offline check in tools/round479-progress.py excludes startup before first presentation. Across all 4,060 consecutive intervals of 25–26 ms, commits advanced by 2–6 and processed fences, writeback and successful signals each advanced by 5–11 per interval. Progress continued through sequence 32,768. A one-fence gap appeared in 2,727 of 4,061 samples. No recorded interval shows a stopped graphics queue. Telemetry ends abruptly, leaving the final unobserved interval unresolved.

The tested amdgpu_ids.c forces a VM flush on eligible native jobs. All 140 surviving rate-limited VM records already requested a flush before the override. amdgpu_vm.c emits a VM fence before the main submission fence. In amdgpu_ib.c, native235_reload additionally treats a tagged preamble and ordinary IB pair as a context switch on same-context reuse. All 140 surviving reload messages identify VMID 1. The switch flag affects CONTEXT_CONTROL state loads in gfx_v10_0.c. Simply turning off this override would still leave pipeline synchronization requested by the VM flush. Counts from the rate-limited journal cannot describe the final missing 37 seconds.

No evidence establishes which component stopped first. The stock graphics hang remains a failure of the tested configuration. A controlled comparison would need to isolate the same-context reload from VM synchronization while preserving the original fault checks.

## Round 480 — GPU thermal and CPU/GFX current readers with an idle reference

[Telemetry source, usage and calibration notes](../tools/4700s-telemetry/README.md) include all 32 GPU diodes, both SVI2 feedback words, raw current codes, separate commanded GPU VID, clock status and a same-rail comparison tool. The fixed-address module uses the kernel SMN read API. The remote monitor now includes these samples.

The 95 idle records matched the remote copy. Over 18.89 seconds GFX IDD ranged from 70 to 71 with median 70. Reported GFX voltage was 0.925 V with nominal 0.900 V commanded. CPU IDD ranged from 3 to 36 with median 4. The maximum die sensor reading was 52.25 C. The GPU was not stressed. No independent current calibration is available, so measured amps, watts and VRM headroom remain unknown. The earlier failed graphics test predates current sampling.

## Round 481 — Isolate a forced same-context load

Built candidate 23813cb842d277e1763b59d17dd8f790ee101743 against round 474. The opt-in prime_reuse481 flag preserves the explicit preamble, VM flush, pipeline sync and normal first-use and context-switch handling. For an eligible repeated native graphics job on VMID 1 with no preemption, it removes the forced switch flag only from the CONTEXT_CONTROL emission. A read-only count tracks commits taking this path.

An offline C test of the extracted predicate, call and GFX10 packet emitter passed 1,024 flag combinations and a null-job case. The selected case emitted control word 0x80000000 instead of 0x91018003. The test expects build-dir.txt pointing at a patched build root containing amd/amdgpu. Packet selection is verified offline. This is an experiment, with no stability result yet.

## Round 482 — Same-context reuse passes twelve captured frames

With round 481 enabled, the isolated native graphics and compute markers passed and neither incremented the reuse counter. The subsequent 320×240 vkQuake check used graphics mask 0x003 across four arrays, WGP 11 excluded, 500 MHz and nominal 0.900 V. The first graphics submission kept normal handling. The counter reached 22 across 23 submissions, with 46 successful fence signals and zero fallbacks or signal errors. All twelve captured frames matched saved reference hashes exactly. The 30 s idle check passed.

The sampled GPU current code was 69–72 with median 70 and feedback 0.925 V, versus 70–71 at idle. Peak sensor temperature was 53 C. The check used 200 ms submission spacing and can miss brief peaks. This verifies short-path correctness only. See tools/round482-pixels.csv.

## Round 483 — Short uncapped graphics and rail comparison

Stock round 481, eight eligible graphics CUs, 60 FPS pacing removed, immediate presentation, rotating E1M1 camera with one checked submission in flight. The 320×240 and 1280×720 checks ran for about five seconds each. Both passed 30 s idle and post-run checks. The reuse counter increased by 3,558 of 3,559 submissions at 320×240 and 703 of 704 at 720p. No fallback or signal error was observed.

| Size | FPS | 1% low FPS | Median / peak GPU IDD | Median / peak relative proxy | Hottest diode |
| --- | ---: | ---: | ---: | ---: | ---: |
| 320×240 | 700.92 | 430.52 | 71 / 82 | 1.014 / 1.171 | 53.25 C |
| 1280×720 | 133.07 | 99.42 | 78 / 88 | 1.114 / 1.257 | 52.75 C |

Current comparisons and diode peaks use 201 samples between first and last presentation per run. The reference is GPU IDD 70 at 0.925 V feedback. Ratios assume proportional current. No amps or MOSFET temperature calibration is available. The 1% low is 1000 divided by the mean of the slowest 1% of intervals in milliseconds. The tools/round483-rails files also include setup and cleanup.

## Round 484 — 30 seconds of uncapped 720p on the reuse candidate

Same stock eight-CU graphics mask and camera rotation. The 30.052 s run presented 4,041 frames at 134.43 FPS, with a 100.40 FPS 1% low and 12.247 ms worst frame interval. Of 4,164 submissions, 4,163 used the new branch. All 8,328 fence signals succeeded. No fallback, GPU or storage issue surfaced and the idle check passed. The monitor recorded 1,194 samples between presentations with GFX IDD median 78, peak 89 and a relative voltage × IDD proxy of 1.114 median and 1.271 peak. The hottest GPU sample reached 53.5 C. This duration is shorter than the previous hang window.

## Round 485 — Same-context reuse did not prevent the uncapped 720p hang

**Failed.** The board hung again during the five-minute attempt. GPU work stopped. The same vkQuake executable as round 478 used the rotating E1M1 scene, immediate presentation, no FPS pacing, eight eligible graphics CUs and WGP 11 excluded. The candidate kept the preamble, VM flush and pipeline sync. Of 12,883 new graphics commits, 12,882 took the alternate context-control path. This change alone is insufficient.

| Observation | Round 478 | Round 485 |
| --- | ---: | ---: |
| Last remote sample after first presentation | 102.291 s | 92.973 s |
| Graphics commits in the run | 14,112 | 12,883 |
| Last target / processed | 35,334 / 35,333 | 42,668 / 42,667 |
| Last remote sample since boot | 1,398.219 s | 1,409.912 s |
| Seconds since native queue initialization | 934.106 | 446.438 |

The last remote sample is a lower bound on observed runtime. Local presentation records covered only 61.424 s, averaging 134.18 FPS. The kernel journal ended 48.379 s before the remote trace. No GPU fault, timer fallback, signal error or storage warning was captured. The sole interval without new commits or signals at 61.44 s had no pending fence and progress resumed. Successful signals advanced by seven in the final 25 ms. A one-fence gap appeared in 2,464 of the 3,694 post-presentation samples.

GPU IDD median 79, peak 89, final 79 against an idle median of 70. Reported GPU voltage ranged from 0.91875 to 0.93125 V. Median and peak feedback voltage × IDD were 1.129 and 1.280 times the idle reference. All 40 final-second samples reported 0.925 V, with current codes 70–87 and maximum GPU diode 54 C. Full observed GPU peak 54.75 C, Tctl 64.5 C. Locked DID 24 and commanded VID 104 were unchanged. Sampled peaks were 2.18 MiB VRAM and 148.28 MiB GTT.

No sustained rail collapse was observed. Sampling cannot exclude fast transients, and IDD does not establish amps or VRM temperature. The two endpoints occurred close in boot time but at different fence counts and driver ages. Two runs do not establish a periodic cause. Post-reboot Btrfs counters were zero, mounts writable, SMART counts unchanged and pstore empty. No retry. See tools/round485-interrupted.csv for the remote trace.

## Round 486 — Graphics placement shared by the two interrupted runs

The retained vkQuake command logs from rounds 478 and 485 agree. Each has PS 0x003f0003, HS 0x0003003f and 24 NGG entries with CU mask 0x003 and zero late allocation. Compute static thread management words at 0xb858 and 0xb85c were each 3. These are command-stream fields. They do not measure wave occupancy.

The graphics group included WGPs 0, 5, 10 and 15. WGP 10 shares SE1/SA0 with disabled WGP 11. Logical numbering does not establish physical adjacency or a second defect. The next controlled comparison selects graphics slot 3 (0x0c0, WGPs 3, 8, 13 and 18) on the same round 481 driver. Compute fields stay fixed. A group comparison cannot isolate an individual WGP.

## Round 488 — Slot 3 also hung during uncapped 320×240

Stock 500 MHz, nominal 0.900 V, static WGP 11 exclusion, round 481 driver. Placement, 1,920 sums and guards passed across 19 WGPs. The paced control matched all twelve frames exactly, with PS 0x003f00c0, HS 0x00c0003f and 24 NGG entries at 0x0c0. The uncapped supervisor required the same PS and HS fields before submission and checked NGG entries as emitted. The local uncapped command log did not survive. This verifies requested placement only.

The remote recorder retained 1,941 consecutive samples through the interruption. The last sample was 4.124 seconds after the first observed context reuse in the 320×240 phase. During that phase graphics advanced by 2,732 commits and 5,464 successful signals. The last target, processed and writeback values were all 5,512. There were 19 more commits in the final 25 ms. No fallback or signal error was observed. No reliable FPS survived. The 720p stage was never reached.

After reuse began, GPU IDD median/peak was 73/83 against the reference idle median of 70. Peak voltage × IDD was 1.178 times the idle reference. CPU IDD median/peak was 28/37. Tctl peaked at 57.625 °C and GPU diodes at 52.75 °C in this interval. See tools/round488-interrupted.csv including launch. These readings cannot establish absolute current, transient behavior or VRM temperature.

Changing graphics eligibility from WGPs 0/5/10/15 to 3/8/13/18 did not prevent a hang. This weakens a graphics-only WGP 10 explanation. The compute fields and shared hardware and software paths remain relevant. No definitive cause. After reboot both mounts were writable, Btrfs counters zero, tracked SMART counts unchanged and pstore empty. No further GPU runs.

## Round 489 — Keep two graphics fence writes and request one completion interrupt

The round 487 paced control recorded 23 commits, 46 EOP handler entries and 46 successful signals. The VM flush and final job each request an interrupt before the same ring commit. Neither the last sample with zero pending fences nor earlier samples with one pending fence prove an interrupt failure.

The opt-in prime_batch489 patch against round 481 keeps the VM writeback and all cache operations. It omits the intermediate interrupt only for a synchronized, otherwise drained native graphics ring with VMID 1, an explicit preamble and normal second IB, no gang, no cleaner and no PASID remap. The final job fence still interrupts. Compute and ordinary submissions keep their original path. This can delay VM fence notification until job completion. The existing timer and VM fault handling remain in place.

The offline test in tools/round489 requires build-dir.txt pointing at a patched build root containing amd/amdgpu. It compiles the selector, emission wrappers and fence processing routine with mocked hardware, pointer operations and PM. It passed 100,000 simulated job interrupts, 200,000 ordered signals and 200,000 matching PM releases, including 32-bit wrap, split writebacks and duplicate observations. It does not simulate concurrent IRQs or prove hardware reliability.

Built module ID 2c3ba168b997d2290c464273f539638ad1a059a1. Hardware validation pending.

## Round 490 — Hardware confirms one EOP handler entry per graphics job in the paced control

Stock 500 MHz, commanded 0.900 V, WGP 11 excluded. Both marker jobs and the 19-WGP placement and guard check passed. The same 0x0c0 graphics mask produced 12 exact frames. With prime_batch489 enabled, 23 graphics commits produced 23 EOP handler entries, down from 46 in round 487. All 46 signals completed, with zero timer fallbacks or signal errors. Graphics target, processed and written reached 48. References returned to zero through 30 seconds idle. No new GPU or storage errors were logged.

The paced phase peaked at Tctl 65 °C and GPU hotspot 52.25 °C. GPU IDD median/peak 72/73 and CPU IDD 4/43. Peak GPU feedback voltage × IDD was 1.043 times the reference idle level. See tools/round490-paced.csv. Interrupt reduction is verified for this control. Sustained stability remains open.

## Round 491 — Short uncapped graphics with one EOP per job

Both five-second E1M1 runs on the round 489 candidate passed with the 0x0c0 graphics mask, WGP 11 excluded, 500 MHz and nominal 0.900 V. The first completed the stage interrupted in round 488. These are offscreen Xvfb presentation intervals with the diagnostic submission handshake.

| Size | Frames | FPS | Min / median / p99 / max ms | Commits / EOP / signals | GPU IDD median / peak | CPU IDD median / peak | Peak hotspot / Tctl °C |
|---|---:|---:|---|---|---|---|---|
| 320×240 | 3476 | 687.94 | 1.056 / 1.399 / 2.184 / 3.191 | 3494 / 3494 / 6988 | 73 / 83 | 29 / 40 | 52.50 / 56.625 |
| 1280×720 | 672 | 132.77 | 5.806 / 7.628 / 9.546 / 9.955 | 702 / 702 / 1404 | 80 / 90 | 16 / 43 | 52.25 / 66.750 |

Rail and temperature columns cover first through last presentation. Peak GPU voltage × IDD relative to reference idle reached 1.186 and 1.286 respectively. The two round491 CSVs include startup and teardown. No fallback, failed signal, logged GPU fault or storage warning. Both 30-second idle checks passed with zero references. Longer tests remain necessary.

## Round 492 — 30 seconds of uncapped 720p on the IRQ candidate

At 500 MHz, nominal 0.900 V and graphics mask 0x0c0, moving E1M1 completed 4,048 frames in 30.052 s (134.67 FPS, slowest 1% mean interval equivalent to 102.55 FPS). Min / median / p99 / max intervals were 5.702 / 7.620 / 9.452 / 12.500 ms. There were 4,172 commits, 4,172 EOP entries, 8,344 successful signals and zero fallbacks or failed signals. No logged GPU fault or storage error. The 30-second idle check passed at zero references.

Across presentation, GPU IDD median/peak 80/90 and CPU IDD 17/38. GPU proxy peaked at 1.286 times reference idle. Including launch and teardown, Tctl peaked at 67.25 °C and GPU hotspot at 52.75 °C. See tools/round492-mid.csv. This remains shorter than the previous 720p failures.
