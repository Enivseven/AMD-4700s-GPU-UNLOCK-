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

The Round 141 candidate moves the entry points to 256-byte slots 0, 1, 2, 3, 9, 10, 11 and 12. Slots 4 through 8 remain dedicated to diagnostics. The final three slots provide padding. Output permissions remain unchanged. Hardware verification is pending. Avoid the maximum operation on the Round 140 build.

The [updated Python client](../tools/cyan_compute.py) retains the original addition ioctl and checks the driver minor version before requesting other operations. The new interface selects fixed shaders. It does not expose arbitrary GPU programs.
