# AMD 4700S · GC 10.1 PRIME investigation

## Round 133 · 20 of 20 WGP locations passed

[Individual verification and parallel ramp](ROUND133.md). All 20 returned correct results in one 32-group dispatch. [Round 132](ROUND132-RESULTS.md) identified misplaced selection bits.

## Round 132 · Wake-sequence handoff

[Audit, raw placement codes and test matrix](ROUND132.md). The separate branch verified 20 scalar results and 348,160 individual vector sums. The integrated patch awaits independent hardware testing.

## Round 130 · 100 vector dispatches passed, WGP2 stalled

[Results and power-state comparison](ROUND130.md). The working path verified 1,088,000 sums including probe. BC-250 always-on mask 0x1f differs from 4700S 0x3. Mask interpretation remains open.

## Round 129 · Paired selection still times out

[Paired control and next steps](ROUND129.md). SE1 SA0 mask 0x3 completed, 0xc stalled. CU0 through CU3 showed no SPI reservations in the sampled registers.

## Round 128 · Empty shader stalls on SE1 SA0 bit 2

[Matched control, failure and paired-mask plan](ROUND128.md). Bit 0 completed. Bit 2 timed out without any shader data access.

## Round 127 · WGP1 placement unconfirmed

[Four repeat passes and a timeout](ROUND127.md). SE1 bit 2 left both sentinel words intact with SPI busy. Round 128 isolates dispatch with s_endpgm.

## Round 126 · Four arithmetic selections passed across two WGPs

[Hardware results and next tests](ROUND126.md). SE0 bit 1 stalled on a vector load without a vector store. Queue stop was unconfirmed. Target 203 remains untested.

## Round 125 · Single-wave completion on both requested bits

[Round 125](ROUND125.md) completed end-only jobs for SE0 SA0 bits 0 and 1. Bit 1 stalled on a larger vector job with SPI, TA and TCP busy. Placement of the end-only waves is unknown. Unbind did not confirm queue shutdown. Cold boot required before Round 126.

## Round 124 · Broad dispatch stalled

[Round 124](ROUND124.md) passed 43,520 baseline sums. The first wide dispatch timed out with both SPI busy bits set and no returned IDs visible. No additional WGP confirmed. The PCI device was detached with queue stop unconfirmed. Cold boot required before Round 125.

## Round 123 · Wide queue mask verified

[Round 123](ROUND123.md) reproduced the SE0 SA0 bit 2 timeout with both descriptor masks widened. Four batches passed before the timeout. No new WGP was confirmed. Driver detached with queue stop unconfirmed. A fresh cold boot is required for the Round 124 survey.

## Rounds 119–123 · GPU VM and persistent kernel compute

[VMID 7 execution](ROUND121.md) passed after granting the IB pages execute permission and checking IB_VMID separately from queue VMID. [Persistent compute](ROUND122.md) passed after probe and with independent SE0 and SE1 controls. SE0 SA0 bit 2 timed out with a narrow MQD. Hardware stop was unconfirmed. Cold boot required before Round 123.

## Rounds 117–118 · DRM scheduler compute

[Round 118](ROUND118.md) verified the extra VMID0 mapping fence and completed four scheduled compute jobs with 43,520 correct sums. Queue teardown passed. The test uses a temporary kernel entity and exits before binding.

## Rounds 114–116 · Interrupts and native compute fences

[Interrupt delivery](ROUND114.md) passed. [Native AMDGPU submission](ROUND116.md) completed the built-in IB test and four vector jobs with 43,520 correct sums. Two WGPs were observed. The test stopped cleanly before persistent binding.

## Rounds 111–113 · Indirect compute and vector addition

[Fresh boot and indirect submission](ROUND112.md) both passed. [Vector addition](ROUND113.md) produced 43,520 CPU-checked sums with zero errors and clean shutdown. The kernel diagnostics deliberately stop before normal driver binding.

## Rounds 109–110 · 1,024 groups passed on array 0

[Round 109](ROUND109.md) validated 43,520/43,520 lane results across four sizes, with SA0 WGP0 on both engines. [Round 110](round110-run.log) requested SA1 only (0x10000 per engine). The first 16-group job returned 0/512 and no fence. Both engines showed SPI busy (0x08000006) without the TA/TCP busy bits seen in earlier stalls. No output IDs establish actual placement. Both queues remained active, so stop until a cold boot. Round 111 uses the Round 110 binary with prime_shader_sa=1 for cold replication.

## Rounds 95–96 · Partial multi-array execution

[Round 95](ROUND95.md) returned 3,328 validated lane results across four shader arrays. The fence timed out, both queues remained active and GTT teardown warned. No more submissions on this boot. Round 96 returned 32/128 valid words and 96 untouched words, then timed out with both queues active. Deferred cleanup completed without a GTT warning. [Round 97](ROUND97.md) requested the first CU pair per array. Both queue descriptor masks read back correctly. The same 32/128 result and stuck queues recurred. [Round 98](ROUND99.md) completed two separately fenced shader launches, one on each engine at SA0 WGP0 SIMD0. Trial three produced no output and both queues stayed active. At least two CUs have executed a complete shader. [Round 99](ROUND100.md) requested SA0 only and reproduced the same two successes and third-job stall at 0x500. [Round 100](ROUND101.md) completed the standalone fence at 0x500. Shader three stalled at 0x600 with new SE0 SPI, TA and TCP busy flags. [Round 101](ROUND102.md) reproduced the third shader stall with explicit dispatch masks. [Round 102](ROUND103.md) reproduced the stall with one shader upload and distinct output regions. Round 103 tests the third shader without a global store. Hardware verification is pending.

## Round 108 · Four groups per dispatch completed

[Hardware log](round108-run.log) and [patch from Round 106](round108.patch). The 1/1 engine masks produced four complete 128-lane dispatches in sequence, with 512/512 valid results, intact guards and four unique fences. SE0 and SE1 alternated, each reporting SA0 WGP0 SIMD0 and SIMD2. Both queues stopped cleanly and the -125 diagnostic stop left the GPU unbound. Rounds 105–108 together produced 896/896 validated results. No gating changes were needed for this workload. Cold replication, wider WGP coverage and normal userspace access are unverified.

## Rounds 105–107 · Successful repeat dispatch

[Three warm runs](ROUND107.md) passed 384/384 lane results on SE0, SE1 and both engines together. The 1/1 mask allowed repeated WGP0 execution with unchanged gating controls. Individual CU count remains open.

## Rounds 92–94 · Command and shader execution verified

[KIQ and KCQ](ROUND92.md) both executed scratch commands. The first compute queue also completed a RELEASE_MEM fence. [Round 94](ROUND94.md) produced 32 correct shader outputs, intact guards and a separate completion fence. These are isolated driver diagnostics with graphics halted.

## Rounds 90–91 · MEC layout corrected, KIQ still timed out

[Hardware results and Round 92 plan](ROUND91.md). CPC primed. Both MEC tables matched 96/96. MEC2 reached PC 0x3e2. The KIQ doorbell hit and WPTR advanced but scratch and RPTR stayed unchanged. Dequeue did not complete. The next comparison releases both MECs.

## Round 89 · Isolated KIQ test prepared

[Source decisions and interpretation](ROUND89.md). Round 88 has no hardware result. Round 89 keeps graphics halted and tests one packet on the allocated KIQ owner. The 13fd graphics-first early return and extra MEC invalidation would otherwise interfere with this test.

## Round 87 · Sampled jump tables match

[Results and Round 88 plan](ROUND87.md). All twelve sampled table words matched and all address registers restored. Scratch still timed out. The next controlled test changes the two RB0 availability fields to their GC 10.1 defaults.

## Round 86 · Jump-table status and CP errors stayed zero

[Results and Round 87 plan](ROUND86.md). Seven samples showed no JT_LOADED transition. All three caches primed and scratch timed out. The status fields alone cannot establish table contents. Round 87 samples entries while halted and verifies address restoration.

## Round 85 · PFP table upload ran, ring still stalled

[Results and Round 86 plan](ROUND85.md). The loader issued 128 data writes with CP halted. All caches primed. WPTR reached 0x100, RPTR remained zero and scratch timed out. CP idle was unconfirmed and the unbound module was removed. Round 86 samples jump-table status and CP-local faults.

## Round 84 · Queue reactivation succeeded but PFP setup was incomplete

[Results and Round 85 test](ROUND84.md). All three instruction caches primed. The ring read pointer stayed at zero. A regression test reproduced the TCC path returning success before uploading the PFP jump table. Round 85 restores the upload and awaits hardware verification.

## Round 83 · Queue left idle without consuming the first packet

[Results and Round 84 test](ROUND83.md). RB0, HQD and CE WPTR moved together to 0x100. Their read pointers remained zero. Both active bits were already set before setup. CP did not return idle and the unbound module was removed. Next test an explicit inactive-to-active transition on an empty queue.

## Round 82 · Direct MMIO and doorbell submissions stalled identically

[Hardware results and Round 83 plan](ROUND82.md). WPTR reached 0x100 and RPTR stayed zero with the doorbell disabled. The same scratch timeout and busy bits as Round 81 remained. CP halt was unconfirmed. The module was removed. Next compare legacy and hardware queue state on a new boot.

## Round 81 · Hardware confirmed the legacy doorbell hit

[Hardware results and Round 82 comparison](ROUND81.md). With async_gfx_ring=0 the correct index 0x116 registered a hit, but the first scratch command timed out. WPTR reached 0x100 and RPTR stayed zero. The CP did not return idle and the module was removed. The next comparison uses direct MMIO WPTR on a fresh boot.

## Round 80 · No counted ring fetch while CPF clocks ran

[Hardware results and Round 81 plan](ROUND80.md). The first scratch timed out. The ring-fetch busy event stayed zero through 107,164,525 cycles. Both CPF clock-valid events tracked the entire final window. CP did not return idle and the test module was removed. Round 81 checks legacy doorbell setup with asynchronous graphics queues disabled.

## Round 79 · No counted CPF or CPG read sends during scratch

[Hardware results and Round 80 plan](ROUND79.md). RB0 active, base 0x649000 matched, CPU packet words correct. All four cycle controls worked. TCIU and GUS read sends counted zero during the first command. WPTR 0x100, RPTR zero, no reported VM fault. CP idle remained unconfirmed after halt. The test module was removed.

## Round 78 · All three instruction caches primed

[Hardware results and Round 79 plan](ROUND78.md). PFP, CE and ME returned 0x22 after 19, 17 and 18 polls. Both auxiliary controls already read 0x10. The first scratch packet still timed out with WPTR 0x100 and RPTR zero. Halt remained unconfirmed. The unbound test module was removed. Use a fresh boot for the next live attempt.

## Round 77 · First scratch packet timed out before clear state

[Hardware results and Round 78 test](ROUND77.md). On another boot PRIME again completed after 19 polls. Hardware WPTR reached 0x100 while RPTR remained zero. No clear-state commands or fence were submitted. CP did not return idle after halt. The unbound module was removed. Round 78 adds independent CE and ME IC checks.

## Round 76 · CP unhalt succeeded, first graphics ring test timed out

[Hardware results and Round 77 plan](ROUND76.md). PRIME repeated in 19 polls and CP unhalt in one. Hardware WPTR reached 0x500 but RPTR remained zero. Scratch retained the CPU sentinel. The fence was skipped. CP did not report idle after the halt request and the temporary TCC mask was left in place. The unbound module was removed. Cold boot before another live probe.

## Round 75 · PFP PRIME succeeded on hardware

[Combined result](ROUND75.md). On a warm reload the GART-backed PFP image primed in 19 polls (0x22) with 256 CPG TCIU sends. CH and GL2CC drained. UTCL2_BUSY remained set and GL2C event counters remained zero despite completion. The temporary TCC window restored the original mask. The −125 stop was intentional. CP unhalt, ring operation, shader execution and cold-start reproduction remain untested.

## Round 74 · Both link-busy bits cleared together

[Combined hardware run](ROUND74.md). EA_LINK_BUSY cleared after GCEA setup and GUS_LINK_BUSY cleared after GUS setup. Both stayed clear through four CPG TCIU sends and a 50,000-poll PRIME timeout. CH_BUSY and GL2CC_BUSY asserted. The requested bank mirror left 0x3cf, and the sampled normalization words remained zero. Skipping MODE1 did not preserve passive GC readability after unbind.

## Round 73 · EA_BUSY cleared on hardware

[One-write trial](ROUND73.md). GC 0x151b retained 1. EA_BUSY cleared in every phase but EA_LINK_BUSY and the PRIME timeout persisted. The driver stopped before unhalt. The test module was unloaded.

## Rounds 70–72 · Powered GC and paired framebuffer mapping

[Powered measurements](ROUND72.md). While probing, the driver could read GC despite all-ones unbound samples. The guarded MMHUB correction read back 0x460. PRIME still timed out. The first powered measurements showed GC 0x151b at zero throughout.

## Round 68 · MMHUB framebuffer geometry

[Paired live reads and guarded patch](ROUND68.md). Unbound MMHUB has FB base zero, top 0x46f and offset 0x460. All 16 MMVM contexts are disabled. The optional base synchronization compiled and passed simulated tests. It has not been applied to hardware because GFXHUB remains unreadable.

## Round 67 · Early diagnostic cleanup fixed

[Hardware comparison](ROUND67.md). The file-profile diagnostic no longer requests a Mode 1 reset on cleanup. The probe still stops with an unavailable graphics core. The 13fd device remains unbound.

## Round 66 · Two discovery probes on the same boot

[Results](ROUND66.md). Native discovery returned −22. All four GC controls and all 2,000 MP0 polls were unavailable. File discovery listed seven blocks with GFX and SDMA disabled for the diagnostic. GC was unreadable both before and after early IP setup. Cleanup unexpectedly requested a Mode 1 reset.

