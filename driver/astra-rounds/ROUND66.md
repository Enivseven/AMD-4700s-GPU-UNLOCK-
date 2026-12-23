# Round 66 · Test both discovery paths on boot afdcb1f3

## Native driver probe

[Log](round66-run.log) · [Module identity](round66-state.txt) · [Post-probe state](round66-post.txt) · [Verifier](round66-check.py) · [Results](round66-check.txt)

The Round 65 native module ran once. Its loaded build ID matched the isolated module. GC FB base and GRBM_STATUS2 both returned all ones at polls 1, 64, 512 and 2000 over 4.003844 seconds. Only MP0 message 33 was sampled on every poll. All 2,000 reads were unavailable. The 256 MiB size was readable. The entire native discovery buffer read back as 0xff and the signature check failed with −22. No link-register sample or PRIME was reached. The driver has no powered 0x277b value from this run.

The [filtered journal](round66-history.jsonl) covers 65 boot IDs with 13fd probes. In all 65 the first recorded 13fd initialization and MMIO mapping were followed by invalid discovery signatures. The median time between the MMIO and rejection messages was 0.496 ms. Those older messages do not establish which bytes were read. Linux's alternative system-memory TMR lookup requires an ACPI device list enumerated from AMD3000 in amdgpu_acpi.c. No AMD3000 device appears in local sysfs. The DSDT TMR object is a PNP0100 system timer.

## File-based diagnostic

[Patch against Round 65](round66.patch) · [Build](round66-build.log) · [Test cases](round66-test.py) · [Module identity](round66-file-state.txt) · [Log](round66-file-run.log) · [Post-probe reads](round66-file-after.txt)

An optional stop just after early IP init compares the same BAR5 addresses before and after the driver parses the existing reference file. The headless file profile also checks GC availability and 256 MiB size before IP software initialization. The trace adds no register writes. The file path is experimental and the reference data cannot establish the capabilities of 13fd.

The driver listed seven IP blocks from file data. The diagnostic mask disabled GFX and SDMA. Both endpoints still read size 0x100, FB and status2 all ones. The diagnostic returned −EIO before the startup reset check, GMC software initialization and PRIME. Cleanup then logged MODE1 reset, GPU mode1 reset and GPU psp mode1 reset. This unexpected request is separate from the startup path. The log does not establish that the hardware completed a reset. Three subsequent samples still showed inaccessible GC. NVIDIA remained bound to nouveau with no kernel oops in the capture.

The file resolves the missing table for enumeration only. On this boot it did not reproduce Round 49's later readable FB. That earlier boot had a different hardware history and a 157-second gap between the passive capture and module probe. It does not show file loading caused GC to become available. nv_need_reset_on_init returns false for an APU. The headless profile also skips POST. Neither is a pending standard graphics power-on operation.
