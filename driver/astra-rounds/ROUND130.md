# Round 130 · Repeated compute and WGP2 timeout

On boot [REDACTED_UUID], 24 additional batches of four vector-add jobs returned 1,044,480 correct sums. Including probe, 100 dispatches checked 1,088,000 sums. These batches reused the same inputs. Completion fences were continuous through 201. The observed masks remained 5/0/5/0 across the four arrays. This confirms repeatability on the selected paths, without certifying a physical CU count.

The SE1 SA0 paired WGP0 empty control completed at 203. WGP2 mask 0x30 stopped at 204 of 205 with SPI busy. No delta in eight TCP views. No WGP2 HW ID was returned or expected from this empty program. The reservation samples cover CU0 through CU3 only. WGP2 arithmetic was skipped. Unmap timed out, hardware stop was unconfirmed and the device was detached and disabled.

## Power hypothesis

The working BC-250 on Bazzite (1002:13fe) returned identical values in three read-only samples through amdgpu_regs. See round131-reference.txt and round131-reference.py. Its always-on mask is 0x1f versus 0x3 on the 4700S, maximum powered-up count 12 versus 10, and LB always-active 1 on both. Both have dynamic and static WGP gating enable bits clear. The 4700S PG_CNTL value 0x800000 falls in RESERVED2. BC-250 has dynamic status 0x1f, request 0xffffffff, static status 0xffe7. Different topology and boot stage limit comparisons. Copying these values is unjustified.

GC 10.1 gc_10_1_0_sh_mask.h lines 33517–33518 define the enable bits. Lines 33607, 33649 and 33766 define dynamic status, always-on and static status masks. No polarity or physical mapping is specified. Lines 34974–34977 identify work active and transition flags, including bit 3 for incomplete static per-WGP power-down. That flag alone cannot establish a failed power-up.

Round 131 logs RLC policy and status before and after RLC resume and around each dispatch. The first snapshot follows earlier firmware and driver initialization. It cannot observe the entire cold boot. Compare changes across resume and active batches against the reference. If the masks diverge before resume and stay fixed, check initial programming and topology. If they change across resume, examine the RLC resume path. If they match despite the stall history, revisit dispatch eligibility. No power registers are written by this patch.

Use round131-probe.sh after a fresh boot. The runner restricts requests to target 0 and leaves a healthy compute-only binding in place. Each batch changes the first operand by a fence-derived offset, with all lanes checked in the kernel and endpoints independently checked in userspace. This is a fixed diagnostic workload.
