# Round 65 · Catch early GC availability and reject false PRIME success

[Patch against Round 61](round65.patch) · [Final build](round65-final-build.log) · [Checksums](round65.sha256) · [Test harness](round65-test.py) · [Test results](round65-tests.txt) · [Live passive samples](round65-local.txt)

The native 13fd discovery trace now checks FB base and GRBM_STATUS2 at polls 1, 64, 512, 2000 and any valid ready response, only for polls reached. With ipd_13fd_trace enabled, an adequate BAR, a physical device and readable controls, it records absolute dwords 0x277a, 0x277b, 0x2702 and 0x2afa under the existing selector. No new register writes. The early65 trace runs before native discovery signature validation. The separate prime_atom_trace option still covers later GFX stages. Neither enables the GPU.

The [Round 14 log](round14-20261221-040708.log) records op=2 and primed=0 after 50,000 iterations. Roughly 201 ms later gfx_v10_0_cp_gfx_enable reports failure to unhalt. The old PRIME helper returned void. Its time limit and the subsequent −110 are distinct events. A readable PRIME timeout remains diagnostic to preserve the existing startup experiment.

All ones would satisfy both the invalidation completion mask 0x2 and the primed mask 0x20. The patch checks for that value before PFP cache control writes and during both polls. It skips credit programming when its new precheck fails. An unavailable PRIME register causes monitor cleanup, then −EIO. The TCC diagnostic performs its existing restoration before returning that error. Existing active register experiments remain in the base module.

The extracted C polling loop and sampler passed six synthetic cases each. Applying the patch to clean copies of both Round 61 files reproduced the build inputs byte for byte. The module linked against 6.19.10-300.fc44.x86_64 with a compiler version warning and without BTF. It was not installed or loaded. The tests do not exercise hardware or the complete driver cleanup path.

Three passive samples on boot afdcb1f3 still read 0xffffffff across GC. No measurement supports changing the unidentified 0x277b word on this boot. Capture early65 on a future native probe or use the Round 62 reader when GC is already readable and unbound. The key distinction is whether GC becomes readable briefly during discovery and then disappears, or remains inaccessible throughout the sampled points.
