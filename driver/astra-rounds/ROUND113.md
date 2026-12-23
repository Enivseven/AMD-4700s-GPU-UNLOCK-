# GPU vector addition on the 4700S

[Round 113 log](round113-run.log) on boot [REDACTED_UUID]. Four indirect compute dispatches read CPU-prepared pairs of 32-bit integers from GTT and stored the sum modulo 2³² and hardware ID separately. The CPU regenerated each operand and checked the inputs, result, execution placement and guards. Both engines reported SA0 WGP0 SIMD0 and SIMD2.

| Elements | Wrong or missing | Guard changes | Fence polls |
|---:|---:|---:|---:|
| 512 | 0 | 0 | 9 |
| 2,048 | 0 | 0 | 8 |
| 8,192 | 0 | 0 | 14 |
| 32,768 | 0 | 0 | 29 |

KCQ unmapped, KIQ stopped, CPC idle and TCC restored. The intentional -125 stop leaves the GPU unbound. This confirms kernel-owned VMID0 computation. Normal application submission, graphics, full CU coverage and cold replication of this exact vector shader remain unverified.

[Combined source patch from Round 109](round109-to-113.patch) was replayed against the saved Round 109 gfx_v10_0.c and compared byte for byte with the built source. It presupposes that custom tree. [LLVM assembly generator](round113-asm.py), [disassembly](round113-asm.txt), [mock checks](round113-tests.txt), [hardware summary](round113-check.txt). The warm runner is tied to this boot and the prior module, not a general installer.
