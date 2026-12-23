# Round 123 · Wide queue mask

Boot [REDACTED_UUID]. The [probe](round123-run.log) verified 0x03ff03ff for both queue descriptor masks and retained the compute-only binding. Probe and [target 0](round123-target-0.log) each returned 43,520 correct sums. [Target 1](round123-target-1.log) and [target 21](round123-target-21.log) each returned another 43,520 correct sums on SA0 WGP0 of SE0 and SE1 respectively. All four batches passed. Total 174,080 sums.

[Target 3](round123-target-3.log) requested SE0 SA0 bit 2. Fence 34 completed, job fence 35 did not. The later 35 is software cancellation. The active queue had VMID word 0x700, error and fault zero, SE0 status 0x08000006 (SPI busy plus CB/DB clean), SE1 status 0x6, SPI_CSQ_WF_ACTIVE_STATUS zero. Sampling did not establish that a wave launched on WGP1. The repeated timeout rules out the narrow MQD as the sole explanation. Both experiments used the same target order and sequence. A job-count effect is still possible. COMPUTE_DESTINATION_EN_SE0/1 alias COMPUTE_STATIC_THREAD_MGMT_SE0/1 in the GC 10.1 offset header.

[Unbind](round123-stop.log) left both queues reporting active. PCI detached, enable 0. No further tests on this boot.

## Next run

[Round 124](round124.patch) adds banked SPI_LB_WGP_MASK reads and a fixed target 41 with even CU bits 0,2,4,6,8 in both arrays on both engines. Submit it immediately after a verified baseline, changing the position of the first non-baseline request. Each of four trials requests 1,024 wave32 groups. A completed dispatch is checked for correct sums, hardware IDs and guards. Partial data on a timeout is sampled from pinned memory before software cancellation and is strictly unconfirmed. Eligible positions need not receive work. A completed survey does not certify individual CUs. The test log includes a synthetic fixture explicitly marked as such.
