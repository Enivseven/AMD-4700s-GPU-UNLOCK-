# Hypothetical GPU performance ceilings

## Method

`python3 scripts/estimate-gfx10-fp32.py` computes a simple FP32 FMA peak as:

`CU count × 64 lanes/CU × 2 FLOPs/FMA × clock`

AMD's RX 6600 RDNA 2 specification lists 28 CUs and 1,792 stream processors (64 per CU). The 2.23 GHz column uses Sony's published PS5 maximum GPU frequency as a *related-platform ceiling*, not a 4700S frequency specification or measurement. The 36-CU reference reproduces 10.28 TFLOP/s, consistent with Sony's rounded 10.3 TFLOP/s. All rows remain theoretical peak calculations.

| Active CUs (hypothesis) | 1.00 GHz | 1.50 GHz | 2.23 GHz reference ceiling |
|---:|---:|---:|---:|
| 2 | 0.256 TFLOP/s | 0.384 TFLOP/s | 0.571 TFLOP/s |
| 4 | 0.512 TFLOP/s | 0.768 TFLOP/s | 1.142 TFLOP/s |
| 8 | 1.024 TFLOP/s | 1.536 TFLOP/s | 2.284 TFLOP/s |
| 16 | 2.048 TFLOP/s | 3.072 TFLOP/s | 4.567 TFLOP/s |
| 24 | 3.072 TFLOP/s | 4.608 TFLOP/s | 6.851 TFLOP/s |
| 36 | 4.608 TFLOP/s | 6.912 TFLOP/s | 10.276 TFLOP/s |
| 40 | 5.120 TFLOP/s | 7.680 TFLOP/s | 11.418 TFLOP/s |

**CU-count interpretation:** Hardwareluxx reports a nominal 36-CU Ariel/4700S configuration, consistent with Sony's PS5 enabled-GPU specification, and the experimental 4700S later exposed PCI function 1002:13fd. Its healthy CU count remains unmeasured. Use 36 as a reported nominal design ceiling for arithmetic scenarios, not as proven active/functional silicon in a given 4700S. The BC-250 PSP IP-discovery topology encodes 40 CU positions and community unlock work claims up to 40 on that board; this is a separate platform and not proof of 40 CUs in the 4700S. Keep 36 and 40 as distinct comparison cases.

## Dedicated-GPU reference points

AMD lists RX 6400 at 3.57 TFLOP/s FP32 peak (12 CUs, boost up to 2.321 GHz) and RX 6600 at 8.93 TFLOP/s (28 CUs, boost up to 2.491 GHz). Under the optimistic 2.23 GHz assumption, 16 recovered Cyan CUs calculate above the RX 6400's published peak, 24 below the RX 6600's, and 36 above it. At 1.0 GHz, even 24 CUs calculate to 3.07 TFLOP/s, below the RX 6400 published peak. These are not performance equivalences: the cards have different architectures, memory systems, power limits, driver behavior and workload utilization. They are useful scale references only.

## Memory and LLM implications

A review of one 16 GB 4700S sample reports a 256-bit GDDR6 interface at 14 Gb/s per pin, which calculates to 448 GB/s raw peak (`256 × 14 / 8`). Another review describes eight 2 GB Hynix packages and also identifies a 256-bit bus; a different teardown describes six packages, so package-count reporting is inconsistent and should not be generalized to every board. Reviewers measured roughly 90–93 GB/s in CPU memory copy tests. That is real CPU-side throughput, not GPU bandwidth; the difference from the 448 GB/s pin-rate calculation also reflects that these figures measure different paths and workloads. No 4700S GPU-visible bandwidth or capacity has been demonstrated, because no 4700S GPU has been brought up here. The retail kit has both 8 GB and 16 GB variants, but a matching 8 GB physical sample was not verified, so do not assume its topology from the 16 GB teardown. BC-250 Linux runtime exposes a large GTT model but only 512 MiB of visible VRAM window; RADV reports heaps totaling about 14.91 GiB. No GPU bandwidth benchmark or shader dispatch was run on the reference host.

For local LLM inference, the most important early gate is not peak FP32 math: a functioning command processor, Vulkan compute path, GPU-visible memory and enough resident capacity for model weights/KV cache are required. This analysis assumes only scalar/vector FP32 FMA throughput and makes no matrix-accelerator throughput claim; quantized inference speed cannot be derived from these FP32 ceilings. Any useful LLM-rate estimate requires a real dispatch benchmark and a verified memory path. In particular, do not interpret 2-CU theoretical TFLOPs as evidence that the 4700S can boot with one WGP or sustain inference.

## Measured BC-250 compute reference (separate configuration)

