# Round 122 · Persistent kernel compute binding and first placement sweep

[Patch against Round 121](round122.patch). The opt-in 13fd compute diagnostic retained KIQ, KCQ, its VM, and the scheduler. The PCI driver remained bound after probe, with a root-only compute_test sysfs attribute. The interface accepts a target number for a fixed kernel vector-add workload. It does not expose a DRM render node, arbitrary commands, or a userspace GPU VM. System suspend is blocked while this experimental mode owns the queues.

| Capture | Request | Successful sums | Last completed hardware sequence |
|---|---|---:|---:|
| [Probe](round122-run.log) | Both SEs, SA0 bit 0 | 43,520 | 9 |
| [0](round122-target-0.log) | Same mask after probe | 43,520 | 17 |
| [1](round122-target-1.log) | SE0 SA0 bit 0 | 43,520 | 25 |
| [21](round122-target-21.log) | SE1 SA0 bit 0 | 43,520 | 33 |
| [3](round122-target-3.log) | SE0 SA0 bit 2 | No verified result | 34 of 35 |

The four successful batches total 174,080 correct sums. IDs independently show WGP0 SIMD0 and SIMD2 on each selected engine. The checker uses WGP-level placement and does not establish a physical CU count.

The first new WGP request timed out. The VM flush sequence advanced but the job did not finish. The later sequence 35 in the end marker follows software cancellation. No page fault was logged. The queue descriptor still contained 0x1 per engine while the dispatch requested 0x4 on SE0. If those masks intersect, the request had no eligible CUs. This comparison cannot establish whether WGP1 works.

[Stop log](round122-stop.log) shows KCQ unmap -110, KCQ and KIQ still active, and CPC 0xa0000083 despite MEC halt. The PCI driver was detached and the device disabled. No further submissions on boot [REDACTED_UUID]. A cold boot is required.

## Round 123 plan

[Delta](round123.patch) adds an opt-in wide queue descriptor covering both ten-bit arrays on each engine, with narrow dispatch masks. Verify 0x03ff03ff on both MQD words, repeat target 0 and the two placement controls, then repeat target 3 before advancing. Check the per-wave HW_ID1 placement independently. Stop at any fault, placement mismatch or timeout. If the same target times out with a wide MQD, compare another WGP under the same array on a fresh boot. Do not equate timeouts with dead CUs.
