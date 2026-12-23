# Round 58 · Native discovery on the 4700S

One approved temporary reload completed on boot [REDACTED_UUID]. The probe returned -22. The GPU remains unbound. The only render node belongs to the GT 710 at 03:00.0 on nouveau.

[Passive samples](round58-read.txt) · [Kernel log](round58-run.log) · [PCI and module state](round58-state.txt) · [Checks](round58-check.txt) · [Verifier](round58-check.py)

Before reload, 2,000 passive samples of MP0 message 33 returned all ones in 2.148 s. MP0 message 64 was all ones at both ends. MP1 82 and 90 stayed at 0 and 1. This was late in the boot after the automatic stock probe.

The Round 57 build ID matched the loaded module. With native discovery and ipd_13fd_trace enabled, the kernel recorded 2,000 unavailable reads out of 2,000 and ready=0. The elapsed time between the MMIO size and polling log lines was 4.002706 s. This bounds the wait including logging and scheduling. A 1 ms sleep is not an exact millisecond timer.

The driver saw 256 MiB and scratch 7/11/12/13 all zero. All 10,240 bytes of the discovery buffer were 0xff at VRAM offsets 0x0fff0000–0x0fff27ff. The buffer was zero-initialized. The native read returned no usable discovery header. The [e820 reservation](round58-e820.txt) is consistent with the earlier geometry. If the GPU view aliases that interval, the corresponding CPU addresses would be 0x46fff0000–0x46fff27ff. Aliasing remains unproven. Nothing here shows that those CPU addresses contain 0xff.

## Decision

A longer wait alone did not recover native discovery on this warm probe. Repeating the same reload has low value. This test precedes GMC, PRIME and shader execution. It cannot resolve the later PRIME timeout in the separate external-discovery configuration. Preserve the reference board for a pre-bind sample on its next maintenance boot. A matched early and late sample is more informative than another late poll.

The temporary unsigned out-of-tree module remains loaded with zero references. The kernel reported an out-of-tree and signature taint. The installed module, firmware and boot configuration were left unchanged. This test did not require a reboot.
