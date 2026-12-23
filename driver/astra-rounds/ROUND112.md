# Fresh boot replication and indirect submission

On boot [REDACTED_UUID] the first guarded compute trial [Round 111](round111-run.log) reused the Round 110 binary with prime_shader_sa=1. All 43,520 lane results validated at 16, 64, 256 and 1,024 groups. The earlier array 1 failure therefore did not prevent replication on array 0.

[Round 112](round112-run.log) moved the register and dispatch packets to four separate GTT pages. The compute ring emitted an INDIRECT_BUFFER packet followed by a RELEASE_MEM fence for each dispatch. All 43,520 results validated again, with 9, 8, 11 and 19 fence polls. No guard changes or queue faults. Both runs reported mask 0x5 on SA0 WGP0 on each engine, with clean unmap, idle KIQ and restored TCC. Probe -125 is intentional.

This verifies kernel-owned VMID0 command-buffer execution. Userspace address spaces, scheduler submission, display and graphics remain untested. See the [patch](round112.patch) and [tests](round112-tests.txt).
