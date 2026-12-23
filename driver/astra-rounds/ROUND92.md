# Round 92 · First confirmed KIQ packet execution

[Hardware capture](round92-run.log) · [Key lines](round92-check.txt) · [BC-250 comparison](round92-bc250.txt)

Boot [REDACTED_UUID]. Both verified MECs ran together with graphics halted. The test read back 96/96 table entries per engine. CPC primed in 19 polls. Both instruction pointers reached 0x447 with CPC idle. After the doorbell, MEC2 reached 0x3660, hardware WPTR was 0x100 and RPTR had advanced to 0x33. The test first verified 0xcafedead, then read 0xdeadbeef after KIQ executed SET_UCONFIG_REG. The hardware snapshot is taken before the padding necessarily drains. No VM or queue fault was reported.

Dequeue completed with ACTIVE=0, MEC_CNTL=0x50000000 and CPC_STATUS=0. TCC restored to 0xffffff00. Result 0 and probe -125 reflect the intentional diagnostic stop. This proves packet execution on the kernel interface queue. Shader execution, ordinary compute queues and graphics remain separate tests.

## Round 93 · Kernel compute queue

[Patch](round93.patch) · [Mock tests](round93-tests.txt)

After KIQ passes again, initialize the first kernel compute queue only if it is ME1 pipe 0 queue 0, owned by the driver and inactive. Use the existing KIQ PM4 callbacks to set resource bit zero, map the queue and confirm KIQ responsiveness. Verify the queue base, VMID and doorbell, test scratch on the compute queue, then issue a RELEASE_MEM fence with a dedicated writeback slot. Verify unmap before releasing the slot. Neither test runs a shader.

## Round 93 hardware result

[Capture](round93-run.log) · [Key lines](round93-check.txt)

On the same boot after confirmed idle, KIQ again completed its scratch command. It mapped KCQ 1.0.0, base 0x64b0. The KCQ wrote 0xdeadbeef and both pointers reached 0x100. Its RELEASE_MEM fence reached the writeback slot with 0x9300cafe after nine polls and both pointers reached 0x200. The queue unmapped, KIQ deactivated, CPC returned idle, and the diagnostic restored TCC. No faults were reported.
