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
