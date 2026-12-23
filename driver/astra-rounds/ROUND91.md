# Round 91 · MEC tables verified, KIQ doorbell hit, scratch timed out

[Round 90 log](round90-run.log) · [Round 91 loader patch](round91.patch) · [Round 91 log](round91-run.log) · [Cleanup](round91-cleanup.txt)

On boot 51621259, R89 and R90 stopped while halted, before configuring KIQ. Both restored TCC to 0xffffff00 with CP idle. The warm follow-ups checked the preceding boot record and module identity. R90 confirmed CPC PRIME in 18 polls. Both MECs matched the structured table at indices 64–95, then diverged at 96. This is consistent with the header occupying the first 64 hardware slots.

The installed MEC and MEC2 images have identical unpacked SHA256 b1c1f843a8faaa2de537d6ba05052a3776b5a1b73f8a3c3f5ed9d568489776a4. R91 limits its layout handling to the opt-in direct KIQ diagnostic and checks both images. It copies 0x412b0 instruction bytes from file offset 0x200 and 96 table dwords from 0x416b0 into the respective GPU destinations at offset zero. The firmware files are unchanged. Both changes ran together. The test did not isolate their individual effects on execution.

Both tables matched 96/96. CPC primed in 19 polls, op 0x22. KIQ ran on MEC2, pipe 1, queue 0. MEC1 stayed halted. Scheduler readback changed from 0x58504840 to 0x585048c8. MEC2 instruction pointer sampled at 0x3e2 before and after submission. The doorbell changed from 0x40000000 to 0xc0000000. PQ status changed from 2 to 3. WPTR reached 0x100, RPTR remained zero. CPC 0xa0000002 to 0xa0000082 adds ROQ2_BUSY (bit 7 in gc_10_1_0_sh_mask.h). This establishes a response to submission, without proving any packet completed.

Scratch stayed 0xcafedead. VM fault stayed zero. The dequeue request timed out. Both halt bits read back but HQD remained active and CPC busy. TCC was left unchanged. The unbound module was removed after confirming zero references, PCI disabled and the expected build ID. Cold boot before any more work on this GPU.

## Round 92 · Release both MECs

[Patch](round92.patch) · [Build](round92-build.log) · [Tests](round92-tests.txt)

Keep the same graphics halt, verified code layout, CPC PRIME and one KIQ packet. Set prime_kiq_both=1 and verify both tables before clearing both MEC halt bits. This matches the normal final MEC control value while preserving the explicit PRIME. Additional banked snapshots capture CPC and CPF busy and stall state, HQD status, errors, dequeue and power. Compare the owner and both PCs against R91. A scratch success warrants a separate KCQ mapping test. If RPTR stays zero, use the new stall fields to distinguish fetch and scheduling. Unconfirmed stop requires a cold boot.

The working BC-250 reported PCI 1002:13fe, async_gfx_ring=1 and fw_load_type=-1 (automatic) on kernel 7.3.6-ogc4.1.fc45.x86_64.

## BC-250 comparison

[Three read-only samples and kernel log](round92-bc250.txt). The working board used the same KIQ owner (2.1.0), MEC and MEC2 0x90, PFP 0x94, CE 0x25 and ME 0x63. All three register samples agreed. The reference was running its full driver, while the 4700S was in a restricted initialization test.

| State | BC-250 | 4700S R91 |
|---|---|---|
| CP_MEC_CNTL | 0 | 0x40000000 |
| MEC1 / MEC2 instruction pointer | 0x447 / 0x491 | 0 / 0x3e2 |
| CP_CPC_STATUS | 0 | 0xa0000002 before and 0xa0000082 after scratch |
| RLC_CP_SCHEDULERS | 0x5850c0c8 | 0x585048c8 |

Scheduler byte 0 agrees at 0xc8. Byte 1 differs (0xc0 vs 0x48). The GC10.1 mask header labels the four bytes scheduler0 through scheduler3. This comparison alone does not establish a required write. Reference CP_MEC_JT_STAT=0xff and PFP/CE JT_STAT=3/3 warrant follow-up. The two CPC IC reads were all ones and are unusable. The reference returned RB0_CNTL=0xa0080a and GFX_HQD_MAPPED=0 in the default view. This was not a bank-matched queue read. Do not treat MAPPED alone as a pass criterion.