A public community investigation now provides one-board compute and llama.cpp measurements for a BC-250 with 40 CUs enabled, a 1500 MHz clock cap, and a heavily patched kernel/software stack. At empty context it reports, for example, 8B Q8_0 at 394.7 prefill / 39.0 decode tokens/s in Vulkan and 409.4 / 38.5 in ROCm; a 14B Q4_K_M model at 199.8 / 35.1 Vulkan. These are measured community results, not this project's measurements. The tested board differs from our live BC-250, which reported 24 CUs. Its `gfx1013` software target is also present on the PS5 Oberon GPU, which Sony describes as RDNA 2-based; do not treat GFX10.1/`gfx1013` nomenclature as proof it is architecturally unrelated to the PS5-derived 4700S. Still, do not scale BC-250 results by CU ratio or use them to predict a 2–16-CU 4700S. Full results, setup, sample count and caveats: `logs/bc250-public-compute-benchmark.md`; pinned source snapshot: `sources/bc250-rocm-research/`.

## PS5 Oberon compute reference (separate hardware and software stack)

A separate owner-published PS5 project, pinned at `sources/ps5-rocm-reference/`, provides logged HIP/ROCm compute on an Oberon PS5 unit. Its test log identifies target `gfx1013`, reports five exact 1M-element vector-add runs and five SGEMM results with maximum absolute error `2.15e-6`. Its capability log reports 5.24 TFLOP/s FP32, 5.06 FP16 and 4.37 BF16, and 11 GiB of tensor allocation. These are the source author's measured results on a PS5 with a PS5-specific patched kernel, BC-250 TLB/runlist patches and custom ROCm/rocBLAS packages; this project did not reproduce them. The phase-4 log reports 18 HIP multiprocessors, while the repository states that these correspond to 36 CUs on the nominal 36-CU PS5. The owner log thus supports working compute on the Oberon/GFX10.1 software family, not 36 healthy active CUs as an independently verified count, and it says nothing about 4700S GPU health. It is not a Vulkan or LLM benchmark, nor a per-CU scaling point. Full evidence grades and setup: `logs/ps5-oberon-gfx-compute-evidence-2026-11-27.md`.

## Scope limitations

- Assumes all counted CUs are healthy and can run at the selected clock.
- Counts fused multiply-add as two operations, a conventional peak-throughput convention.
- Does not model occupancy, shader issue utilization, instruction mix, cache, memory bandwidth, synchronization, power, thermals or driver overhead.
- No recovered-GPU or 4700S compute/bandwidth/LLM benchmark was made. The live 24-CU BC-250 was inspected read-only and not benchmarked by this project; separately cited public 40-CU BC-250 results are discussed above.
- `--clocks-mhz` and `--cus` arguments let researchers replace the assumptions as measurements become available.

## Sources