## Round 65 · Early sampling and PRIME validity

[Patch and tests](ROUND65.md). The native trace can sample 0x277b before discovery fails. All-ones PFP reads no longer count as invalidate or PRIME success. Round 14's −110 came from CP unhalt after the PRIME diagnostic timed out. Built and tested offline. Three new passive GC samples remain unavailable.

## Round 64 · ACPI power check

[Live PCI state and ACPI comparison](ROUND64.md). Both GPU and bridge are active in D0. The VGA device matches all 274 bytes of the archived P5 AML and returns a constant present status. No standard ACPI power-on method was identified. The powered GC observation remains unavailable.

## Round 63 · Discovery precedes Linux POST

[Source order, firmware scan and map comparison](ROUND63.md). No exact reference command fragments or discovery markers were found in seven archived 4700S image sets. P3 matched all 13 markers. The installed file matches P2/P3/P5 and the driver’s hardcoded Cyan branch agrees on 14 selected segment bases. Native discovery still exits before VBIOS lookup. No live changes.

## Round 62 · ATOM command order and geometry

[Call flow and passive comparison](ROUND62.md). The reference command reaches 0x277b before its first loop or scratch 11–13 calculations. Local HBM limits derive from the physical FB offset. ATOM issues an aperture high one unit above the running BC value. Both local range models include the PFP and GART root. Three fresh GC samples were unavailable. No powered 4700S observation of 0x277b yet.

## Round 61 · EA link address correction

[Evidence and decision tree](ROUND61.md). BC-250 ATOM command 22 writes 1 at GC 0x151b and the working board reads 1 there in three samples. P3 and P5 SMU firmware also touch that dword on an EA_LINK_BUSY branch. Earlier 0x151a comparisons missed it. The powered 4700S value remains unknown because current GC reads are all ones. The diagnostic module built and passed checksum verification. It has not been loaded.

## Round 60 · CPU-visible board data matches the reference

[Verified hardware comparison](ROUND60.md). On boot afdcb1f3 both final 1 KiB regions match the BC VFCT, including the populated integrated system table and an empty second region. The CPU discovery area starts 3f ff ff ff and lacks both expected signatures. BIF_FB_EN reads 0. Archived evidence shows that enabling host reads exposed the valid ATOM header and the invalid discovery prefix together. No new register writes.

## Round 59 · Reference firmware reports POST before driver bind

[Evidence and call order](ROUND59.md). The running BC-250 VFCT matches the saved ACPI image. Its ATOM FirmwareInfo posted bit is set and the archived P3 ROM's bit is clear. The P3 GOP dispatches ATOM command 0 before copying board data from the final 2 KiB of VRAM. That copy is too late to supply scratch inputs for the first root call. Both candidate 4700S BAR0 headers read all ones. The CPU-side view remains unknown.

## Round 58 · Native discovery hardware result

[Run and verification](ROUND58.md). All 2,000 driver polls of MP0 33 returned 0xffffffff. The full 10 KiB native discovery buffer read 0xff and all four scratch inputs were zero. The probe stopped at -22 before GMC. Extending the wait did not recover discovery on this boot. The temporary diagnostic module remains loaded and unbound.

## Round 57 · Native discovery readiness

[Evidence and diagnostic](ROUND57.md). The installed Fedora module accepts 0xffffffff as ready at MP0 message 33. An opt-in 13fd diagnostic built successfully and passed seven synthetic polling cases. It has not been loaded. The exact archived P3 PMFW has plausible entries for all 11 Linux Cyan mapped messages, while C03 has seven. The Linux Cyan mask callback can synthesize all ones. It does not confirm applied graphics features.

## Round 56 · Exact C03 and P3 firmware comparison

[Results and pre-bind reader](ROUND56.md). The archived releases share identical UMC and ABL0 bodies. Both exact P3 SMU payloads were added to the scratch literal comparison. The only match remains the ABL1 timing word. A reference pre-bind measurement is still needed to establish when the scratch values appear.

## Round 55 · Shared ABL1 memory timing

[Trace and image matrix](ROUND55.md). All ten ABL1 samples contain the same conditional timing group. P3 key 0x627 resolves to a channel-dependent memory register with base address 0x50114. The matching scratch 13 value remains unexplained. All 38 reference ATOM command bodies match the live VFCT capture and the decoded direct uses of scratch 11–13 are reads. BAR5 probes at 0x50110–0x50118 returned all ones on both machines and are inconclusive.

## Round 54 · ATOM initialization inputs

[Memory path and measured evidence](ROUND54.md). BC-250 slot 22 programs GCEA and GUS before the root sets scratch 7. Seven literal settings and three derived fields match the running P3. Scratch 11/12/13 read 0x40023/0x14/0x8db00301 on BC and zero on this 4700S. Zero inputs make the ATOM timing calculation invalid. The writer and pre-POST values remain unresolved.

## Round 53 · Reference identity and ASIC POST

[Hardware comparison and source evidence](ROUND53.md). Live BC-250 P3.00 has scratch 7 = 0x200 and MP0 64 = 0x80020000 after bind. The 4700S shows 0 and all ones respectively after automatic discovery failed. Its ACPI closely matches C03. The 13fd headless profile skips the normal POST decision. The BC GOP groups 13fd and 13fe together, but its VFCT is specifically 13fe. No hardware writes or reloads this round.

## Round 52 · Cold boot after automatic discovery

[Cold readings](round52-cold.txt) · [Automatic probe](round52-boot.log) · [Warm control](round50-warm.txt) · [Archive comparison](round52-compare.tsv) · [Comparison script](round52-compare.py)

Boot [REDACTED_UUID], AMI 5.13 dated April 8, 2021. Automatic amdgpu failed discovery at 18.076 s with -22. At 175.138–175.240 s, PCI 1002:13fd was unbound in D0 with command 3. All three six-word samples exactly reproduced Round 50. Memory size was 0x100, FB and MP0 33/64 were all ones, MP1 82/90 were 0/1. This predates manual initialization and any experimental reload on this boot. The warm reload is unnecessary to produce the all-ones pattern. This is post-probe evidence and cannot show pre-OS readiness. No additional driver, mailbox command or flash was used.

Two independent archived files from Dec 10 and Dec 11 have the same primary directory and all 12 payloads byte-for-byte as public C03. Neither contains primary type 2 or 0x28. This strengthens the firmware comparison without identifying the currently installed bytes. The most useful comparison is a matched read of both MP0 words on a verified 4700S image containing those components. The old May sample measured only 33. No evidence yet warrants a flash. Do not equate the separate 01:00.2 coprocessor PCI function with the graphics BAR5 mailbox interface.

## Round 51 · Firmware inventory correction

[Raw directory scan](round51-inventory.tsv) · [Verifier](round51-inventory.py). All ten aligned $PS1 markers in archived C03 correspond to known primary records. No extra plausible raw $PSP or $PL2 directory surfaced in ten images. Every additional aligned marker in the other images fell inside a type 0x28 extent. This scan does not cover compressed or off-image sources. Physical stock and C06–C0A carry types 2 and 0x28, as do the BC comparators. Type 0x0c is absent on working BC, so its absence on C03 is weak evidence for the missing service. No active image identity established from DMI alone.

Correction to the Round 50 chat summary. December 5 showed a discovery mailbox 33 response only. No successful graphics Trusted OS readiness check on mailbox 64 was recorded. The current boot remains the Round 49 boot.

## Round 50 · MP1 control

[Warm evidence and BIOS comparison](ROUND50.md). MP1 82/90 read 0/1 while MP0 33/64 read all ones on the same BAR5 page. The older readable MP0 33 sample came from a different BIOS date. Awaiting a fresh baseline with the current firmware.

## Round 49 · Hardware result

[Evidence and decision tree](ROUND49.md) · [Kernel log](round49-run.log) · [Combined patch](round49.patch)

With FB verified and GART at 0x46fe00000, both MP0 samples stayed all ones at three stages. The restricted profile disabled GFX and SDMA and requested zero firmware bytes. The allocator succeeded with no object, explaining -12. No PSP command was tested. Compare early boot mailbox visibility before another loader trial.

## Round 48 · Retained PSP attempts

[Evidence and decision tree](ROUND48.md) · [Probe excerpts](round48-journal.txt) · [Build-tested diagnostic patch](round48.patch)

Two additional historical probes reached the Trusted OS readiness wait with the old zero-based VRAM layout. Both ended on 0xffffffff. The later verified-FB PSP probe disabled GFX and SDMA and failed before the wait, likely on an empty firmware buffer. No PFP rejection established. The diagnostic module built in isolation and was never loaded.

## Round 47 · Driver and firmware handoff

[Boot evidence and next decisions](ROUND47.md) · [BC P2/P3/P5 comparison](round47-reference.tsv)

The BC-250 boot logs support Linux-initiated PSP loading. The 4700S PRIME trace exercises the direct loader. The earlier PSP-profile run failed in GMC before testing the Trusted OS readiness wait. Establish the initial loader and first failed stage before inferring a firmware gate. P2/P3 match the archived working SMU version and retain all three graphics handlers. No pre-bind GC snapshot or flash candidate established.

## FIRMWARE ROUTE · Round 46

[Gate analysis and delta map](ROUND46.md) · [Six-image comparison](round46-summary.tsv) · [Directory map](round46-directory.tsv) · [PCD evidence](round46-pcd.tsv)

The physical 4700S PMFW is 0.46.E.0. The archived BC-250 P5 comparator is 0.58.7.1. Token 0x4b controls endpoint and UMA policy, but its SMU consumer only clears an already-clear bit 6. P5 tests applied bit 6 before an active-WGP request. That service slot and two related slots have null handler words in all examined 4700S images. No master PSP initialization input or justified flash edit identified. No additional public-image parses needed. Next distinguish pre-OS initialization from driver-time loading on the working reference.

## GC REGISTER ROUTE · Preserved checkpoint

Round 45 · PCI 1002:13fd, GC 10.1.3. Reference BC-250 1002:13fe. Local guarded warm tests authorized. Live routing trials are separately scoped.

## Round 45 · Combined attempt and cross-block decision tree

[Combined journal extract](round45-combined.log) · [Decoded fields](round45-fields.csv) · [Decoder](round45-decode.py) · [BC-250 repeated reference](bc250-sdp-repeat.txt)

Boot b3d57298 at 992 s, prior build reporting round=42 probe=0. TCC raw 0xff00 at constants and before PRIME, USER zero, 16 mapped slices eligible. GCEA credits already 0x3f3f3f4f before FB and after reset. The old logger printed views 0–3 after seeding. PRIME timed out after 50000 polls. GL2C0/2 busy for 53894594/53894587 counts, reads zero. No new driver run or hardware writes during this analysis.

The combined attempt did not match the entire reference. GUS enable was zero, credits 0x100ff and status3 0x30000000 through after-golden. The reference reports enable 1, credits 0x3f3fff and idle status3 zero. Round 42 had GUS enabled and TCC unmasked but GCEA credits at reset. Neither establishes the three conditions together. The latest four GUS samples all precede PRIME. Credit retention does not measure transfer.

The link log reads GUS_MISC and GUS_MISC2 (gfx_v10_0.c:9127–9134, gfxhub_v2_0.c:395–400). Compared to BC-250, 0x3c07 vs 0x8017 means dynamic mode 0 vs 1, idle threshold 15 vs 0, SEND0_IOWR_ONLY 0 vs 1. Halt threshold and reconnect delay both agree at zero. 0x17fe vs 0x1ffe differs only in FP_ATOMICS_ENABLE. These are configuration fields, not live queue occupancy. Actual GCEA_MISC and MISC2 are segment 0 0x14a2 and 0x14bf. The earlier GCEA_MISC discrepancy was not rechecked by the combined log.

GC10.1 sh_mask lines 29339–29352 and default line 4021 show GUS_ERR_STATUS 0x300 is the reset value. Bits 9:8 form one SDP_RDRSP_DATASTATUS field, raw 3. No semantic enum established. Both response codes, parity error, busy-on-error and FUE are clear. Bit 11 CLEAR_ERROR_STATUS is the named clear control. No confirmed GC10.1 pulse or write-one-to-clear procedure in the driver. Do not clear the matching healthy baseline. GRBM_STATUS3 bits 29/28 are GUS_BUSY and GUS_LINK_BUSY and give no wait reason. Four CPG TCIU sends and zero CPG/CPF GUS sends argue against assuming an obligatory GUS hop (navi10_enum.h:15868,15883,15934,15941).

### Decision tree in priority order

1. Establish a matched baseline and verify the actual path. Compare TCC, GUS enable and credits, GCEA configuration, status2/3 and error fields at identical phases. Validate a known successful request on the working reference before treating silent events as decisive. If the combined state is unavailable, retain the two partial tests separately.
2. Locate the first missing transaction across GL2C, EA, fabric and return. With verified outbound EA reads and no corresponding fabric accepts, prioritize interface readiness or routing. Fabric accepts without completions move attention to address decoding, memory service and fabric errors. Fabric returns without CP completion prioritize the return path. No validated EA send keeps GL2C admission and initialization in scope. Use matching transaction or client evidence, not system-wide traffic alone.
3. For an interface discrepancy, compare platform power, clocks, reset completion, link readiness and fabric error telemetry through documented interfaces. No supported Cyan PSP, NBIO or SMU register sequence for this link was established. Cyan FCLK reporting aliases memory clock in cyan_skillfish_ppt.c:270–273,409,416. It cannot independently verify fabric clock state.
4. Escalate GUS only if its request counters respond to PRIME or a matched GUS state changes the outcome. If an error field changes from the baseline, preserve pre/post evidence before considering any clear. Constant 0x300 alone does not justify a clear or diagnose failure.

## Round 44 · Programmed credits and a different boot baseline

