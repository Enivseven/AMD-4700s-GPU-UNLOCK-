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

The proposed interface accepts two fixed arrays of 512 unsigned 32-bit integers. It uses a fixed shader, checks the GPU output, and exposes no arbitrary command submission or buffer mappings. Testing the corrected open path and verifying results against hardware fences are still pending. Mesa, ROCm, OpenCL and graphics support remain unverified.
