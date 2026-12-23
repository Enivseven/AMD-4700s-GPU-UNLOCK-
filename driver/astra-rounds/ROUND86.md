# Round 86 · No jump-table status transition or reported CP error

[Earlier probe](round86-before.log) · [Capture](round86-run.log) · [Key lines](round86-check.txt) · [Cleanup](round86-cleanup.txt)

Boot [REDACTED_UUID]. The setup driver requested MODE1. Round 86 ran once. All seven samples from pre-upload through post-scratch showed zero PFP and CE JT_STAT, zero completion, zero CP_GFX_ERROR and zero CP_FATAL_ERROR. PFP issued 128 data writes with version 0x94. PFP, CE and ME returned 0x22 in 19, 18 and 18 polls. WPTR reached 0x100, RPTR stayed zero, and scratch remained 0xcafedead. The ring timed out with no reported VM fault. No fence or shader execution was tested.

The loaded fields have no established expected value for direct firmware loading on this die. Zero alone cannot diagnose missing contents. Both MEC address ports did return their software version 0x90. Those ports belong to separate engines.

CP failed to reach idle after the halt request. TCC was left unchanged, APU reset was skipped and the unbound module was removed. Use a fresh cold boot for the next trial.

## Round 87 · Sample the uploaded tables

[Patch](round87.patch) · [Mock results](round87-tests.txt) · [Build](round87-build.log)

The opt-in prime_jt_check runs after all three graphics uploads and before ring setup. GC 10.1 offset header lines 10243–10256 place PFP, ME and CE address/data pairs at segment 1 dwords 0x5814–0x5819. The ME read and write address definitions alias 0x5816. The headers do not guarantee data readback semantics.

Each engine must be halted with CP idle. An unexpected address value skips that engine. With a matching version, the test writes up to four table indices to the address port, checks each selector, reads the data port and compares against nonzero firmware words. It restores the version address and verifies it. No data writes are added. All-ones initial address or data, or failed restoration, stops the trial. A selector mismatch ends sampling on that engine and triggers restoration.

- Four matches per engine would establish that sampled entries are readable and agree with the firmware. Investigate fetch scheduling next if scratch still fails.
- Zero data across all engines could indicate unavailable readback. Compare against a healthy direct-load configuration before drawing conclusions.
- One discrepant engine alongside two matching engines warrants checking that engine's addressing, data format and upload order.
- A skipped engine leaves its table unverified. A failed restoration requires stopping before unhalt.
- If scratch works, check the writeback fence before evaluating compute. An unconfirmed halt rules out another submission this boot.