[Prior journal](round44-prior-b3d57298.log) · [Sampling patch against the supplied seeded source](round44-sample.patch) · [Build](round44-build.log) · [SHA256](round44.sha256) · [Mock](round44-test.py) · [Parser](round44-compare.py)

The operator reports all 16 credit reads matched. The two captured attempts on boot b3d57298 used the earlier round=42 log label and only printed seeded views 0–3. Both showed 0x3f3f3f4f, four CPG TCIU sends and timeout. The second before-FB and after-reset samples retained the first write. Both showed probe=0, gl2_mode=0, TCC preprime mask=0xffffff, GUS enable=0 and GUS credits=0x100ff. These differ from the prior full TCC tests. No evidence yet from a combined full-mask, seeded run under the prior GUS conditions. No new module loaded in this round.

GC 10.1 gc_10_1_0_sh_mask.h lines 15594–15601 define 0x189a as TAG_LIMIT [7:0], WR_RESP_CREDITS [14:8], RD_RESP_CREDITS [22:16], PRB_REQ_CREDITS [29:24]. Values changed from 191/1/1/0 to 79/63/63/63. Bits 15, 23 and 31:30 are outside these fields. The command and data pool fields at 0x1513 and 0x1515 are [30:24], both 63. At 0x1516 [29:23] is probe response credits received, 63. The lower release fields are zero (lines 11043–11078). No defined free-credit or outstanding-count semantics here. Treat 0x189a as retained programming, not a transaction counter.

GC 0x14a2 has link manager dynamic mode, halt threshold, reconnect delay and idle threshold, not an explicit enable (10623–10626). 0x14a1 controls request policy. 0x151a bit 0 is ENABLE, reset 0, with no polarity, handshake or lifetime semantics supplied (11118–11120 and gc_10_1_0_default.h:1544). Both boards read zero. No verified mapping to a link-enable field at the three cited SMN addresses in local AMD headers. The older healthy snapshots and warm runs differ in EA_BUSY and EA_LINK_BUSY, not proof of failed negotiation.

The sampler adds no GCEA writes. The underlying module still contains the operator's unconditional seed block. Four sweeps occur under the index mutex, baseline before seed, armed after seed before counter start, post immediately after counter freeze, late after frozen reads and optional scans. Sampling requires an available monitor and allocation, independent of VM probe mode. Log timestamps bound sequential sweeps. Late delay varies. Run python3 round44-compare.py on one capture. Fields print in tag/write/read/probe order.

- Baseline already seeded means warm retention. A second seed is not a clean untreated control.
- Armed mismatch or invalid read means check selection and retention before interpreting traffic.
- Armed-to-post change means a field changed. Hardware update, reset, reprogramming and aliasing remain possible. Late recovery cannot identify a returned credit by itself.
- Stable fields remain compatible with traffic, rapid replenishment or no traffic. Correlate with independently validated request-accept and return counters during PRIME. An accepted read with no return narrows the downstream path, but cannot distinguish fabric silence from blocked return handling. Without validated acceptance the location is unresolved.
- A new response or parity error warrants decoding the error word first. EA busy bits by themselves do not establish link readiness. Earlier EA scans sampled most events outside PRIME.

## Round 43 · Live BC-250 comparison and EA status across eight attempts

[Reference capture](bc250-index43.txt) · [Reader](bc250-index43.py) · [Diff](round43-comparison.csv) · [Comparison](round43-compare.py) · [Status](round43-status.csv) · [Status check](round43-status.py)

Read only on BC-250. Compared 360 common samples with round 42. Every GL2C 0x2e00–0x2e0c word across 16 views and every GL2A 0x2e20–0x2e26 word across four views matched (236/236). This includes both steering words and the GL2C reset and queue stall words. Of 50 differing samples, 16 are the preserved high TCC byte (outside the discovered 16), two are CHC0/2 pending after failed PRIME versus idle, and 32 are the two GCEA settings below. Repeated indexed values may alias a global register. No performance counter programming or test workload on BC-250.

- GCEA_MISC 0x14a2 is 0x0de03ff0 versus reference 0x0de8bff0. Link manager dynamic mode and reconnect delay both decode as 0 versus 1. See gc_10_1_0_sh_mask.h lines 10623 and 10625.
- GCEA_SDP_CREDITS 0x189a is 0x000101bf versus 0x3f3f3f4f. Tag limit, write response, read response and probe request fields are 191/1/1/0 versus 79/63/63/63 (lines 15598–15601). Both 4700S words match gc_10_1_0_default.h lines 1504 and 2014. GCEA_SDP_ENABLE reads zero on both boards.

In all eight full-mask attempts from 36 to 42, GRBM_STATUS2 was 0x118008 after reset, after golden programming and before PRIME, then 0x40118008. The three earlier healthy BC-250 idle samples in bc250-sdp-repeat.txt were 0x8008. UTCL2_BUSY is shared, so the bit alone cannot diagnose a wedged walker. The exact idle XOR 0x110000 is EA_BUSY plus EA_LINK_BUSY. Different power states could explain those bits. Round 36 recorded no MC reads or EA read-credit stalls. A credit shortage remains unproven.

Prioritize observing EA link state during known successful memory traffic on the reference and the earliest powered 4700S initialization phases. Do not infer the correct credit allocation from the other board. No new module or register settings applied in round 43.

## Round 42 · Verified relocation with 16 TCCs unmasked

[Capture](round42-20261221-053432.log) · [Comparison](round42-comparison.txt) · [Checks](round42-compare.py) · [Patch](round42-placement.patch) · [Build](round42-build.log)

Relative to round 41 upper, the same 263168-byte PFP image moved from 0x46fd80000 to 0x46fd95000 in its own enlarged BO. Copy verification and IC base readback passed. The delta of 21 pages changes address bits 12, 14 and 16 and preserves the low 12 bits. Both attempts used the full temporary TCC window and identical event sets. GL2C0/2 alone were busy, for 53627166/53627159 of 53627861 cycles on the relocated run. Both CHC0 and CHC2 changed from zero to 0x800. Four CPG TCIU sends, no GL2C reads counted, no GL2A destination 4–7 events or sampled VM fault. PRIME timed out after 50000 polls. All 80 cycle controls and selector checks passed. Original mask restored, intentional -125, no warnings. GPU unbound, module live with zero references.

This placement did not change the busy pair. The two addresses may select the same slices. Establish which bits select a slice or validate a known read on the working reference before treating busy as proof of request acceptance or blaming a particular slice. No CU execution tested.

## Round 41 · Ordinary GL2A requests under temporary TCC enable

[Destinations 0–3](round41-20261221-053159.log) · [Destinations 4–7](round41upper-20261221-053227.log) · [Patch](round41-gl2c.patch) · [Build](round41-build.log)

Same module, only prime_gl2a_upper changed. GL2A ordinary destination events 0x03–0x0a were zero on all four views in idle and PRIME. All GL2A and GL2C cycle and selector checks passed. GL2C events 0x02/06/05/1c showed BUSY only on 0 and 2, about 99.999% during PRIME and zero idle. No reads, high-priority or uncached requests counted. Both PRIME attempts timed out with four CPG TCIU reads and CHC pending 2. Original TCC mask verified after each. No kernel warnings. Module live with zero references, GPU unbound.

The busy signal follows PRIME and changes with the mask. Request acceptance remains unproven. Before changing routing again, validate ordinary request selectors against known working traffic on the reference or compare the busy pair using a different verified local PFP placement with TCC enabled. The earlier placement run used the disabled mask. Avoid treating silent navi10 events as definitive evidence of no traffic on Cyan.

## Rounds 39–40 · GL2C tag and maintenance counters

[Round 39](round39-20261221-052946.log) · [Round 40](round40-20261221-053042.log) · [Tag patch](round39-gl2c.patch) · [Maintenance patch](round40-gl2c.patch) · [Verifier](verify-gl2c-window.py)

Round 39 selectors 0x6a,0x69,0x1f,0x72 (tag stall, source FIFO full, bypass request, tag read destination stall) were zero during idle and PRIME on all slices. Round 40 selectors 0x2,0x95,0xaa,0x82 showed only BUSY on GL2C0/2 for 53604133/53604126 of 53604827 cycles. No GCR writeback/invalidation cycles, MDC tag invalidate waits or TC writeback/invalidate starts counted. Both attempts had four CPG TCIU reads, GL2A0/2 busy for 18/19 cycles, no sampled VM fault and PRIME timeout. All GL2C controls passed, mask restored before diagnostic stop. These counters do not cover every initialization dependency. Selector readback and cycle controls cannot establish that Cyan implements every event.

## Rounds 37–38 · Clearing TCC changes where the fetch stalls

[Round 37](round37-20261221-052542.log) · [Round 38](round38-20261221-052659.log) · [GL2C patch](round37-gl2c.patch) · [IB patch](round38-ib.patch) · [Checks](round37-38-verify.py)

Correction to round 36 interpretation. GL2A0/2 busy fell from 54127930/54127923 cycles in round 34 to 18/19 in each of rounds 36–38. Round 37 measured GL2C0/2 busy for 53924969/53924962 of 53925681 PRIME cycles and zero idle cycles. REQ, MISS and RETURN_DATA were zero across all 16. The mask has a functional effect. Busy alone cannot prove request acceptance.

Round 38 saw IB_STALL every idle and PRIME cycle on 3,8,9,12,13 only. Round 33 also included 0 and 2. IB_REQ, IB_TAG_STALL and IB_CM_STALL remained zero. The remaining five views do not coincide with the two busy views. The IB selector moved slots between these captures. A same-slot masked control would test reproducibility. Both new captures passed all 64 GL2C cycle and selector checks. Mask restored in each, no kernel warnings, PRIME timed out both times. Intentional -125 before CP unhalt. GPU unbound.

Next prioritize GL2C tag stall, source FIFO full, bypass and tag read destination stall on 0/2 with TCC temporarily unmasked. If silent, examine initialization and cache invalidation state before assuming DRAM credit starvation. Neither CU function nor a permanent repair is established.

## Rounds 35–36 · TCC disable bits are writable after RLC resume

[One-bit capture](round35-20261221-052051.log) · [Patch 35](round35-tcc.patch) · [16-bit capture](round36-20261221-052212.log) · [Patch 36](round36-tcc.patch) · [Mock](round36-test.py) · [Build](round36-build.log)

Supersedes earlier read-only interpretations. With graphics CP halted immediately before PRIME, TCC0 changed from 0xffffff00 to 0xfffeff00 and held for 10 µs. Round 36 cleared bits 31–16, preserving HI_TCC_DISABLE. Immediate, delayed, pre-PRIME and post-window hardware reads all returned 0x0000ff00. USER stayed zero. All 16 discovered slices were unmasked. Both trials restored 0xffffff00 and verified it again after 1 ms. The precise reason for the earlier failed write remains unknown.

PRIME still timed out at 50000 polls. CHC0/2 each reached 0x800. All 16 GL2C MC read and IO/GMI/DRAM stall counts stayed zero. No VM fault sampled. Intentional -125 before CP execution. Module live with zero references, GPU unbound. These are temporary tests. No persistent mask change.

A late mask write alone is insufficient. Register readback cannot establish slice functionality. Next compare GL2C request, busy, miss and return events under the verified mask with cycle controls. If those remain silent, investigate when routing samples the mask during initialization. Do not infer permanent harvesting or CU failure.

## Round 34 · Full-window GL2C credit events

[Capture](round34-20261221-051520.log) · [Patch](round34-credits.patch) · [Build](round34-build.log) · [EA samples](round34-events.csv) · [Checks](round34-verify.py)

All 16 GL2C views read back selectors 0x51/0x5a/0x5b/0x5c (MC_RDREQ and EA read-credit stalls for IO, GMI and DRAM in navi10_enum.h). Each slot counted 1001547 cycles in the control. All four events stayed zero in idle and PRIME on every view. The EA scan reproduced round 33 and retained all decoder and range values. CPG sent four TCIU requests, GL2A0/2 busy for 54127930/54127923 of 54128629 cycles. PRIME timed out after 50000 polls. Intentional -125 before CP unhalt. No kernel warnings, module live and idle, GPU unbound.

This weakens the specific hypothesis of a GL2C read waiting for downstream EA credits. It does not exclude link initialization being required earlier, or differences in event semantics. Prioritize the GL2A-to-GL2C handoff and TCC availability. A functional positive control for a cache transaction on the reference would improve confidence in the event interpretation. No credit, routing or mask writes in rounds 33–34.

## Round 33 · Retention and EA measurements

[Hardware capture](round33-20261221-051333.log) · [Patch](round33-ea.patch) · [Mock](round33-test.py) · [Event data](round33-events.csv) · [Verification](round33-verify.py) · [Decoder comparison](round33-decoder.csv)

Removed the decoder writer. On the same boot all 896 surveyed words, 16 range views and 16 source/GC/MM triples exactly matched round 32. The 880 words that matched the reference stayed matched. No further routing or credit changes.

