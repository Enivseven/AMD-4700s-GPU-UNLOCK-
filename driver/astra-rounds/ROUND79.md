# Round 79 · First command has a valid base, no counted read sends

[Earlier probe](round79-before.log) · [Hardware capture](round79-run.log) · [Key lines](round79-check.txt) · [Verified rebuild](round79-rebuild.log) · [Patch](round79.patch) · [Cleanup](round79-cleanup.txt)

On boot 3e97ec8b an earlier driver attempted PRIME and requested MODE1. The original Round 79 module failed metadata validation after reboot and was never loaded. The replacement was rebuilt from the verified Round 78 tree plus the saved patch. The patched C file compared byte for byte with the original Round 79 source. The loaded build ID was ff0a8ea6fca1786bc6f10f2547f0829d39b17480.

PFP, CE and ME returned 0x22 after 17, 18 and 18 polls. CP unhalted. RB0 was active on VMID 0 with CNTL 0x80a. Hardware base 0x6490 in 256-byte units matches GPU address 0x649000. CPU words 0xc0017900, 0x40, 0xdeadbeef and 0xc0fb1000 show the scratch command followed by padding. CPU visibility does not guarantee GPU visibility.

The four cycle controls each counted 1,081,813. CPF and CPG read-send selectors for TCIU and GUS all counted zero in both idle and the first scratch submission. The 256 CPG TCIU sends during PFP PRIME were a separate measurement. The submission reached WPTR 0x100 but RPTR stayed zero. Scratch remained 0xcafedead and no VM fault appeared. This prioritizes front-end fetch scheduling. Unsupported event routing or an uncounted path remain possible.

The first scratch timed out before clear state or a fence. CP did not confirm idle on halt. The mask was left unchanged, no MODE1 was requested by the diagnostic and the unbound module was removed. Use another cold boot for a further live test.

## Round 80 · Fetch and stall measurements

[Patch](round80.patch) · [Build](round80-build.log) · [Mock tests](round80-tests.txt)

The optional prime_fetch_detail parameter with prime_ring_perf enabled measures CPF ring fetch busy (4), CSF ready while MIU is not ready (9), PFP waiting for ROQ data (0x15) and elapsed CPG cycles. It logs CSF, ring, ROQ and stall registers before and after submission. If scratch times out, six short windows sample sustained stalls without submitting additional packets. Late windows cannot detect one-time events at submission.

- Ring fetch busy plus MIU wait suggests backpressure at the memory interface. Compare free requests and outstanding tags.
- Ring fetch busy without MIU wait suggests checking translation stalls and the ROQ state.
- No ring fetch activity with working clock controls calls for checking queue activation, CSF state and scheduling.
- An absent control makes the corresponding event inconclusive.