- Sony PS5 specifications: <https://blog.playstation.com/2020/11/09/ps5-the-ultimate-faq/comment-page-2/> (GPU up to 2.23 GHz / 10.3 TFLOP/s; 16 GB GDDR6, 448 GB/s).
- Hardwareluxx's [4700S product-details report](https://www.hardwareluxx.de/index.php/news/hardware/prozessoren/56546-weitere-details-das-4700s-desktop-kit-wird-ein-echtes-produkt-update.html) (2021-07-02) identifies a 36-CU Ariel configuration, while explicitly leaving the integrated GPU's actual functional state uncertain. This is secondary reporting, not die-level verification.
- AMD RX 6400 specifications: <https://www.amd.com/en/products/graphics/desktops/radeon/6000-series/amd-radeon-rx-6400.html>.
- AMD RX 6600 specifications: <https://www.amd.com/en/products/graphics/desktops/radeon/6000-series/amd-radeon-rx-6600.html> (RDNA 2, 28 CUs and 1,792 stream processors).
- Local BC-250 topology/runtime evidence: `logs/hw-ip-config-analysis.md`, `logs/live-bc250-2026-11-27/README.md` and refreshed capture `logs/live-bc250-2026-11-27-refresh/README.md`.
- 4700S 16 GB sample memory evidence: [Tom's Hardware test setup](https://www.tomshardware.com/reviews/amd-4700s-desktop-kit-review-ps5-cpu/3), [Golem.de review](https://www.golem.de/news/4700s-desktop-kit-im-test-amds-playstation-5-platine-ist-eine-vertane-chance-2110-160353.html), and [Hardwareluxx report](https://www.hardwareluxx.ru/news/hardware/komplettsysteme/52012-amd-ryzen-4700s-desktop-kit-postupil-in-die-redaktion.html). The cited 448 GB/s is a calculation from reported interface rate/width; CPU-copy measurements are not GPU throughput.

## 2026-11-28 Romanian asking-price context

A brief OLX snapshot found RX 580 8GB offers around 300–400 RON and RX 6600 offers around 850–950 RON. This makes a tested RX 580 a relevant same-budget compute baseline for the user's approximately 400 RON 4700S offer, while RX 6600 is a stronger but roughly twice-as-expensive RDNA 2 baseline. Listing condition/availability was not verified and prices are not market averages. Detailed dated captures and caveats: `logs/affordable-gpu-market-snapshot-2026-11-28.md`.

The PCI-identified 24-CU BC reference reports a 10,668,912,640-byte device-local heap, but maxBufferSize and maxMemoryAllocationSize are each 0xfffffffc (4 GiB minus four bytes). A 9 GiB weights payload resident entirely in ordinary Vulkan buffers would therefore require at least three buffers on this captured stack, before allocator overhead, scratch buffers and KV cache. This is a lower bound, not a measured model footprint. The RADV report identifies 0x13fe; the separate logs/vulkan.txt identifies llvmpipe and cannot serve as a hardware reference. [RADV device limits](logs/live-bc250-2026-11-27/vulkan-radv.txt) and [heap capture](logs/live-bc250-2026-11-27/vulkan-memory-heaps.txt).

The Nov 27 BC reference sysfs snapshot marks 4775 MHz active while AMD SMI reports 4650 MHz in its separate snapshot. Both list 2000 MHz at level 2. None of these readings is paired with verified shader work or an elapsed-time measurement, so they cannot calibrate a sustained clock for the performance table. [Sysfs readings](logs/live-bc250-2026-11-27/sysfs-topology-firmware.txt) and [AMD SMI readings](logs/live-bc250-2026-11-27/amd-smi-static.txt).

The archived BC-250 community report records pp512 at 1500 MHz as 230.38 → 371.60 → 230.44 tokens/s (24 → 40 → 24 CUs), a 1.613× increase against either baseline. Its enumeration-only test still gave 302 tokens/s. This is aggregate throughput evidence on an already running BC-250 GPU. The reported four-million-element correctness test does not identify which individual CUs executed. Source: sources/bc250-40cu-unlock/docs/technical-report.md.

Working BC-250 DRM snapshot (logs/live-bc250-readonly-2026-11-27.txt lines 440–448): the same device reported 536870912 bytes VRAM and 15466496000 bytes GTT total (14.404 GiB). GTT represents the driver budget for GPU-addressable system memory. These accounting totals do not establish maximum single Vulkan allocation or model capacity. This reference shows why a 512 MiB fixed partition does not by itself determine inference capacity; there is no corresponding initialized 4700S driver report.

Archived RADV GFX1013 report on the BC-250: heap 1 device-local size 10,668,912,640 bytes with budget 10,657,447,936; heap 0 size 5,334,454,272. Both maxMemoryAllocationSize and maxBufferSize were 0xfffffffc (4 GiB minus 4 bytes). A larger resident model requires multiple allocations; the per-heap budget is a snapshot and successful allocation was not tested here. Source: logs/live-bc250-2026-11-27-refresh/vulkan-radv.txt, lines 145, 642, 761 and 1120–1132.

## Local BC-250 Vulkan allocation limits

The November 27 RADV capture reports maxBufferSize and maxMemoryAllocationSize of 0xfffffffc (4,294,967,292 bytes each). Heap 1 had a reported budget of 10,657,447,936 bytes and includes a host-visible, coherent device-local memory type. For example, 9 GiB of resident weights would require at least three Vulkan buffers and at least three allocations under those limits. They would leave 993,771,520 bytes of that captured budget before KV cache, working buffers, alignment or other consumers. This is a lower bound for that hypothetical layout. The snapshot does not measure a successful allocation, traffic rate, or available memory on the 4700S. [Device limits](logs/live-bc250-2026-11-27/vulkan-radv.txt) · [Heap budget](logs/live-bc250-2026-11-27/vulkan-memory-heaps.txt)

The working BC-250's 1,024-bit software report would inflate the 14 Gb/s example from 448 to 1,792 GB/s. The reported width can be reproduced from the firmware channel count and a generic driver multiplier. The 448 GB/s scenario instead depends on the separately reported 256-bit physical interface. Neither value measures a 4700S GPU transfer. See [driver trace](LINUX_DRIVER_ANALYSIS.md).


## Romanian market recheck (2026-12-15)

Fresh OLX results retain a seller-claimed 16 GB 4700S kit at 500 lei, with local test offered; the seller page showed activity on Dec 15. A current RX 580 search showed multiple asks in the 300–400 lei range. One 325 lei 8 GB listing says local sale only; one 400 lei MSI RX 580 listing advertises invoice, 12-month warranty and a 15-day return window. A Bucharest Sapphire Pulse RX 6600 8 GB listing is 900 lei, updated Dec 13, with seller-reported pre-purchase testing. These are asking prices and seller claims, not independent condition checks. This refresh makes the same-budget opportunity cost concrete: a tested RX 580 can provide known discrete GPU functionality at roughly the 4700S price, while 4700S provides an 8-core CPU and fixed soldered GDDR6 platform whose GPU access remains unproven. The owner has since reported acquiring a 4700S; paid price, exact SKU/capacity and condition are not documented. Sources and capture date: `logs/market-refresh-2026-12-15.md`.