[AMD PAL Gfx10UpdateEaBlockInfo](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L483) identifies direct GCEA counter 2. [PAL's GFX10 EA table](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L920) gives a maximum selector of 88 on the non-10.3 branch and ties the instance count to SDP interfaces. Treat the 16 indexed readings as views. Independence and Cyan event semantics remain unproven.

Idle and post-timeout scans covered 89 selectors across 16 views each, 2848 readings total. Selectors 0 and 65 exactly equaled GRBM cycles everywhere. All others were zero. Full-window selector 88 was zero on all views in both idle and PRIME. No selector mismatch or restoration failure. The 100-poll scans occur before or after PRIME and cannot exclude transient activity during the fetch. Selector 88 is not a general read counter. No confirmed sustained PRIME-specific EA signal. The four TCIU reads, GL2A0/2 busy and CHC0/2 pending remained. PRIME timed out, followed by intentional stop -125. All 80 GL2 controls passed and no warnings were recorded.

## Round 32 · Graphics decoder copy verified, PRIME still blocked

[Hardware capture](round32-20261221-050853.log) · [Patch](round32-decoder.patch) · [Build](round32-build.log) · [449-case mock](round32-test.py) · [After comparison](round32-decoder.csv)

The approved one-shot trial checked the 16 live UMC sources and the starting values of all 256 graphics destinations. It staged 10 changed rows per view, enabled row 0 last on each view, then rechecked all 16 rows on all 16 views. The driver reported 176 writes and successful verification. All 16 sampled MMHUB words and UMC sources were unchanged. Across the separate 56-register survey 55 words per view now match BC-250. Only GCEA_ADDRDEC_BANK_CFG differs (0x3cf vs 0x23cf, XOR 0x2000, nominal BANKGROUP_SEL_GMI field). This count applies only to the surveyed decoder words.

PRIME timed out after 50000 polls. Four TCIU reads, CHC pending 2 on views 0 and 2, GL2A0/2 busy for 54026828/54026821 cycles, no VM fault. All 80 cycle controls passed. No new kernel warnings. Diagnostic exit -125 was intentional before CP unhalt. Module live, zero references, GPU unbound. No shader ran. No permanent installation. The decoder copy by itself is insufficient. It does not show whether any request reached the decoder. Do not repeat round 32. The next observation should use the trial disabled and check retention. The TCC disable and EA configuration differences remain separate leads. Avoid assuming that a GMI-only field explains the local DRAM stall.

## Rounds 30 and 31 · Input and destination evidence

[Round 30 capture](round30-20261221-050419.log) · [BC-250 snapshots](bc250-index30.txt) · [Before comparison](round30-decoder.csv) · [Round 31 capture](round31-20261221-050708.log) · [Live copy list](round31-transfer.csv)

The two boards each returned one consistent pattern across all 16 indexed views. Twelve of 56 words differed per view. Eleven matched positions in the BC-250 ATOM slot 22 transfer list. With the GC powered and CP halted the 4700S UMC words matched all 16 reference inputs. All 16 graphics and MM destination pairs agreed with each other at the MMHUB 2.3 defaults. Eleven pairs disagreed with the inputs. This resolves the historical all-ones GC capture as unsuitable for a decoder comparison. Generic GC10.1 symbolic names do not consistently match Cyan decoder layout. Use raw transfer offsets and matching live values, with MMHUB 2.3 labels as a cross-check. The additional 0x17e7 difference was outside the copy list. Both baselines used the original local PFP placement, retained all 16 range settings, timed out and stopped before CP execution.

## Round 29 · Verified firmware relocation

[Patch](round29-placement.patch) · [Mock](round29-test.py) · [Build](round29-build.log) · [21 pages](round29-20261221-045909.log) · [1 page](round29b-20261221-045936.log) · [Three-way comparison](round29-results.csv)

Same boot, matched retained DRAM ranges on all 16 views. The local buffer stayed at 0x46fd80000. The diagnostic enlarged the allocation and placed the identical 263168-byte PFP image at offset 0x15000 then 0x1000. Both images passed CPU readback and both IC base halves matched the intended GPU addresses 0x46fd95000 and 0x46fd81000. No new memory routing settings. All 80 cycle controls counted in both runs. Build linked with the existing GCC version warning and missing BTF. The patch reapplied cleanly. Mock tests covered 44 copies plus alignment, overflow and corruption.

Both offsets reproduced the round 28 signature. Four CPG TCIU reads, zero measured GUS reads, CHC pending 2/0/2/0 and GL2A busy on 0 and 2 only. PRIME timed out after 50000 polls. The diagnostic stopped deliberately before CP unhalt (-125). No new kernel warnings. Module live with zero references and PCI device unbound. The firmware start page is unlikely to be the sole cause. Address bits 12, 14 and 16 changed across tests. The image ranges overlap and low 12 bits are fixed by IC alignment. These tests do not establish which channel selection bits matter or exclude a shared routing defect. Do not equate CPU readback with a successful GPU fetch.

## Round 28 · Retention and GL2C counter rotation

[Hardware capture](round28-20261221-045557.log) · [Patch](round28-ib.patch) · [Build](round28-build.log) · [Runner](run-round28.sh)

Removed the range writer. After a warm reload all 16 views retained base 0x1f, limit 0x47000 and hole 0x8001. All 80 cycle controls passed. IB_STALL moved from slot 3 to slot 0 and still counted every idle and PRIME cycle on 0,2,3,8,9,12,13 only. IB_TAG_STALL, IB_CM_STALL and IB_REQ were zero everywhere. The pattern follows the event and predates PRIME. It does not show that PRIME reached GL2C or prove seven defective slices. Four CPG TCIU reads. GL2A0/2 busy for 54234214/54234207 of 54234922 cycles. PRIME still timed out. Diagnostic stop -125 before CP unhalt. No kernel warnings on rounds 26–28. Module live, zero references. No permanent driver installation.

Current checkpoint is PCI enumeration and access complete, PFP instruction fetch blocked, CP/ring and shader validation outstanding. Remaining discriminators include whether the IB_STALL pattern is normal on a working part and how the hardware TCC mask is populated. The address range was one verified discrepancy. Other decoder fields, notably the four DRAM bank hashes, remain different. Do not extrapolate the range approval to further live writes.

## Round 27 · Complete the DRAM range across all indexed views

[Hardware capture](round27-20261221-045446.log) · [Patch](round27-fill.patch) · [Build](round27-build.log) · [Mock](round27-test.py)

Operator approved the remaining 15 views. Preflight checked all 16 before writes. An indexed limit, hole and valid base sequence on views 1–15 left view 0 untouched. All 16 read back 0x1f / 0x47000 / 0x8001 in a separate verification pass and again before PRIME. No changes to TCC, hashes, credits or steering. Four TCIU reads, GL2A0/2 busy for 54248378/54248371 of 54249080 cycles, zero sampled high-priority and burst events, PRIME timeout and diagnostic -125 before CP execution. Completing the range alone did not resolve the stall. Do not repeat either range writer. These changes are volatile and are not an installed boot fix.

## Round 26 · A view-specific discrepancy and TCC audit

[Hardware capture](round26-20261221-045150.log) · [Patch](round26-map.patch) · [BC-250 indexed reads](bc250-index26.txt) · [Reference checks](bc250-round26.txt)

The round 25 range persisted only in view 0. BC-250 has all 16 views populated. GB_ADDR_CONFIG reads 0x44 only at index 0 on both boards. GCEA_ADDRDEC_SELECT=0 and CGTS_STATUS_REG=0x6666 also match. TCC hardware=0xffffff00 on all target views versus 0 on all reference views. These are repeated reads of a global TCC register. The default header lists 0 on GC10.1 but does not document platform straps or writability.

The original TCC trial used segment 1 0x500a, correctly preserving bits 15:0. GC10.3's alternative 0x5006 is a shader array clock control here. gfx_v10_0_get_cu_info restores broadcast before gfx_v10_0_get_tcc_info. The driver combines HW and USER by OR. No USER value clears asserted HW bits. The stored software mask is reported via amdgpu_kms.c and used by the local diagnostic loop. Survey mode includes all views. Changing the stored mask cannot make the GPU accept PRIME.

GL2C IB_STALL 0x78 on slot 3 counted every idle and PRIME cycle on indices 0,2,3,8,9,12,13, with zero elsewhere. Bypass, tag stall and source FIFO full were silent. The same index pattern persisted in round 27. Test the event on slot 0 before assigning meaning.

## Round 25 · One approved GCEA range trial

[Hardware capture](round25-20261221-044814.log) · [Patch](round25-norm.patch) · [Mock](round25-test.py) · [Build](round25-build.log) · [Single-attempt runner](run-round25.sh)

Local PCI DF 1022:13f0 F0x104/110/114/118/11c matched [the saved read](round24-df.txt) again immediately before the warm reload. With CP halted, verified local PFP and empty range 0, programmed view 0 limit 0x47000 and hole 0x8001, then base 0x1f last. All three read back immediately and in the post-PRIME snapshot. No bank hash, TCC, EA credit or link settings changed by this experiment. No rollback attempted. The register state may persist across reloads. Do not repeat this trial. A cold boot would lose the warm comparison.

PRIME still timed out after 50000 polls. Four TCIU reads, zero measured GUS reads, GL2A0/2 busy for 54065633/54065626 of 54066339 cycles, no GL2C requests or hits/misses, CHC pending 2 on views 0 and 2, no VM fault. All 80 cycle slots counted. The -125 probe result is the intentional diagnostic stop before CP execution. Module live, zero references, GPU unbound. No kernel warnings in the capture. No CU test. The three range fields in view 0 alone are insufficient. No claim about other indexed views after this write.

Next priority is the all-disabled TCC readback relative to the live reference. Check the source of the effective mask and cache availability before attempting any further memory routing changes. The previous direct TCC write did not persist. Treat successful cycle counting as evidence for monitor activity only. Another unresolved difference is missing bank hash configuration. The trial does not demonstrate that the EA decoder received a transaction.

## Round 24 · Address decoder and cache views

[Hardware capture](round24-20261221-044453.log) · [Patch](round24-cache.patch) · [BC-250 capture](bc250-round24.txt) · [23-register comparison](round24-decoder.csv)

All 16 indexed 4700S views read CGTS_TCC_DISABLE=0xffffff00 and USER=0. View 0 GB_ADDR_CONFIG=0x44 matches BC-250. Other indices read zero for GB_ADDR_CONFIG, which need not be implemented per view. The powered 4700S GCEA range 0, limit and hole were zero. BC-250 showed 0x1f, 0x47000 and 0x8001. The local DF base and limit directly match the BC-250 GCEA values. DF hole 0x80000001 and GCEA 0x8001 use distinct encodings. The GCEA valid bit is bit 0, hole enable bit 1 and channel interleave code bits 5:2 in BASE_ADDR0. The bank config difference 0x2000 lies in BANKGROUP_SEL_GMI. Four missing bank hash words match the historical 4700S UMC source values at 0x500c8–0x500d4 in slot22-umc-all-live.tsv. No sustained GL2A return-client or collision events after timeout. Late windows cannot exclude transients.

## Round 23 · GL2A busy localization

[Hardware capture](round23-20261221-044214.log) · [Patch](round23-stalls.patch) · [Live reference](bc250-round23.txt)

GL2A0 and GL2A2 went from zero idle to 54008144 and 54008137 busy cycles out of 54008849. GL2A1/3 stayed idle. GL2CC busy rose to 54008126. The affected indices correlate with CHC0/2 reporting 0x800, NUM_REQ_PENDING_FROM_L2=2, with no explicit CHC GL2 stall bits set. Four post-timeout windows sampled all eight request and return stall destinations on each GL2A with no counts. No proof of a specific gate or of data reaching GL2C.

The working 1002:13fe returned zero hardware and USER TCC masks on three read-only samples. Steering, VC5, GL2A_CTRL and view 0 GB_ADDR_CONFIG match. GCEA_MISC differs by 0x88000 in link manager dynamic mode and reconnect delay. The running reference and the failed warm probe are different operating states.

## Round 22 · Cache ingress and failed-probe cleanup

[Hardware capture](round22-20261221-043929.log) · [Patch](round22-ingress.patch) · [Build](round22-build.log) · [Runner](run-round22.sh)

Local warm reload. All 80 cycle slots counted 1,086,003, all tags matched, GL2C selectors 03/02/22/23 and GL2A 07/08/09/0a matched. All 16 GL2C views reported zero REQ, BUSY, HIT and MISS. GL2A destinations 4–7 reported zero on all four views. Together with round 21 this covers destinations 0–7 in two separate attempts. CHC0 and CHC2 SCLK counters are now live and each status changed from zero to 0x800. CPG TCIU reported four requests, PRIME timed out after 50000 polls, both PCs remained zero and probe failed -110. No shader ran.

The 13fd guards in amdgpu_fence.c and gmc_v10_0.c avoid releasing already-disabled fence and VM fault IRQs. Three warnings in round 21 fell to zero in round 22. These guards use enabled state, not per-owner tracking. Successful teardown and suspend/resume remain untested. Module live with zero references and PCI device unbound after the failure. No new memory routing settings were applied.

Next priority is to discriminate a stalled handoff from a bypass path. Check GL2A BUSY and request stalls and compare CHC pending with known-good traffic before inferring the exact boundary. CYCLE proves counter operation only. No evidence yet that the four requests reached EA or that CUs are defective. Keep the broadcast monitor fix for all future runs.

## Round 21 · Broadcast performance monitor control

[Round 20 capture](round20-20261221-043607.log) · [Round 21 capture](round21-20261221-043749.log) · [Patch](round21-monitor.patch) · [Mock](round21-test.py)

Round 20 had live CYCLE counts on just 8 of 80 slots, the four slots on each of GL2C0 and GL2A0. In round 21, broadcasting only CP_PERFMON_CNTL commands through GRBM_GFX_INDEX and restoring view 0 brought all 80 slots to 1,088,929 cycles. Each block retained its own SELECT0 tags. CHC2 SCLK also became live. Earlier silent nonzero instances cannot support a harvest or clock diagnosis. Counter liveness by itself does not establish a functional cache slice.

With all controls live, GL2C memory reads, occupancy, EA DRAM reads and returns remained zero across 16 views. GL2A destinations 0–3 were silent in every view. CPG TCIU measured four reads, CHC0 and CHC2 each indicated two pending, PRIME failed and PFP/ME PCs stayed zero. The same three amdgpu_irq_put warnings seen in rounds 18–20 followed the failure. Two came from fence teardown and one from GMC. The failed IP init precedes fence HW init and GMC late init. The operator authorized local warm reloads starting in round 21.

## Round 20 · Validate L2 counters and measure memory reads

[Round 19 log](round19-20261221-043304.log) · [Patch](round20-cycles.patch) · [Build](round20-build.log) · [Mock](round20-test.py) · [Runner](run-round20.sh)

Round 19 showed idle 0/0/0/0 and PRIME 4/0/0/0 on CPG TCIU, CPG GUS, CPF TCIU and CPF GUS. Selectors matched 32/23/17/10 hex. EA_BUSY equaled all 53,900,818 idle and all 54,246,955 PRIME cycles. GCEA_MISC=0x0de03ff0 and MISC2=0. CHC0 and CHC2 again reported 0x800. PRIME timed out, both PCs remained zero and probe failed -110. Prioritize CPG TCIU. There is no PRIME-specific EA busy edge. No evidence yet that these four requests reached EA. GL2C cycle slot 1 counted only on view 0, so the all-zero request results elsewhere are inconclusive.

Round 20 retains the CP counters and link guard. An extra 1 ms window tests CYCLE on all four slots of 16 GL2C and four GL2A views before idle and PRIME. Expect GL2C selectors 0x51/0x5d/0x5e/0x7c for MC_RDREQ, MC_RDREQ_LEVEL, EA_RDREQ_DRAM and RETURN_DATA. GL2A remains on destinations 0–3. Counters are sampled together then reset before the original windows. No new routing writes.

- Treat a zero-cycle slot or selector mismatch as unvalidated. If only view 0 counts, investigate indexing and topology before inferring silence on other views.
- A PRIME-specific MC request or occupancy increase supports traffic reaching the cache memory interface. A level event measures occupancy, not a transaction count.
- DRAM reads without return data prioritize the downstream path. Returns with no PRIME completion prioritize the return path toward CP. Neither event identifies the requester by itself.
- If live slots remain silent, check channel steering and cache selection. Do not copy the BC-250 EA credits from this result alone.

Kbuild linked with the existing GCC version warning and skipped BTF. Patch reapplication, retained GUS guard tests and simulated 80-slot capture passed. See the subsequent rounds above.

## Round 19 · Compare CP read paths

[Round 18 capture](round18-20261221-043036.log) · [Patch](round19-route.patch) · [Build](round19-build.log) · [Runner](run-round19.sh)

Round 18 retained GUS enable 1 and credits 0x3f3fff through reset, golden setup and PRIME. GUS_BUSY cleared, GUS_LINK_BUSY stayed high across 51 samples. This combination was insufficient. PRIME timed out after 50000 polls. CHC0 and CHC2 changed from zero to 0x800 each, XACK was 1, no VM fault appeared and the CP unhalt ended with PFP_PC and ME_PC both zero. The probe failed with -110 before shader dispatch. No evidence yet that the GUS path carries these reads.

Keep the round 18 GUS guard. No new link or routing writes. Compare the same idle and PRIME windows using navi10_enum.h CPG TCIU/GUS read requests 0x32/0x23 and CPF TCIU/GUS read requests 0x17/0x10. GRBM1 now counts EA_BUSY 0x23 against GRBM0 cycles. Snapshot GCEA_MISC and GCEA_MISC2 too. The new selectors replace XACK, XNACK, translation stalls and the UTCL2 busy counter. Static status samples remain.

- Reject a selector mismatch or missing cycle control. Readback alone cannot validate a silent event.
- A PRIME-specific TCIU increase with silent GUS supports prioritizing the channel/cache and EA path. Avoid inferring that EA received a read from busy alone.
- A GUS increase warrants inspecting its return path. If both increase, test for overlapping events or concurrent traffic before assigning a unique route.
- If neither increases, verify counter liveness and CP issue against round 18. Compare idle and PRIME EA occupancy separately. A saturated idle EA signal cannot locate a PRIME-specific stall.
- If PRIME succeeds, check the program counters, ring and PCI binding before testing shaders.

## Round 18 · Retained GUS state and PRIME

[Round 17 result](round17-20261221-042557.log) · [Patch](round18-observe.patch) · [Runner](run-round18.sh) · [Mock](round18-test.py) · [Build](round18-build.log)

Round 17 verified enable 1, credits 0x003f3fff and unchanged error word 0x300. GRBM_STATUS3 changed from 0x30000000 to 0x10000000. GUS_BUSY cleared and GUS_LINK_BUSY remained set at the last sample. The 100-poll timeout was in the experimental guard before PRIME. No fetch, ring or CU outcome was measured. BC-250 idle shows both bits clear, but GUS_MISC differs in dynamic mode, idle threshold and SEND0_IOWR_ONLY. The header alone does not establish link readiness.

The new module removes the trial writes. On this warm boot only, observe 51 post-reset samples spaced about 1 ms apart. Require retained enable and credits, unchanged error word, GUS_BUSY clear and stable LINK_BUSY. Allow either stable link indication for the normal PRIME test. This is an experimental assumption and the reload can hang the system. The check is sampled and precedes golden setup. Compare before-FB, before-reset, after-reset and after-golden logs to locate any state loss.

- Rejection means no PRIME comparison. Locate the first change and avoid repeating the writes.
- Stable link high with PRIME success disproves the earlier requirement for link low on this path. Check CP progress and ring verification separately.
- Stable link low with PRIME timeout weakens the GUS-only explanation. Compare EA busy, CHC pending and PC values against round 16.
- Stable link high with timeout leaves link readiness unresolved. Compare traffic with round 16 before considering further changes.
- A bound GPU still requires a shader result and coverage testing.

Kbuild and local preflight passed. Compiler versions differed and BTF was skipped without vmlinux. Reapplied the patch with git apply and compared source bytes. Mock tests covered the two stable link states, busy, changed link, lost state, error and profile mismatch. The completed run is analyzed above.

## Round 17 · Experimental GUS initialization

[Round 16 hardware log](round16-20261221-041924.log) · [Patch](round17-gus.patch) · [Build log](round17-build.log) · [Mock tests](round17-test.py) · [Opt-in runner](run-round17.sh)

Before FB, before reset, after reset and after golden setup, EA/GUS enables remain 0/0, credits 0x101bf/0x100ff and GUS_MISC/MISC2 0x3c07/0x17fe. Reset clears CP and CH/GL2CC busy while EA/GUS remain busy. GUS reserve and request controls match BC-250. Local PFP verification passed, PRIME timed out and CP unhalt failed. This warm attempt cannot determine when power-on defaults first arose. CU health remains untested.

The trial is off by default. It requires the measured post-reset state and checks the GUS reserve fields. It tries BC-250 GUS write/read response credits 63/63 while preserving the tag limit, verifies readback, then sets GUS SDP enable. No GCEA, MISC or reserve writes. GUS_MISC link manager and EA credits still differ, so a failed trial cannot eliminate the whole link hypothesis. These values have no confirmed negotiation or sequencing specification for 13fd. Starting with link busy has real hang and data loss risk. The bounded poll cannot bound a hung MMIO transaction. No automatic rollback or repeated writes after partial enable. A full power cycle may be necessary.

Build ID 522113b9f81e029c9138b2d5f51ba299421f416e. Kbuild, patch reapplication and simulated success and failure paths passed. See round 18 for the subsequent hardware result. A precondition mismatch means no write. A credit failure may leave partial state. A timeout before PRIME means GUS never showed both busy bits clear in the poll. If the link clears, check PRIME and the ring test separately. Even a ring pass still requires a known-answer shader and coverage testing to establish functional CUs.

The runner now supports a read-only `--check`. The current boot passed local checks and the journal showed round 16 as the last PRIME attempt. The trial requires a readable baseline journal and records a per-boot attempt marker before unload. A failed PCI probe can coexist with successful module insertion. The runner checks PRIME and binding separately. Five simulated capture outcomes passed. The subsequent capture is linked above.

## Round 16 · Working BC-250 reference and early link snapshots

[Reference comparison](bc250-sdp-reference.txt) · [Three repeat reads](bc250-sdp-repeat.txt) · [Patch](round16-link.patch) · [Build log](round16-build.log) · [Runner](run-round16.sh)

Verified 1002:13fe bound to amdgpu on bazzite, kernel 7.3.6-ogc4.1.fc45.x86_64. Read-only debugfs access with SE0 SA0 instance 0, plus CHC status at 1–3. The second pass repeated 31 named fields three times with stable values. The driver temporarily selects a GRBM bank and returns to broadcast. No module, firmware, or configuration was installed on the reference. Its running idle state differs from the 4700S init-time no-PRIME window.

| Register | 4700S | BC-250 | Meaning |
|---|---|---|---|
| GCEA_SDP_ENABLE | 0 | 0 | Drop the proposed EA enable change for this view. |
| GUS_SDP_ENABLE | 0 | 1 | Bit 0 differs. |
| GUS_SDP_CREDITS | 000100ff | 003f3fff | Tag limit 255 on both. Write/read response fields 0/1 vs 63/63. |
| GCEA_SDP_CREDITS | 000101bf | 3f3f3f4f | Tag limit 191 vs 79. Write/read/probe fields 1/1/0 vs 63/63/63. |
| GRBM_STATUS2 | 00118008 | 00008008 | EA and EA link busy only on 4700S. Both have UTCL2_BUSY. |
| GRBM_STATUS3 | 30000000 | 00000000 | GUS and GUS link busy only on 4700S. |
| GCVM_L2_STATUS | 1 | 1 | Busy alone is a poor discriminator. |

The other matched fields agree including EA error status, reserves, XBR credits and client maps. GUS_MISC=0x8017 and GUS_MISC2=0x1ffe on BC-250. Matching actual 4700S reads are pending. The 4700S credit fields equal GC10.1 defaults. The v11 IMU table agrees on GUS enable and credits but differs on EA and some reserves. Avoid copying it. Header references are gc_10_1_0_sh_mask.h 5572–77, 5728–29, 29172–77 and 29400–01, and the GCEA_SDP_CREDITS fields. The 4700S and BC-250 may differ in negotiated link resources. No causal claim or live credit writes follow from this comparison.

Round 16 adds no register writes. The first snapshot follows the existing accessible-FB test and precedes FB programming. The next three bracket the GRBM reset and golden setup. Compare to the existing indexed pre/idle/prime readbacks. Early index state may differ. If the measured state changes at reset or golden setup, investigate that step first. If defaults persist from the start, investigate earlier platform initialization and link readiness. A new warm-load measurement cannot independently establish power-on defaults. Hardware result pending.

## Round 15 result · Reference data needed

[Actual local run](round15-20261221-041212.log) · [BC-250 comparison script](bc250-sdp.py)

Local PFP verified again, PRIME failed and CP unhalt timed out. CHC selector tags 3/4/5/6 all matched. This establishes distinct selector storage. It does not establish independent status counters. CHC0 and CHC2 again reported two pending each only after PRIME. Do not sum them. Both CYCLE lanes were zero everywhere. Only CHC0 SCLK-valid tracked elapsed clocks (53934003 idle, 53985155 PRIME versus GRBM 53985157). CHA timing worked but requests toward CHC0/2 and inflight were zero. There is no positive control for those specific events.

All four snapshots showed GCEA and GUS SDP enables at zero with credits 0x101bf and 0x100ff respectively. The six EA reserves are zero. This matches the GC10.1 header defaults. No response status change was observed. Do not assume that default credits are usable or that later-generation programming applies. Compare a working 1002:13fe under the same indexed view. If both enables and credits match, deprioritize these fields and check healthy CH busy baselines and counter coverage. If one or both enables differ, record the accompanying reserve and credit values before considering any controlled write. Differences alone do not prove causation.

The script opens amdgpu_regs read-only. The kernel temporarily selects the GRBM bank under its mutex and restores broadcast. It may wake the device. All 19 names and segment indices were checked against GC10.1 headers, the segment pair against BC-250 IP discovery, and all 22 outputs against mock reads. Reference hardware execution pending. The 4700S idle column uses idle samples where available and post-PRIME configuration readbacks for static fields.

## Round 15 · Check CHC banking and direct CHA events

[Actual round 14 log](round14-20261221-040708.log) · [Round 15 patch](round15-ch.patch) · [Build log](round15-build.log) · [Offline alias tests](round15-test.py) · [Warm runner](run-round15.sh)

Local PFP at 0x46fd80000 verified again. Idle and PRIME CHA cycles match the GRBM count, 53644925 and 53676994. Arbitration, inflight and CHC0 return conflicts stayed zero. CHC views 0 and 2 changed 0 to 0x800. Views 1 and 3 stayed clear. Every CHC cycle control was zero. Do not sum these status fields or infer no traffic from the dead controls. CP_STAT 0x88008000 and GRBM_STATUS3 delta 0xc000 reproduce round 13. The diagnostic PRIME poll timed out. The following CP unhalt failed with both PCs zero.

GCEA_SDP_ENABLE at segment 0 0x151a has ENABLE clear (gc_10_1_0_sh_mask.h 11118–20). Zero is the GC10.1 header default. IMU v11 programs 1 together with different credits and reserves (imu_v11_0.c 197–206, amdgpu_imu.h 50–51). This is a different generation. No matching BC-250 observation exists in the supplied sparse dump. GCEA_ERR_STATUS=0x300 is unchanged at its header default. XBR 0x637f637f and SDP 0x101bf match defaults. The latter decodes to tag limit 191, write response 1, read response 1 and probe request 0. Read mapping 0xa9503aaa places CID4 in group 2 and CID6 in group 3. Map 0x924 selects VC4 for every group. REQ_CNTL=0x3f differs from default 0x1f only at a bit unnamed in this header. No credit, routing or enable register is changed.

Round 15 build ID c054533c05719a274d6af71ebb50a6cdd902265e. Use the same local PFP and mode 1. The stopped monitor writes event IDs 3, 4, 5 and 6 to CHC SELECT3, reads every view, then returns all to 5 before measurement. Compare observed tags in order. 3/4/5/6 supports independent selector state, 5/6/5/6 suggests paired aliases, 6/6/6/6 suggests one common bank or broadcast. This tests selector storage only. CHC tuples are cycle, request, SCLK valid, cycle. CHA tuples are cycle, requests to CHC0, inflight level, requests to CHC2. Check for PRIME-only changes relative to idle. Positive direct requests justify focusing on completion. If all CHC controls stay dead, seek a matched known-good counter sample before assigning a failure stage. Compare GUS and GCEA enables and credit settings on the same board revision before considering a write. Hardware results pending.

## Round 14 · CH arbitration and return traffic

[Round 13 local capture](round13-local.log) · [Updated comparison](round14-diff.csv) · [Patch against round 13](round14-ch.patch) · [Build log](round14-build.log) · [Module](/home/user/.cache/4700s-round4.XBDwQHE5/round14.ko) · [Warm runner](run-round14.sh)

Round 13 verified 263168 PFP bytes at 0x46fd80000. IC base readback matches, control 0x10. The full idle interval was busy for 53910692/53910692 cycles without a pending CHC request. PRIME was busy for 53928020/53928020, CHC pending rose from zero to two and XACK from zero to one. VM domains, UTCL2 request pending and fault were clear throughout. The walker throttle registers read zero. There is no evidence that simply moving CE and ME later in the sequence would fix this earlier failure.

CP_STAT=0x88008000 means CP, TCIU and PFP busy. UTCL2IU busy is clear. GRBM_STATUS3 changed by 0xc000, CH_BUSY and GL2CC_BUSY. See gc_10_1_0_sh_mask.h 5725–26, 6584–85, 6597 and 6601. This shifts attention to request completion downstream of CP. The snapshots cannot locate an exact queue or prove a walker hang. The diagnostic PRIME timeout is logged first. The later CP unhalt wait fails with both PCs zero and GFX init returns -110. Mode 1 had no fresh invalidate and ACK bit 0 was low on both samples.

Round 14 keeps local PFP placement. It adds a global CHA group and four indexed CHC views following [AMD PAL GFX10 scope](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L1072-L1099). Counters are saved and restored in reverse group order. No memory routing or credit settings are written. Build ID 69d9efcecea73b546259033ffe9079be2bc71862. Patch reproduction, offline VM and placement tests, register indices and group bounds passed. Hardware execution pending.

- Require round=14 probe=1. Each tuple lists idle and PRIME separately. CHA selectors 0x27,0x20,0x21,0x22 count cycles, arbitration requests, inflight level and return conflicts for CHC0. CHC selectors 5,6,3,4 count cycles, requests, TA address starvation and TA data starvation (navi10_enum.h 14772–93). TA starvation is client specific. The CHA line has no CHC status sample. Only use chc_status on the four CHC lines.
- Reject dead cycle controls or mismatched selectors. Identical quadrants can alias. Do not sum them until independence is demonstrated. Positive cycle counts alone cannot validate a particular event.
- Rising requests and sustained inflight activity with return conflicts prioritize the response path. New GCEA_ERR_STATUS bits warrant response and parity decoding. A CHC request increase with flat CHA signals calls for a matched reference before assigning direction or loss. All zero requests despite pending growth require counter coverage checks first.
- GCEA_SDP_ENABLE, XBR limits, SDP response credits and CID-to-group/VC maps are one indexed view. A reset value alone is insufficient reason to write them. Require an equivalent reference capture for comparison. No working PRIME or ring yet.

## Round 13 · Local firmware trial and walker comparison

[Decision tree and evidence](round13.md) · [Patch](round13-walker.patch) · [Register comparison](round13-diff.csv) · [Build log](round13-build.log).

The observed 136-cycle preparation sample lacks the matched idle window. The available log format and live build identity do not validate round 12. Healthy BC-250 also reports GCVM_L2_STATUS=1. Keep the init-wedge branch open. CHC rises during PRIME. One XACK cannot identify a memory walk. No directly observed walker configuration difference justifies replay. New opt-in local PFP or PFP/CE/ME placement tests dependence on the GART path while retaining the original GTT control. Build and offline checks passed. Hardware results pending.

## Round 12 · Matched idle baseline

[Journal extract](round11-abc-extract.log) · [Analysis and decision tree](round12-idle.md) · [Patch](round12-idle.patch) · [Build log](round12-build.log) · [Offline test](round12-test.py).

The three instrumented round-11 attempts timed out. The pre-PRIME samples already show GCVM_L2_STATUS=1 and full GRBM UTCL2 busy for 137, 137 and 972 cycles. CHC pending rose 0/0/2 on all three. GCVM selector 0 matched elapsed cycles. Selector 90 was zero throughout. Only GL2C instance 0 had live cycle evidence. The HDP helper skipped on this APU and engine 17 ACK was already high. Visibility remains unresolved. Round 12 adds lane controls, matched polling without PRIME and four phase snapshots. Hardware data pending. Earlier boot notes below are historical.

## Boot [REDACTED_UUID] · discovery only

Kernel 6.19.10-300.fc44.x86_64. At 19.361 s automatic amdgpu probe failed the IP discovery signature check (-22). PCI 1002:13fd remains unbound. Module state live, refcount zero, discovery=-1. This is earlier than GMC. No experimental load or PRIME measurement. PCI runtime active alone cannot establish GC readiness.

The installed 1104-byte discovery file has the expected 0x28211407 signature, binary checksum 0x50ac and matching IPDS, GC and HARV table sums 0x48dc, 0x023f and 0x0131. CE, ME, PFP, MEC and RLC XZ integrity checks passed. These checks cover file integrity only. The default probe uses memory for CHIP_IP_DISCOVERY (amdgpu_discovery.c 447–514), so its error does not implicate the installed file. The previously observed GC access failure remains a separate prerequisite.

## Round 11 · Cold-boot crash before PRIME

The operator reported aper_base=0xffffffff000000, fb_loc=0xffffff000000, walk=-22 and the PDE BUG_ON at the former gmc_v10_0.c line 483. GC returned all ones before power-up. Warm retention hid the failure. No A/B/C result came from that boot. The offset workaround alone left FB placement exposed. The hardened build bypasses both early GC getters, validates UMA, root and scratch, and checks FB readback at hub enable.

[Cold-start audit and run matrix](round11-cold-audit.md) · [Patch](round11-cold.patch) · [Hardened module](/home/user/.cache/4700s-round4.XBDwQHE5/round11-cold.ko) · [Runner](run-round11-cold.sh). Offline build and mocks passed. The first unprepared run verified software geometry, then stopped at FB readback. The linked direct cold runner is retired.

Treat historical full-window all-ones captures, including the initial L2 dump, as potentially inaccessible until a powered read confirms them. Separate BAR0 CPU mapping failures from GC register access. Powered CC=0xffff0000 and TCC=0xffffff00 with distinct USER values remain separate observations. The four banked WGP writes still establish writability. Single masks containing ones do not establish power state or fusing.

### Boot cd505a95 · preflight correction

The [saved journal](round11-[REDACTED_UUID]-A.log.before) records a boot probe at 18.326 s. Invalid IP discovery signature led to -22 and probe exit. The first runner stopped before insmod. In amdgpu_device.c 4753 and 2859, discovery runs during ip_early_init, before ip_init at 4901 and GMC software setup. This check alone cannot establish GC readiness. The runner now accepts that exact eight-line sequence once and still rejects partial probes, repeated probes or prior 4700S diagnostics. The direct cold-start method is superseded below.

### Excluded boots and revised comparison criteria

- [[REDACTED_UUID]](round11-[REDACTED_UUID]-A.log) at 331.231–331.233 s passed UMA, root=PA=0x46fe00000, scratch=0x46ffef000. BASE, TOP and OFFSET all returned 0xffffffff. GMC failed with -EIO before PRIME. Hub 0 flush timeout followed the teardown MODE1 reset. The earlier plymouth warnings predate this probe. No PDE BUG appears in this capture.
- cfa2e72ec2cb40cdabe106f34b3af80b is a separate operator report. Unprepared insertion oopsed in get_vm_pde and left the module Loading. Binary identity unverified. Discard this boot for comparison. No forced unload.
- The operator reports that platform power state persists across warm reloads and requires prior initialization each boot. A discovery-only failure does not certify that state. Exclude all unprepared runs. Compare warm A/B/C only under matched, verified initialization, with the same module hash, recorded boot ID, reset history and successful FB readback on every attempt. Treat a new boot as a new series. No valid A/B/C result yet.
- [Readiness diagnostic](round11-ready.patch) adds a bounded pre-write observation of GC framebuffer fields, GRBM and GCVM status. It cannot establish platform power state by itself. A timeout is a precondition failure.

## Round 11 · VMID0 visibility and translation

**Correction.** The operator traced the apparent GL2C zeros to truncated output. GL2C[0], GL2A configuration and clock windows match the reference. Retire configuration replay. The observed signature is CPG sent 4, XACK 1, XNACK 0, GL2C requests zero across 0–15 and GL2A destinations 0–7 zero. Visibility of the individual counters still matters.

[Round 11 decode, run matrix and decision tree](round11-vm.md) · [Patch against round 10](round11-vm.patch) · **Superseded round11.ko exposed the cold-boot BUG. Use round11-cold.ko above** · [Build log](round11-build.log).

Both captures show VMID0 invalidation on GART engine 17. Engine 0 on the 4700S has the header default request. VMID0 uses a flat GART. A stale leaf translation or late CPU store remains plausible. Test prime_vm_mode=1, 2 and 3 with prime_tcc_trial=0 and prime_gl2_mode=1 held fixed. The two direct McVmL2 counters are segment 1. Only selector 90 has a confirmed semantic label in the checked AMD sources. Unnamed offsets and raw selector values have no inferred meanings. Snapshot CHC_STATUS at 0x2dc1 on both sides of preparation and PRIME. Its archived 0x800 decodes to two requests pending from L2.

Offline Kbuild succeeded for 6.19.10-300.fc44.x86_64. GCC 16.2.1 vs kernel 16.0.1. Kbuild skipped BTF without vmlinux. Both the patch applied to round 10 and the isolated build input match working-source SHA-256 b2eee07b9b134a38510585a84e0a15440e8dc8ef5a1b9183d8cb3023df4b9168. Mock tests checked modes 1–3, callback choice, 64-bit count assembly, CHC decoding and separate log lines. Hardware results pending.

## Round 10 · archived

The GL2 register [decode](round10-decode.md), [patch](round10-gl2.patch), [module](/home/user/.cache/4700s-round4.XBDwQHE5/round10.ko) and [build log](round10-build.log) are retained for reproducibility. Use survey mode only in round 11. The reference-like index 0 capture was valid. TCC writes in round 9 did not persist. Keep the TCC trial off.

## Round 9 · previous test plan

**Operator result.** On all four SE/SH selections CC changed from 0xffff0000 to 0xffe00000, USER read zero and active WGP read 0x1f. That is 20 WGPs or 40 enumerated CUs. CC bits 20:16 are demonstrably writable. Enumeration does not prove execution. The operator identifies the initial all-inactive state as missing platform initialization. The capture establishes writability but does not identify the earlier writer. The operator also fixed the early UMA geometry check in gmc_v10_0.c using 0x460000000 and SZ_256M before FB_OFFSET is programmed. This patch leaves that change alone. PRIME still times out and probe returns -110.

**Why four retries.** gc_10_1_0_sh_mask.h:7093–7097 describes a generic 16-bit field. This profile implements five WGP slots per array. The old loop waited for all sixteen bits to clear. 0xffe00000 is exactly mmCC_GC_SHADER_ARRAY_CONFIG_DEFAULT (gc_10_1_0_default.h:1172). Its set bits 31:21 are outside the five-slot mask 0x001f0000. The headers give no per-bit write or latch semantics. There is no evidence for a multi-step unlock or a need to clear those eleven bits. The patch preserves them and reports actual attempts for the valid CC and USER bits. It uses the selected CC readback before returning to the caller’s SE/SA selection. The old loop re-read CC after returning to full broadcast.

**Historical round 9 ranking, superseded by the failed TCC trial.** This is the best single configuration test given writable CC, a completely disabled reported TCC domain and PRIME-associated GL2A activity. Confidence in causation remains limited. The original slot-0 zero lacked a CYCLE control and the later sweep skipped every slot. XACK has no request ID. The precise loss point is unknown. Rank 2 is counter visibility, indexing and clocks. Rank 3 is steering or downstream response, conditional on live counters. Both steering words already match the Cyan golden values.

**Encoding.** GC segment 1 offsets 0x500a/0x500b (gc_10_1_0_offset.h:9927–9930) have matching fields per gc_10_1_0_sh_mask.h:35435–35443. Bits 31:16 disable slots 0–15. Bits 15:8 disable 16–23. Bits 7:0 are undescribed. Both generic defaults are zero (gc_10_1_0_default.h:4997–4998). No GC10.1 access attribute establishes writability. The driver uses 16 GL2C slots and four GL2A instances from the supplied v1 discovery profile (amdgpu_discovery.c:1655 and bc250-ip-discovery.json:700,714). The 24-bit encoding is capacity. Independent physical availability on 13fd is still unmeasured.

**Patch and trial.** [Incremental patch](round9-tcc.patch) targets the operator’s CC-enabled baseline, SHA-256 fed49e72fb6d0801162af746291ad2343d3d455c7d9f2a7c55a46ed445ecf9fb. The edited working source already includes it. Run the existing configuration with only the following options changed. Use separate comparable cold starts. The test leaves the TCC value in place through initialization and does not undo it on unload. A warm reload can inherit it. No persistent firmware or boot settings are changed.

| Order | prime_tcc_trial | prime_gl2a_upper | Purpose |
|---|---|---|---|
| A | 0 | 0 | CC-enabled baseline, unchanged TCC, destinations 0–3 |
| B | 1 | 0 | Same bank, one TCC write at constants initialization |
| C | 1 | 1 | If B reaches PRIME and needs localization, destinations 4–7 |
| D | 0 | 1 | Upper-bank baseline if needed, verify initial mask |
| Repeat | 0 then 1 | 0 | Confirm any change in PRIME with matching cold-start masks |

The trial requires 13fd, GC 10.1.3, non-VF, nc=16, hw=0xffffff00 and USER=0. It writes hw & ~0xffff0000 = 0x0000ff00 once per qualifying initialization, preserving bits 15:0. The proposed 0x0000ffff would also set undocumented low bits. No TCC USER writes. Immediate and pre-PRIME reads independently update the mask from HW | USER. Expected mask=0xff0000 and gl2c_enabled=0xffff, eligible_slots=16. The preprime target is a computed candidate only. Check wrote=1 at constants. The trial may expose unusable hardware or hang the probe. Stop on instability. A cold baseline with trial=0 is the rollback check.

### Round 9 decision tree

1. Check CC valid bits, nc, raw TCC and wrote. A changed initial word or skipped guard invalidates the A/B comparison. If readback is unchanged, record no observed effect, compare a matched reference and confirm access timing. Do not retry with broader fields. If only some bits stick, keep their exact indices and use only live enabled slots. If USER gains bits, trace its writer. If unrelated bits change, discontinue the trial.
2. If the constants readback changes but preprime reverts, bracket RLC resume with read-only snapshots and identify the first transition. If PRIME is never reached, collect the first failing stage. If either bank skips measurement or lacks an enabled index, use validity checks below before interpreting zeros.
3. If PRIME succeeds only in the trial, confirm on another matched pair, then check ring progress, fences, IB and a bounded CU workload. If both succeed, isolate the shared CC changes and boot state. If only baseline succeeds, discontinue trial. If both fail, follow the controls and routing branches below.
4. GL2C CYCLE must be positive for each interpreted slot. Zero on every slot after an accepted write prioritizes selector readback, clock state and counter visibility. Mixed validity limits conclusions to validated slots. Check both GL2A banks separately. Only GL2A index 0 has historical positive CYCLE. Follow the four-way routing table and response branches below, including XNACK, credit and return-data cases. Compare changes against baseline rather than summing separate boots.
5. Capture both log prefixes plus the final probe and first error. Timeout snapshots are CPG_UTCL1_STATUS 0x1f54, CP_STALLED_STAT3 0x0f3c, TCI_STATUS 0x1901 and GCVM_L2_STATUS 0x15e3. Use the existing status decode below. The per-slot counters are REQ/CYCLE/DRAM credit stall/RETURN_DATA. GL2A SELECTs 0x3b90/92/94/95 count events 3–6 or 7–10 decimal (gc_10_1_0_offset.h:9001–9011). One PRIME per attempt.


**Offline verification.** The [round 9 module](/home/user/.cache/4700s-round4.XBDwQHE5/round9.ko) linked for 6.19.10-300.fc44.x86_64 with both options present. [Build log](round9-build.log). GCC 16.2.1 versus kernel GCC 16.0.1. BTF generation skipped for lack of vmlinux. The patch applied cleanly and reproduced the compiled source SHA-256 485667c0847b6ccf2d99b63ff29c7c48ff7ee75478849819615d12a4d28799ad. A C mock of the extracted TCC helper checked 128 input combinations, an ignored write and all 65,536 low-field masks. See round 10 for operator results.

## Round 8 · WGP banking and TCC decoding

[Increment from round 7](round8-from-r7.patch) or [cumulative from working-tree round 4](round8-from-r4.patch). Both patches reproduce the isolated build source. The added diagnostic runs after RLC resume before CP resume, holds grbm_idx_mutex, and only writes the selector. No changes to CC or USER. The [first run](round8-20261221-013515-bank0.log) showed zero GRBM_GFX_INDEX readback even after nonzero requests. The final patch restores all-broadcast explicitly in both diagnostic loops as upstream does in get_cu_info.

GC 10.1 offsets (gc_10_1_0_offset.h lines 2341–2344, 7433–7434) are CC 0x100f and USER 0x1010 on base 0, index 0x2200 on base 1. gc_10_1_0_sh_mask.h lines 7093–7097 place both INACTIVE_WGPS fields at 31:16, mask 0xffff0000, shift 16. Lines 27814–27825 put SE at 23:16 and SA at 15:8. Instance broadcast writes is bit 30. [Upstream selector](https://codebrowser.dev/linux/linux/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c.html#5056) and [CU loop](https://codebrowser.dev/linux/linux/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c.html#10146) set SE and SA explicitly and pass instance 0xffffffff. [Bitmap calculation](https://codebrowser.dev/linux/linux/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c.html#10079) yields valid & ~(CC_inactive | USER_inactive). No all-ones WGP fallback was found in the examined AMDGPU sources. GC10.3's separate disabled-SA skip does not apply here. On the 10-CU-per-array profile, valid=0x1f. CC_inactive=0xffff guarantees zero active WGPs for all USER values.

TCC is global. gc_10_1_0_sh_mask.h lines 35435–35438 and [upstream TCC decode](https://codebrowser.dev/linux/linux/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c.html#5321) map bits 31:16 to TCC[15:0] and 15:8 to TCC[23:16]. Raw 0xffffff00 yields 0xffff | (0xff << 16) = 0xffffff. Raw bits 7:0 are outside both fields. The [reference report](/home/user/ai-projects/amd-4700s-research/logs/live-bios/bc250-live-cu-bitmap-2026-12-06.md) gives four CU bitmaps of 0x3f, equivalent to three active WGP pairs each. It supplies no TCC register value.

[Final warm test](round8-20261221-013604-bank0.log) repeated all eight selections. Both modes on SE0/1 × SH0/1 returned CC=0xffff0000, USER=0, active=0, index readback=0. Seven nonzero requested selectors read as zero. Neither successful bank switching nor failed selection follows from these reads alone. A known bank-varying read-only control is needed. Both probes ended in -110 with three IRQ teardown warnings apiece.

## Round 7

[Corrected run](round7-20261221-013101-bank0.log) and [cumulative patch against round 4](round7-stalls.patch). The [first run](round7-20261221-013018-bank0.log) carried PRIME counts into destination 0. Resetting after selecting index 0 corrected that. Before PRIME, GL2A[0] was busy for 0 of 53,613,955 cycles. During PRIME it was busy for 53,616,319 of 53,616,876. After timeout, all eight successive 500 μs samples had busy equal to cycle (252,442–256,186), with zero REQ_STALL and RTN_STALL for each sampled destination. These samples test sustained stalls after timeout. They cannot exclude transient stalls during PRIME or establish that a specific destination was selected. This weakens the sustained per-destination backpressure hypothesis. Counter slots 2 and 3 lack a positive event control.

These three earlier probes timed out with -110 and three amdgpu_irq_put warnings each. The new CC experiment below the introduction supersedes the earlier interpretation of the masks.

## Mask origin and baseline, round 6

[Warm probe](round6-20261221-012921-bank0.log) and [patch against round 4](round6-phase.patch). At entry to gfx_v10_0_hw_init, after its GRBM reset, after golden programming, and after constants initialization, GRBM index 0 returned the same values. TCC hardware/user = 0xffffff00/0, WGP hardware/user = 0xffff0000/0, RB hardware/user = 0/0, GB_ADDR_CONFIG = 0x44 and GCVM_L2_STATUS = 1. The indexed WGP loop separately confirmed 0xffff inactive on each SE/SH. This excludes those initialization steps as the first source of the masks in this warm probe. Earlier setup, retained state and power-on configuration remain unresolved.

In gc_10_1_0_default.h lines 1172 and 4997, the generic defaults are WGP 0xffe00000 and TCC 0. Bits 16–20 of the WGP word differ, precisely the five WGP slots per array in this profile. The driver’s cached TCC mask controls counter coverage and is exposed by amdgpu_kms.c. Changing the cached number alone cannot demonstrate cache activation.

An equal 50,000-iteration pre-PRIME poll measured GL2A[0] 53,624,950 cycles, zero busy, CP XACK/XNACK 0/0. PRIME measured 53,901,255 cycles, 53,900,699 busy, XACK/XNACK 1/0. The activity is tightly associated with PRIME. GCVM_L2_STATUS bit 0 already read one at index 0 before PRIME, so it cannot serve as a new-fault indicator. Other indices have zero CYCLE and remain unvalidated.

## Hardware results, rounds 4–5, 2026-12-21

[Lower bank](round4-20261221-012435-bank0.log), [upper bank](round4-20261221-012448-bank1.log) and [control](round5-20261221-012552-bank0.log) were separate warm probes on kernel 6.19.10-300.fc44.x86_64, same boot. All reached PRIME, op=2, primed=0 after 50000 iterations, XACK=1, XNACK=0, CPF stall=0. CPG_UTCL1_STATUS, CP_STALLED_STAT3 and TCI_STATUS were zero. GCVM_L2_STATUS bit 0 (L2_BUSY) was set at timeout and already set before PRIME in the control. Each probe failed with -110 and three amdgpu_irq_put warnings during teardown. The GPU remained unbound. No CU execution test was possible.

**No GL2C instance was sampled.** All 16 discovery slots were excluded by the 24-bit driver mask 0xffffff. The [control patch](round5-control.patch) against round 4 splits the original register reads, repeats them at PRIME, and substitutes GL2A CYCLE and BUSY for two request events. Both times, GC 10.1.3 reported CGTS_TCC_DISABLE (0x500a) = 0xffffff00 and CGTS_USER_TCC_DISABLE (0x500b) = 0. gfx_v10_0_get_tcc_info takes bits 31–16 as the low 16 disable bits and bits 15–8 as the upper eight. The hardware register accounts for the entire mask.

All four GL2A indices reported zero requests to destinations 0–7 across the two banks. Control index 0 counted 53,894,331 cycles and 53,893,773 busy cycles (99.999%). Indices 1–3 counted zero cycles, leaving their request results unvalidated. Busy time alone cannot identify the client. All 434 window words were identical across all three captures. Both steering words read 0x21302130 and 0x50ac read 0x10000100, satisfying the Cyan golden checks. The saved BC-250 dump lacks the TCC mask and steering windows.

Round 6 supplies the idle comparison. Round 9 introduces an opt-in TCC test. The [control module](/home/user/.cache/4700s-round4.XBDwQHE5/round5.ko) was built in isolation. The main source remains at round 4.

## Prior reasoning

Pass A produced one CPG translation acknowledgement during the failed PRIME. The event has no request ID or address. It cannot establish that all four earlier TCIU reads translated, or even that the acknowledgement belonged to PRIME. The four reads and the acknowledgement came from separate windows. A zero on GL2C instance 0 leaves other instances unobserved. The round 4 patch measures all enabled cache instances in the same window and pairs requests with a cycle control on each.

## Evidence ledger

| Run | Evidence | Interpretation |
|---|---|---|
| Baseline | 2 SE × 2 SA × 10 CU slots. Active bitmap empty on 13fd. The 24-CU boot was 13fe. CP_STAT 0x8c028000, read pointer 0, write pointer 0x600, first fence incomplete. | Enumeration and CU execution are independent. |
| CPU mapping | BAR0 returned all ones at sampled GART entries. With the verified 256 MiB UMA aperture, 195 firmware pages and two ring pages matched DMA addresses and flags. UMA firmware copies also read back correctly. Both configurations timed out. | CPU readback succeeds. GPU fetch completion is unproven. |
| Routing changes | Operator reports different pre-enable CPF/GRBM state after combined changes, including APT=2, TOM2=4:70000001, FB_TOP=46f. Invalidation completed. PRIME bit 5 stayed clear through 50,000 one-microsecond delays. | No single register has been isolated as causal. Poll loop overhead extends wall time. |
| First counters | CPG TCIU sent 4, PFP miss 0, CPF TCIU sent 0, GL2C[0] read 0, return data 0. Replaying the 16-instance credit sequence did not change results. | GRBM instance IDs differ from GFXHUB client IDs. The three fields map to GCEA SDP credit state. Four CPG events do not prove four demand misses. |
| Pass A | XACK 1, XNACK 0, CPF GFX UTCL1 stall 0, GL2C[0] request 0, DRAM credit stall 0, PRIME timeout. | CPF stall is a different event from CPG translation stall. No DRAM stall was observed on the sampled instance. |
| Round 4 | Both banks timed out. All GL2C instances skipped. | Keep captures separate by boot, module build and PRIME attempt. |

## Patch and collection

The original [round 4 patch](round4-prime.patch) is historical. Round 11 is applied to the working source. Use the round 11 instructions above.

Use the existing test setup with these parameter choices. Each load executes the original single PRIME attempt at its existing location before the PFP jump table.

| Run | Module option | Each GL2A instance, selectors 0 through 3 |
|---|---|---|
| A | `prime_gl2a_upper=0` (default) | 0x03, 0x04, 0x05, 0x06 for destinations 0–3 |
| B | `prime_gl2a_upper=1` | 0x07, 0x08, 0x09, 0x0a for destinations 4–7 |

Collect `4700S perf:` and `4700S prime:` together, including the topology line, each indexed line, status and all segment rows. Preserve the boot and attempt boundaries. The two banks are separate observations. Do not sum them as one transaction trace.

- CPG0/1 count XACK/XNACK (0x41/0x42). CPF0 counts GFX UTCL1 translation stall (0x13).
- Each enabled GL2C counts REQ, CYCLE, EA_RDREQ_DRAM_CREDIT_STALL and RETURN_DATA (0x03, 0x01, 0x5c, 0x7c). Physical index numbers are preserved across holes in tcc_disabled_mask.
- Each GL2A has four counters with nonuniform SELECT spacing. The helper uses the named registers. Four arbiters and 16 GL2C slots are advertised by the saved GC v1.1 table. This is profile metadata. Actual implemented and enabled instances require validation. An unavailable or incompatible GC table yields gl2a=0. Unexpected counts above four arbiters or 64 cache slots skip instrumentation.
- One global stop and sample freezes the counters. On timeout the four status words are captured before iterating the banks. Split 64-bit counts are read before reset, then selectors and monitor control are restored and GRBM returns to all-broadcast. An occupied monitor skips collection and leaves PRIME intact.
- A measured timeout logs segment 1 with SE=SA=instance=0, including zero values. Each row begins with its first DWORD offset, followed by up to eight successive words. The inclusive ranges 0x2d00–0x2e80 and 0x50a0–0x50d0 comprise 434 words in 56 rows. These snapshots follow the timed measurement. Unnamed offsets and all-ones returns have unknown meaning. A disabled instance 0 weakens the indexed snapshot even when other instances count. Busy-monitor and allocation failures still report timeout status.

## Decision tree

Apply the first applicable validity check, then combine the translation, routing and response branches. All event numbers below are selector values for accumulation mode. Save the original event set and restore selectors after each measurement. Each comparison changes one variable.

### 1. Establish validity and attribution

| Observation | Next action |
|---|---|
| No PRIME line or partial output | Check the 13fd direct-load path, build ID and full kernel log. Separate multiple probe attempts. Recover missing rows before drawing conclusions. |
| Monitor skipped | Check the printed control word, topology and allocation. Retry in an idle profiling window. Preserve other owners' samples. |
| Zero GL2C count, all disabled, duplicate index, missing enabled index or gl2a=0 | Reconcile the discovery table, mask and logged index set. Missing domains remain unknown. Compare the saved v1.1 table with the actual profile. |
| Any GL2C cycle zero, all ones or otherwise implausible | Treat that instance as unvalidated. Compare SELECT readback and index selection. Repeat with GL2C0=CYCLE 0x01 and GL2C1=REQ 0x03 to distinguish counter-slot failure. Check the clock snapshot. |
| All GL2A events zero or all arbiters identical | Validate arbiter visibility by assigning GL2A0=CYCLE 0x01 and GL2A1=BUSY 0x02 on each instance. Repeat each missing destination with a validated slot. Check for aliased instance reads. |
| PRIME succeeds | Reproduce on a second load, then use the existing ring, IB, fence and shader checks. A successful PRIME alone establishes only the cache status transition. |
| Inconsistent passes, counts with no apparent source, or large background counts | Compare matched idle and PRIME windows at the same initialization point. Keep clocks, bank and duration fixed. Repeat CPG0=TCIU sent 0x32, CPG1=PFP miss 0x45. Check CPG1 with ALWAYS_COUNT 0x00 if needed. Avoid attributing background events to PRIME. |

### 2. Translation and CP status

- Decode CPG_UTCL1_STATUS (0x1f54) bits 0/1/2 as fault/retry/PRT. ID fields occupy bits 13:8, 21:16 and 29:24. A fault, retry or XNACK prioritizes VMID0, PTE address and permissions. Correlate fault address and CID with the actual firmware buffer. GC10.1 uses a dummy GFXHUB fault-status read before the real read. The driver IRQ handler may already have cleared a fault.
- CP_STALLED_STAT3 (0x0f3c) bits 14/15 indicate TCIU free/tag waits, 18/19 UTCL2IU free/tag waits and 20 UTCL1 translation wait. Sample CPG 0x2c/0x2d for TCIU, 0x2e/0x2f for UTCL2IU, or 0x30/0x32 for translation stall versus sent. A zero end-state cannot exclude earlier stalls.
- TCI_STATUS (0x1901) bit 0 is TCI busy. GCVM_L2_STATUS (0x15e3) bit 0 is VM L2 busy, bits 16:1 reflect context activity and 21:17 cache parity flags. Persistent busy with no progress merits matched snapshots and comparison of TCI_CNTL_1/2 at 0x1902/0x1903. Parity flags take priority over routing hypotheses.
- XACK and XNACK together indicate mixed responses. XACK alone permits downstream analysis. Neither event can occur on a translation-cache hit that requires no observed handshake. A zero/zero pair with persistent translation stalls warrants CPG 0x30/0x32 and GRBM_STATUS2 pending/busy checks. A zero/zero pair with no stalls warrants a counter control and a no-PRIME baseline.

### 3. Routing, after both arbiter banks and positive controls

| GL2A destination activity | GL2C requests | Next action |
|---|---|---|
| Present | Present | Identify active physical cache indices. A nonzero index above 0 explains limited initial coverage if 0 stays quiet. Correlate each arbiter and destination across repetitions. Continue to response tests. |
| Present | Absent | Check GL2A REQ_STALL_GL2C[d] = 0x1b+d and RTN_STALL_GL2C[d] = 0x23+d. Compare indexed steering, cache controls and clock state. Verify whether the request event counts attempts or acceptances before asserting loss. |
| Absent | Present | Check GL2A event liveness and both banks, then compare GL2C0=READ 0x06 and GL2C1=GL2A_LEVEL 0x7f. Consider other traffic, unmapped event semantics or another route. |
| Absent | Absent | Re-establish PRIME-specific CPG activity in the same conditions. If TCIU sent is zero, examine PRIME generation and validated CPG counting. If positive, compare translation stalls, TCI busy, free/tag stalls, and CP GUS_READ_REQUEST_SENT 0x23. Do not infer a lost transaction solely from zero sampled downstream events. |

### 4. Response and configuration branches

| Observation | Next action |
|---|---|
| Requests and return data, PRIME still clear | Compare attributed traffic against idle, then CPG PFP hit/miss 0x44/0x45 and GL2A return stalls. Check the PRIME completion bit and position relative to normal GFX10 initialization. |
| Requests, no data, DRAM credit stalls | Compare GL2C EA_RDREQ_DRAM 0x5e, IO/GMI/DRAM credit stalls 0x5a/0x5b/0x5c, GCEA_ERR_STATUS 0x14be and GCEA_GL2C_XBR_CREDITS 0x14ba against the same indexed reference view. A stall indicates backpressure. |
| Requests, no data, no observed credit stalls | Distinguish read traffic, hits, misses and downstream requests with GL2C 0x06/0x22/0x23/0x5e. For misses, follow with RETURN_ACK 0x7b, RETURN_DATA 0x7c, EA_RDRET_NACK 0x7d and READ_RETURN_TIMEOUT 0x73. A NACK is stronger evidence of a negative response than a timeout. |
| Returns or stalls without requests, or both data and NACKs | Check for pre-existing outstanding transactions, unrelated clients, counter aliasing or different event populations. Compare deltas in matched windows before assigning a cause. |
| Confirmed configuration divergence | First verify the same IP, topology, initialization phase, register bank and writable masks. Compare before and after the driver's existing Cyan golden sequence. Restore only a verified missing driver-owned field via its existing masked initialization path, one change per run. Never infer a control value from a status bit or an omitted word. |
| Routing and clock fields agree | Keep configuration fixed. Prioritize client attribution, counter coverage, return-path events and the custom PRIME ordering. |

## GL2A hypothesis and reference comparison

AMD PAL describes GL2A as a global arbiter with an implementation-dependent number of instances. The Navi10 enum provides eight request destinations per arbiter with corresponding request and return stalls. The steering fields reference quadrants and channels. This supports an arbitration path. It does not establish that every CP prime, page-table walk or memory client must traverse a measured GL2A event. Destination d is an event label within an arbiter. The eight labels alone cannot identify 16 global physical cache indices. Report (arbiter, destination) and GL2C physical index independently. [AMD PAL counter topology](https://github.com/GPUOpen-Drivers/pal/blob/dev/src/core/hw/gfxip/gfx9/gfx9PerfCtrInfo.cpp#L1041)

The [BC-250 capture](bc250-l2win-dump.txt) contains 160 readings from 0x15e0 through 0x1727. The [4700S capture](4700s-l2win-dump.txt) spans 0x15c0 through 0x1740 including an initial all-ones block. Both have **zero observations** in either requested segment-1 range. Every value below is a source expectation or comparison candidate. Actual BC-250 values are pending a matched segment-1 capture. Compare after the same golden initialization and at the same GRBM index. For a register with mask M, compare (observed XOR golden_data) AND M. Preserve unmasked bits.

| Offset | Candidate | Source comparison |
|---|---|---|
| 0x2e25/26 | GL2_PIPE_STEER_0/1 | Highest routing priority. Cyan data 0x21302130, mask 0x77707770 on each. Quadrants 0/1 and 2/3 respectively. |
| 0x2e20–24 | GL2A address matching, priority and return arbitration | ADDR_MATCH_MASK 0x2e21 has Cyan data 0xffffffcf, full mask. CTRL changes return timer/burst behavior. Collect the rest before inferring values. |
| 0x2e00–04, 0x2e0c | GL2C control, status and address matching | CTRL2 data 0x9402002f mask 0xfc02002f. CTRL3 data 0x00000188 mask 0x00002188. ADDR_MATCH_MASK 0xffffffcf. |
| 0x2d10, 0x2d90, 0x2d94 | GL1 and channel steering, VC5 | CH_PIPE_STEER data 0xd8d8d8d8, full mask. CH_VC5_ENABLE data 3 mask 3. These fields are separate from GL2 pipe steering. |
| 0x50ac–ae | GL2C and GL2A clocks | GL2C clock data 0x10000100 mask 0x10000000. Compare effective bits, especially when cycle controls fail. No matching GL2A clock value in the Cyan table. |
| 0x50b0–b2, 0x50c3–c4 | CP, CPF, CPC, UTCL1 and GCEA clocks | Compare correlated changes with counter liveness and busy state. GCUTCL2 clock 0x5adc lies outside these ranges. |

Linux itself programs the Cyan steering and cache fields for GC 10.1.3/4. The earlier PSP-configuration hypothesis remains unproven. A discrepancy after initialization cannot identify the writer. Compare matched pre/post snapshots before assigning ownership.

### Matched reference evidence

I compared the 168 entries in the second 4700S block with the 160 BC-250 entries by DWORD offset. Of 150 explicitly shared offsets, 126 agree and 24 differ. A further 28 occur on only one side. Omission is unknown because the captures suppress zero values. These snapshots predate the routing experiments, as shown by 4700S FB_TOP=0x470 in the capture versus 0x46f in round 1.

| Offset | 4700S | BC-250 | Consequence for round 4 |
|---|---|---|---|
| 0x15e0 / 0x15e2 | 0x80e01 / 0x80130009 | 0x80e01 / 0x80130009 | VM L2 control and control 3 match. Neither identifies a data-cache slice. |
| 0x1620 | 0x007ffe01 | 0x007ffe01 | VMID0 control matches. The 15 other context-control differences concern other VMIDs. |
| 0x1654 / 0x1666 | 0x00f80001 / 0x00010001 | 0x00f80001 / 0x00010001 | Invalidation engine 17 shows matching VMID0 request and acknowledgement snapshots. |
| 0x168b / 0x168c | 0x6fe00001 / 4 | 0x6fe00001 / 4 | Same encoded context-0 page-table root. Table contents and access remain independent questions. |
| 0x16cb | 0x1ffff | 0x1ffff | Same low word of the GART end page. |
| 0x170b / 0x1716 | 0x460 / 0xfffff | 0x450 / 0x46f | Physical FB offset and local-memory end differ. Interpret using each board's map. |
| 0x1720 / 0x1721 / 0x1726 | 0x460 / 0x470 / 0x11c00 | 0xf400 / 0xf41f / 0x3d07ff | Different GPU-visible FB placements and sizes. Reconcile addresses before comparing route-dependent events. |

For the new capture, the exact masked source checks are `(word[0x2e25] & 0x77707770) == 0x21302130` and the same for 0x2e26. The mask leaves pipe 0 in each quadrant untouched. If these checks pass but raw steering words differ, isolate the unmasked fields before inferring a missing initialization step. For 0x50ac the table enforces only bit 28. A low-byte difference cannot establish that the driver missed that write.

## Source and verification record

- [Cyan golden table](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c:3583), [IP selection](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c:3980), [masked update semantics](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/soc15.c:483).
- [Discovery layout](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/discovery.h:177), [GL2C count](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/amdgpu_discovery.c:1655), [reference profile](/home/user/ai-projects/amd-4700s-research/logs/bc250-ip-discovery.json:700).
- [GL2A destinations](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/navi10_enum.h:15531), [GL2C events](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/navi10_enum.h:15296), [CPG events](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/navi10_enum.h:15877), [CPF events](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/navi10_enum.h:15937).
- [Counter offsets](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/asic_reg/gc/gc_10_1_0_offset.h:8989), [steering fields](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/asic_reg/gc/gc_10_1_0_sh_mask.h:29956), [clock fields](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/../include/asic_reg/gc/gc_10_1_0_sh_mask.h:38711), [fault status handling](/home/user/ai-projects/amd-4700s-research/research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/amdgpu/gmc_v10_0.c:149).
- Applied the standalone patch to a clean Pass A copy and compared the resulting bytes with the edited and built files. Kernel object compiled and the [isolated module](/home/user/.cache/4700s-round4.XBDwQHE5/round4.ko) linked for 6.19.10-300.fc44.x86_64. GCC 16.2.1 versus kernel GCC 16.0.1. Kbuild skipped BTF because vmlinux was unavailable. [Build log](/home/user/.cache/4700s-round4.XBDwQHE5/build.log)
- Sixteen simulated runs exercised both banks, busy monitor, timeout, success, split 64-bit reads, selector restoration, index holes and the full window lengths. Simulation cannot verify device-specific event semantics or the hardware response to the extended reads.

## Round 104 · Single-CU request

[Round 104](ROUND104.md) takes priority over the unrun Round 103 no-store test. Two jobs finished. The second returned SIMD2 and tripped the placement check. [Round 105](ROUND105.md) accepted all SIMD IDs on SE0 SA0 WGP0 and passed four serial jobs, 128/128 results and clean shutdown.
