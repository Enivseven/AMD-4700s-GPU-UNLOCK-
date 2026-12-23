# Round 67 · Verified cleanup fix, graphics still unavailable

[Patch against Round 66](round67.patch) · [Build](round67-build.log) · [Tests](round67-tests.txt) · [Live log](round67-run.log) · [Cross-check](round67-check.txt)

The Round 66 diagnostic exited after early IP setup, but APU cleanup still requested a Mode 1 reset. In amdgpu_device.c the unload reset is intended to address a later reload after firmware validation. This diagnostic never gets that far. The patch excludes only the early-stop 1002:13fd file-profile diagnostic from this cleanup reset. Normal startup and unload paths retain their existing policy.

The module linked for 6.19.10-300.fc44.x86_64. The simulator passed 13 early-init cases and six reset selection cases. The loaded build ID matched the file. On the same boot, the same seven IP blocks were listed and the same two were disabled by the diagnostic mask. GC read all ones at both boundaries. The diagnostic returned −5 and the new cleanup message appeared. The three prior Mode 1 messages were absent. This verifies the cleanup branch, not GPU operation.

Round 67 remains loaded temporarily with no bound GPU and zero references. The NVIDIA display remains on nouveau. No firmware flash, persistent module installation or write to 0x277b was performed. The hardware prerequisite remains readable GC plus a valid firmware initialization path. Repeating the same native or reference-file probe on this unchanged boot has no demonstrated benefit.
