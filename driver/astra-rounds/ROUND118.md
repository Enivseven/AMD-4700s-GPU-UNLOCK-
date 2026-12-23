# Round 118 · DRM scheduler compute on 1002:13fd

The [hardware capture](round118-run.log) shows four successful serial kernel jobs on queue 1.0.0. The [patch from Round 116](round116-to-118.patch) creates a temporary one-credit DRM scheduler and one kernel entity during the diagnostic. Each job enters amdgpu_job_submit and waits on its finished fence for up to 500 ms. The shader and IB remain in driver-owned VMID0 memory. The scheduler is destroyed before interrupt and queue teardown.

[Round 117](round117-check.txt) stopped before validating output because the diagnostic expected exactly one hardware fence per scheduled job. The first job advanced from 1 to 3. In amdgpu_vm.c, amdgpu_vm_flush can emit hw_vm_fence for a PASID mapping and retain it in the VMID record. The corrected test checks the VMID0 mapping fence under the manager lock, including ring context, signaled status and the intervening sequence number. The live rerun confirmed mapping fence 2. The built-in IB test had completed fence 1.

| Job | Correct sums | Hardware fence |
|---|---:|---:|
| 1 | 512 | 3 |
| 2 | 2,048 | 4 |
| 3 | 8,192 | 5 |
| 4 | 32,768 | 6 |

[Verification](round118-result.txt) found zero incorrect sums, missing lanes or guard changes. Every job reported SIMD0 and SIMD2 on WGP0 of SA0 on SE0 and SE1. This covers two WGPs. The scheduler's job_id_count read zero, so the verified job count comes from the four separate submissions, signaled finished fences, hardware sequences and output comparisons.

Scheduler credits returned to zero, IRQ state was restored, KCQ unmapped and KIQ stopped with active and CPC zero. TCC returned to 0xffffff00. The diagnostic deliberately exited with -125. The PCI device remained unbound. Before persistent binding, test a separate GPU virtual address space and validate its teardown. Userspace execution, concurrent scheduling, 3D and the rest of the CU array remain unverified.

Build df73e0afeabcbf611496c693f9a013f4f9a69d5a on 6.19.10-300.fc44.x86_64. The combined patch reproduced the compiled source byte for byte. [Mock tests](round118-tests.txt) and [hardware verifier](round118-verify.py).
