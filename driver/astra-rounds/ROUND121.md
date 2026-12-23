# Round 121 · Scheduled compute in a separate GPU address space

A kernel-created amdgpu_vm with CPU-updated page tables mapped the shader at 0x40000000, outside the 512 MiB GART. Its backing BO was at 0xb29000. The driver assigned VMID 7 with PASID 0. No application opened the device in this test.

[Round 119](round119-run.log) caught a CPF permission fault on the first indirect buffer at 0x40209000. [Round 120](round120.patch) added execute permission to the command pages. Data remained writable and non-executable. All 512 sums passed but a VMID0-only check rejected the queue state. [Round 121](round121.patch) checks the expected IB_VMID in bits 11 through 8 while requiring queue VMID zero.

[Hardware log](round121-run.log) and [verifier](round121-verify.py) confirm 43,520 sums over four dispatches. Fences 2, 4, 6 and 8 matched the page-table flush records. Fences 3, 5, 7 and 9 completed the jobs. The queue unmapped, the VM was released and KIQ stopped. The driver deliberately returned -125.
