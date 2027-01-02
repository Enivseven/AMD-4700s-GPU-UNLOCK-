# Round 356 fence progress checks

This incremental patch targets the experimental Round 348 amdgpu tree. It assumes the existing private binding and progress helpers. It is not a standalone upstream driver patch.

Run `python3 -I test.py /path/to/patched/amd/amdgpu` with a C compiler. The test extracts the patched fence processing function and uses mock ring storage, writeback, atomic operations, timers and callbacks. No device or kernel module is needed. It checks sequence selection, slot retirement and callback counts. It cannot verify real interrupt ordering, device memory coherence, timer scheduling or timeout recovery.
