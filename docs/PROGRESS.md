### Dec 15 — cross-referenced 4700S/BC DRIVER_ENTRIES to the PSPSMC mailbox

Followed the `0x03b10700` literal to code references in the corrected little-endian Ghidra imports. Both the 4700S C0A and BC P5 `DRIVER_ENTRIES` modules contain helper code that requests mapping a 0x20-byte window at that SMN base via SVC `0x7d`, clear status at `+4`, write parameter/data at `+0`, write message ID at `+0x18`, poll for completion, and optionally return the data word. These are the same global mailbox locations used by the related 4800S SVC 0x28 bootloader path. Direct callers recovered in both target modules send IDs `0x03` and `0x10`; no call here proves message `0x0b` works, and this helper is not the SVC 0x28 handler nor an arbitrary SMN-write API. It materially confirms the target PSP payloads contain a code path for this mailbox layout while leaving GPU command support unresolved. Evidence and limits: `logs/driver-entries-analysis/target-pspsmc-mailbox-helper-2026-12-15.md`; Ghidra listings/decompilations are linked there. No hardware/firmware touched; BC-250 and Gemini folder untouched.

### Dec 15 — traced the related 4800S SVC 0x28 SMU-message path

Followed the TypeId 0x01 4800S bootloader's actual TBB entry for SVC 0x28: table byte 0xd4 → trampoline 0x44dc → route 0x499e. The route validates the result pointer and calls a generic wrapper that stages the message parameter, writes the message ID and parameter through an indirect SMN-backed mailbox (`0x03b10718`, `0x03b10700`), waits on `0x03b10704`, and reads a result word back. This matches the ABL's call shape (`r0=0x0b`, `r1=0`, `r2=result`) and makes the community label “send SMU message and get result” concrete for this related 4800S image. It is not proof of the 4700S receiver or SMU support, and it does not provide arbitrary SMN writes or replace the missing 4700S GPU startup code; the ABL already contains this conditional call on both platforms. Detailed route and limits: `logs/psp-4800s-svc28-pspsmc-transport-2026-12-15.md`; reproducible script/output: `scripts/trace_4800s_svc28_pspsmc.py`, `disassembly/psp-bootloader-4800s/4800s-pspsmc-svc28-trace.txt`. No hardware or firmware touched; BC-250 and Gemini folder untouched.

### Dec 15 — corrected endian and compared PSP DRIVER_ENTRIES payloads

The first 4700S Ghidra attempt used big-endian ARM and decoded only six exception-vector functions; that output was invalid and has been removed. Re-imported 4700S C0A and BC P5 `DRIVER_ENTRIES` with the archived BC analysis's ARM little-endian 32-bit v7 configuration. The 4700S payload yields 27,769 instructions / 588 functions / 435 SVCs; BC yields 27,814 / 593 / 451. Neither contains `svc #0x28`, so these external client-side driver-entry payloads do not directly implement the ABL graphics-mode SVC receiver. This does not rule out indirect callback registration and does not locate the receiver; no external type-1 PSP bootloader was found in the acquired images. The two payload versions differ substantially after an initially similar code region and should not be treated as interchangeable. Full method, hashes, output paths and caveats: `logs/driver-entries-analysis/driver-entries-svc28-corrected-2026-12-15.md`. The SVC receiver remains unresolved; no hardware, firmware, boot state, BC-250, or Gemini directory was touched.

### Dec 15 — reassessed Fedora USB failure against GRUB reports

Matched the owner's photo (`kernel_alloc:159: can't allocate kernel`, followed by `grub_cmd_initrd:260: you need to load the kernel first`) to the GRUB EFI allocation-failure class documented in current Bazzite guidance and Red Hat Bugzilla 2263643. Bazzite says disabling TPM resolves the matching `grub_memalign:552: out of memory` case most of the time; the Fedora issue tracks EFI GRUB allocator/verifier memory use on multiple systems, including 16 GB systems. Therefore this screenshot alone does not diagnose bad physical RAM; it failed before Linux started. Archived IFR has TPM settings in C06–C0A, while scanned C03 Setup IFR lacks those labels, so availability on the owner’s firmware is unresolved. This does not explain the distinct later no-video/fan-max condition. Added the source-backed caveats to the experiment plan and final report. Read-only research; no settings changed.

### Dec 15 — verified the Robin5.00 and 4700S C0A SMU keys reciprocally

Used the archived PSPTool parser and each ROM's certifying key to verify the exact local Robin5.00 type-8 SMU against both image chains. Robin5.00 verifies under the BC key and fails under 4700S C0A's; C0A verifies under its own key and fails under the BC key. This establishes a real signing-key incompatibility for these archived SMU files and strengthens, but does not prove, the public author's proposed explanation for the full-ROM transplant no-POST. The report's exact flashed-image digest and PSP failure trace are absent. Results/method/limits: `logs/robin5-smu-signature-crosscheck-2026-12-15.md`. Parser dependency installed only under `/tmp`; no firmware or hardware was touched.

### Dec 15 — cross-checked overlooked public whole-ROM transplant report

Found `TRAVAUX-2026-09-18.md` in the same pinned bullo95 repository; the previous status note had checked only its main journal and was incomplete. Its author reports a verified full BC-250 Robin5.00 BIOS write on a 4700S followed by no POST/network presence, and cites a separate 0.83 V GFX-labeled test-point reading. This weakens whole-image transplantation as a route but does not establish PSP rejection as the failure cause; the rail reading does not prove voltage/current at the GPU die. Archived and hashed the report, recorded the local Robin5.00 archive hash while noting the flashed image digest is unspecified, and corrected the status note and final report. Read-only source review; no hardware/firmware touched and Gemini folder left alone. Details: `logs/public-bullo95-full-bc-bios-test-crosscheck-2026-12-15.md`.

### Dec 15 — expanded exact wake-address scan across all archived SMUs

Added a second constant-propagation scanner that follows `movi`/shift/OR address construction as well as literal-loaded bases, then checked the BC handshake, post-ack, and GTS addresses across BC P5, all five distinct 4700S bodies (C03, C06, C07–C09, C0A, board-stock 046E), and 4800S. Each 4700S body resolves only four accesses in the target set, all to B034 inside the existing bit-2 settings-updater path; none resolves the BC timing word, post-ack stores, or GTS source/destination pair. 4800S has separate B008 and GTS-destination accesses but no BC request/ack handshake or source pair. This independently reinforces the known firmware gap while remaining a bounded static scan, not proof of physical absence or runtime behavior. Script, TSV, and limitations: `scripts/audit_exact_wake_address_dataflow.py`, `logs/xtensa/exact-wake-address-dataflow.tsv`, and `logs/xtensa/exact-wake-address-dataflow-2026-12-15.md`. Offline only; no board or firmware was touched.

### Dec 15 — corrected GTS source-address construction in offline wake candidates

A final review caught a real `+0x200` source-address error in the GTS timing-transfer fragment: the old base `0x0115ac00` plus load offsets `0x21c/0x220` would read `0x0115ae1c/0x0115ae20`. The BC P5 helper's literal at body offset `0x174bc` is `0x0115aa00`, so the correct effective source pair is `0x0115ac1c/0x0115ac20`; its destination is `0x0113ede4/e8`. Corrected the earlier 256-byte candidate and both current sideband-clear assembly variants, reassembled and independently decoded them with Ghidra, then regenerated the C03 and board-stock 046E offline bundles. The corrected payload/bundle hashes and exact evidence are recorded in `logs/wake-bundle-gts-source-address-correction-2026-12-15.md`. This only fixes the candidate's source address; it does not establish a valid GPU wake path. No hardware, firmware, BC-250 or Gemini directory was touched; artifacts remain offline-only and unsafe to execute. The cumulative SHA-256 manifest had 83 stale rows across 1,075 unique existing files; normalized it to one current hash per path and verified all entries.

### Dec 15 — rechecked the live Debian research SSD and its latest Codex session

Reconnected over the verified Tailscale SSH proxy and confirmed `/dev/sdc3` is still mounted read-only with Btrfs `rescue=nologreplay`. Rehashed remote `STATUS.md` (`a2a2e007…d7d2b9d`) and checked actual mtimes: the newest project artifact and newest saved Codex JSONL are both from Dec 11 at about 21:35 EET. The server status still records the combined C03 prep/gate test and says the BC credits/wake handshake have no verified host-accessible equivalent; it contains no later attempt. This is a read-only freshness check, not a new board test, and cannot rule out undocumented manual actions or establish current SPI state after the Dec 11 write/restart window. The Dec 7 AFU preceded that write. The Gemini directory was not accessed. Details: `logs/debian-ssd-and-codex-currentness-2026-12-15.md`.

### Dec 15 follow-up — recovered the archived Dec 11 post-write SPI readback

Connected to Debian through `ProxyCommand=tailscale nc` after direct SSH timed out. Confirmed the source Btrfs mount was read-only with `rescue=nologreplay`. Rehashed and copied only the Dec 11 `candidate.bin` and full-chip `after.bin` into `captures/dec11-gfxmode/`. Both are 16 MiB and SHA-256 `46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547`; local `cmp` confirms byte equality. Compared to the saved matching pre-write image, exactly 11 bytes differ, all within the APCB insertion/length/checksum area for selector `0x016A=1`. This independently reproduces the evidence that the candidate was written and read back on Dec 11, after the Dec 7 AFU attempt. It supplies no same-board post-write boot result and is not proof of the chip's current contents. The Debian copy is provenance-tracked in `captures/dec11-gfxmode/SOURCE.md`; `scripts/audit_gfxmode_apcb_record.py` verifies the captured pair against each other and the 11-byte reconstruction. Flash attribution is updated in `logs/gfxmode-apcb-flash-attribution-2026-12-14.md`. No remote file was modified, no board/register operation was made, and no Gemini directory was accessed. The BC-250 ping remained unavailable.

### Dec 15 — current remote recheck and report synchronization

Attempted to recheck the read-only Debian 4700S evidence mount over the user's Tailscale address. Tailscale reached `debian` (<TAILSCALE_IP>), but SSH port 22 timed out on two attempts, so no remote files were opened or changed and no newer evidence could be confirmed. A read-only Tailscale ping to the BC-250 address (<TAILSCALE_IP>) also timed out; no live BC command was sent. The attempt is recorded in `logs/remote-reference-recheck-2026-12-15.md`. Offline work continues from the preserved exports. Synchronized the 2026-12-15 PCB power reassessment into `FINAL_REPORT.md`: the GFX test point, reported voltage and populated 4+1 VRM evidence make total absence of GFX-related power provision less likely, but rail mapping/capacity and GPU operation remain unproven. No hardware, firmware, boot configuration, BC-250, or Gemini directory was modified.

### Dec 15 — rechecked public 4700S activation status

Verified the public 4700S journal's current `main` branch still resolves to pinned commit `c079280d0e7c427dde3429bfa2f77e53dcccff0e`. Its reported endpoint is still PCI/UMA exposure followed by nonresponsive GFX initialization; no successful compute/CU execution is reported. Current BC-250 software releases add Linux/runtime CU unlock and ROCm/Vulkan work for an already-working BC-250, not a 4700S wake path. This reinforces the separation between firmware exposure, powered GFX infrastructure, and usable CUs; it does not prove a permanent fuse. Added `logs/public-status-recheck-2026-12-15.md`. Read-only web/source review; no firmware download, hardware access, or Gemini-folder access.


### Dec 14 — searched for a 4700S boardview and new repair evidence

Searched exact board code `109-S04840-00C`, revision `1BA13-1.1`, and the GFX test-point label. No publicly accessible schematic/boardview surfaced. The EletrônicaBR measurement thread shows repeated requests for a boardview and its moderator points to restricted files; its related restricted BIOS page warns to check SoC/GDDR6 supply voltages for no-boot cases. A 2025 forum comment says a BIOS reflash changed symptoms but still gave no image, without enough details to match the owner's board or diagnose it. This adds no proof of GPU rail connectivity or BIOS failure cause. Recorded search scope and limits in `logs/public-4700s-boardview-search-2026-12-14.md`, `PCB_COMPARISON.md`, and `SOURCES.md`. No downloads, hardware access, or firmware changes.

### Dec 14 — found and blocked un-restored GPU writes in the C03 experiment runner

Static review of `scripts/run_c03_runtime_unlock.py` found two execution gaps that matter before any future board test: `--host-credit-loop` modifies 48 indexed GPU credit-register values but never restores them, and the wake payload changes the timing/request, post-ack, sideband, and GTS state without restoring those originals. Read-back verification was not rollback. The runner now rejects both the host credit loop and live wake-payload invocation before initializing the PCI mailbox. The playbook now labels Stage 4 disabled. A second code defect had the wake staging zero-fill check inverted; it now rejects nonzero original payload bytes, consistent with the artifact manifest. Also corrected a stale runner note: current C03 lower bound is `0x3104`; `0x3054` is from the public BC BIOS3 script. Offline code/docs only; no tests, hardware, firmware, BC-250, or Gemini directory touched. Details: `logs/c03-runtime-unlock-runner-2026-12-14.md`.

### Dec 14 — verified the public 4700S APCB image-E patch byte for byte

Pinned bullo95's journal at commit `c079280d0e7c427dde3429bfa2f77e53dcccff0e` and acquired its public base image D, image E, and later `now_20261004` SPI images into `originals/community-bullo95-4700s/` as untouched originals. Verified image E's SHA-256 against the journal. A reproducible full 16 MiB comparison of D→E found exactly six changed bytes, all in APCB: checksum plus MEMG activation/parameter tokens and the CBSG GNB parameter. The journal attributes to image E a successful POST and PCI/UMA exposure but unchanged SMUIO power-state samples and nonresponsive graphics MMIO; this is evidence that APCB setup alone did not wake GFX on that author's board. It does not prove a permanent eFuse or the PMFW is the sole blocker. Added the diff script/JSON and updated source/hypothesis notes. No binary was booted or flashed; no hardware was touched.

### Dec 14 — checked the Cezanne iGPU-disabled service across every retained ABL stage

Extended the earlier ABL1-only service-ID check to all extracted ABL0–ABL4 bodies in the 4700S C0A and BC-250 P5 images. A reproducible aligned Thumb `SVC #0x61` scan found zero direct encodings in all ten bodies. This rules out the narrow possibility that Cezanne's candidate service ID was directly called from another retained ABL stage in those two images; it does not rule out an equivalent service under another ID/interface or a PSP ROM path. Added `scripts/scan_abl_svc61_all_stages.py`, its hash-bearing TSV, and a bounded audit note. Offline only; no firmware or hardware changes.

## 2026-11-27: firmware header parser bound check tightened

Pinned the exact Linux v6.18 `amdgpu_ucode.h` definition and updated the offline inspector to enforce `array_offset + ucode_size <= file_size` (in addition to total-file-size and header/offset ordering). Ran it against both Fedora package snapshots and preserved TSV output. All eight payload bounds pass; the TSVs are byte-identical because all Cyan blobs are identical across the two packages. The utility prints but does not verify the stored CRC field, explicitly avoiding an unsupported integrity claim. Source and TSV hashes added to `logs/SHA256SUMS`.

## 2026-11-27: PS5 Linux Cyan driver reference audited

Pinned `ps5-linux/ps5-linux-patches` at `0f615dc9e9416179b6545714f9cf4a0a643701ab`; audited the AMDGPU patch hunks for discovery fallback, Cyan GPU-info, firmware handling, GFX initialization, CU masks, memory/queue behavior and PS5 Pro differences. The base Cyan CU path writes CC enumeration, SPI dispatch and RLC always-on WGP masks from `gfx_v10_0_get_cu_info()`. Modes 1/4 restore CC and SPI but not the RLC mask, so they are mutating. The patch's empirical comment points to BC-250, not 4700S. This demonstrates a possible post-enumeration WGP-granular control path, not a route to power or expose a missing GPU endpoint. Preserved static audit at `logs/ps5-linux-gpu-reference-audit.md` and source tarball at `sources/archives/ps5-linux-patches-0f615dc9.tar.gz`; hashes added to manifest. No build, register write, reboot, or system modification occurred.

PS5 patch audit extension: reviewed the remaining AMDGPU hunks, not just CU enumeration. Found a probe prerequisite on initialized Sony SPcie plus supplier PCI `104d:9107`, a PS5-specific hardcoded VBIOS ROM window, and GFX1013-specific KFD PASID TLB, SDMA reset, VCN and busy-accounting workarounds. This further demonstrates that a successful PS5 Linux bring-up includes platform-specific plumbing beyond generic Cyan driver support. No portability claim is made for 4700S.

## 2026-11-27: compute performance envelope added

Added `scripts/estimate-gfx10-fp32.py` and `PERFORMANCE_ANALYSIS.md` with reproducible theoretical FP32 FMA ceilings for 2, 4, 8, 16, 24, 36 and 40 CUs at assumed 1.0/1.5/2.23 GHz. The 36-CU result (10.276 TFLOP/s) aligns with Sony's rounded PS5 10.3-TFLOP/s figure; the reference clock/topology do not establish the 4700S GPU's clock or maximum CU count. Included official RX 6400/RX 6600 arithmetic specs as scale comparisons and separated related-platform memory bandwidth from unknown 4700S GPU accessibility. No performance test was run.

## 2026-11-27: official update procedure and signature boundary documented

Reviewed AMD's bundled 4700S C0A flash guide and AFU package offline. The guide explicitly identifies an internal BIOS ROM layout change beginning at C07 and an extra interactive step when updating forward from older releases. The UEFI-shell procedure toggles UEFI Secure Boot, while AFU contains generic secure-flash strings; neither proves the exact image-authentication behavior or modifies PSP signature requirements. All acquired C03/C06–C0A flash scripts use the same recorded AFU argument sequence. Added a bounded audit with SHA-256s at `logs/4700s-official-flash-path-audit.md`; no updater was executed and no image or hardware was written.

## 2026-11-27: eFuse versus runtime WGP-mask distinction

Re-traced pinned AMDGPU v6.18 topology logic: it calls the CC inactive-WGP readback `efuse_setting`, reads a separate user/VBIOS WGP mask, and ORs them before reporting topology. The BC-250/PS5 patch writes the runtime CC configuration register plus SPI/RLC policy; this cannot rewrite physical fuse cells and is downstream of GPU initialization. This separates a potentially overrideable per-WGP mask from unproven GPU-wide/permanent restrictions. Added source-backed limits in `logs/efuse-vs-runtime-wgp-mask.md` and cross-linked register/hypothesis/final docs. No hardware register read/write performed.

## 2026-11-27: final-answer synthesis consistency pass

Revised report answers to make the recovery assessment explicit: conditional technical plausibility after device/IP initialization, but no demonstrated 4700S endpoint or GPU dispatch. Qualified the advertised 40-CU BC-250 result as community-reported/not reproduced, separated the driver's `efuse_setting` register from physical eFuse cells, and clarified that the labeled GFX-run test point does not prove rail capability. Expanded the future stock-board sequence around PCI baseline, passive rail capture, two independently matching SPI reads, and only then endpoint/GPU dispatch checks. No new hardware actions were taken.
# 2026-11-27 continuation: external 4700S claim audit

Audited the shallow `Scottcjn/ram-coffers` checkout at commit `1c2c4d09af5f905e557fd57d36214ceffff9f9fa`. Its 4700S entry (40 physical / 0 enabled CUs, CPU-only) is a planning model; the repository says console throughput is estimated and console kernels have not run. Traced its ~92 GB/s memory figure to Tom's Hardware's retail 16 GB sample: that review reports 92,892 MB/s CPU copy bandwidth and 145 ns AIDA latency. This is not GPU memory bandwidth and does not demonstrate GPU accessibility. The same review documents stock graphics disabled, but gives no mechanism (fuse/firmware/rail/strap) and cannot establish permanent disablement. Added provenance and limits in `logs/ram-coffers-4700s-claim-audit.md`, cross-linked it from `README.md`, `SOURCES.md` and `FINAL_REPORT.md`, and verified the full SHA-256 manifest with all entries passing. No hardware or running system was modified.

## 2026-11-27 continuation: trace private PCIe PEI PPI provider

Resolved the C0A `AmdNbioPcieServices` PEI PPI used by GFX PEI. The PCIe PEIM entry calls `InstallPpi` with a descriptor for GUID `5af9cd51-36ee-4bab-b414-aaa0541c5b38`; the PPI interface `+4` method calls `GetHobList`, scans type-4 GUID HOBs for `03eb1d90-ce14-40d8-a6ba-103a8d7bd32d`, and returns the payload. GFX PEI DEPEX requires this PPI, confirming provider-before-consumer dispatch. The traced method is a HOB lookup and contains no GPU-enable writes. Updated `GPU_INITIALIZATION.md`, `logs/gfx-pei-pei-service-indirect-calls.md`, and final synthesis; evidence/addresses in `logs/pcie-pei-private-ppi-provider.md`. This resolves the PEI PPI uncertainty only; DXE protocol and broader graphics activation paths remain unresolved. No hardware/system modification.

## 2026-11-27 continuation: PCIe speed-to-SMU call trace

Extended the C0A private PPI trace: a second `AmdNbioPcieServices` interface method is named/logged as PCIe link-speed setting and routes a 24-byte request plus value `0x810` through the `AmdNbioSmuServices` PEI PPI. The SMU method finds a GNB handle and dispatches via the generic service path. No authoritative mapping for `0x810` was located, and no evidence ties it to GPU activation. Added bounded trace `logs/pcie-pei-speed-smu-path.md` and corrected stale statements that the C0A PPI provider was unknown. Exact addresses and limitations are recorded; no hardware or host modification.

The `0x810` request has now been cross-checked against BC-250 P5: the same PCIe PEI and DXE call patterns occur there. This increases confidence that it is shared PCIe link-speed policy and decreases the chance it is a 4700S-specific GPU activation route; the numeric service definition itself remains unmapped.

## 2026-11-27 continuation: shared CF8/CFC operation cross-check

Traced the previously unresolved C0A PCIe PEIM CF8/CFC helper against BC-250 P5. Both use the same-shaped sequence with constant `0xA955` and a write to PCI config address `0x80000068`; the sequence is shared, not a 4700S-only GPU hook. Exact register semantics and effect remain unknown. Added the bounded finding to `logs/pcie-pei-early-path-comparison.md`; no hardware was touched.

## 2026-11-27 continuation: bound the C0A PCIe service interface

Mapped the full 12-byte `AmdNbioPcieServices` interface object at `0x09e3b5e8`: a zero/reserved dword and exactly two function pointers, `+4` HOB lookup and `+8` PCIe link-speed request. The adjacent structure boundary confirms there is no third untraced method in this interface. Both methods are now documented; this resolves one C0A service branch without resolving broader GPU initialization or alternate firmware interfaces. Corrected the trace note to avoid misidentifying the adjacent descriptor. No hardware/system changes.

Reviewed the A–J disable-mechanism matrix against the new traces. Updated hypothesis B and the final next-step wording: C0A's two-method PEI PPI is no longer an open branch, while DXE provider/instance selection and unclassified NBIO/PSP paths remain open. This corrects stale handoff language; it does not increase confidence in any specific disable mechanism.

## 2026-11-27 continuation: resolve DXE protocol provider ordering

A deeper read of the actual C0A DXE dependency-expression bytes corrected an earlier mistaken inference. `AmdNbioPcieARIDxe` does not require `AmdNbioPcieServices` in its DEPEX; it calls Boot Services `InstallProtocolInterface` for GUID `756db75c-bb9d-4289-813a-df2105c4f80e` at RVA `0x3ed`. GFX and IOMMU DXE DEPEX do require it. The expected provider is therefore the PCIe DXE module, whose method performs the already-traced read-only HOB lookup. A complete GUID body scan found no second explicit provider; dynamic construction/out-of-image install remains a caveat. Corrected `atom-table-destination-consumer.md`, `pcd-uma-to-atom-dxe-link.md`, `GPU_INITIALIZATION.md`, `README.md`, `HYPOTHESES.md`, and `FINAL_REPORT.md`; added `logs/c0a-pcie-dxe-service-provider.md` with body hashes and exact addresses. This resolves ordering only; it does not show GPU activation.

## 2026-11-27 continuation: establish the C0A NBIO DXE marker provider

Decoded the 21-entry GUID pointer array in C0A `AmdSocBl5AriDxe` from the disassembled `InstallProtocolInterface` loop. Entry 13 is exactly `AmdNbioPcieARIDxeDepex` (confirmed through the C0A DxeCore GUID/name table). Combined with C0A DEPEX bytes, this establishes a static eligibility chain: SoC marker → PCIe DXE `AmdNbioPcieServices` → GFX DXE; GFX DEPEX does not require `EfiPciEnumerationComplete`. This suggests the GFX DXE is not endpoint-gated by its dependency expression, but does not establish it runs or enables the GPU. Added reusable decoder `scripts/decode-dxe-marker-table.py`, raw decoded table and bounded finding `logs/c0a-nbio-dxe-depex-provider-chain.md`. An initial attempt to apply the same RVA to BC-250 was invalid because its module layout differs; that partial output is removed and no BC-250 table claim is made. No firmware or running host changes.

Cross-version validation: C03 has a different `AmdSocBl5AriDxe` body hash than C06–C0A, so its separate disassembly was checked. It contains the same 21-entry installation loop at `0x430–0x461`, and the decoded C03 marker table is byte-identical to C0A. C06–C0A share a module hash. This makes the marker-provider finding applicable across the publicly analyzed 4700S update images, while remaining static evidence only. Artifacts: `logs/c03-socbl5-marker-table.tsv` and `logs/c0a-nbio-dxe-depex-provider-chain.md`.

## 2026-11-27 continuation: check the C03 PCD width mismatch

Traced the same token 0x4b/0x4c GFX PEI path and PCD provider behavior in the earliest acquired C03 update. C03 token 0x4c is a UINT16 datum defaulting to 0x177; GFX PEI invokes Set64 and ignores its return status; the C03 PcdPeim rejects a request larger than the registered datum, as C06 does. This confirms the identified failed metadata write is present in C03 as well as later C0A; the C03 GFX DXE consumer is traced in the follow-up below, while runtime effect remains unobserved. Added `logs/c03-pcd-set64-width-mismatch.md`, C03 PcdPeim disassembly, and updated the cross-platform PCD audit. This remains separate from GPU activation. No hardware/system modifications.

Correction/extension: traced the C03 GFX DXE too. Its dataflow includes the same HOB BootMode==0x11 S3-resume skip and Get64(0x4c) ATOM destination flow as C0A. The code-section disassemblies match except for three immediate token/table-size values; C06–C0A DXE bodies share one hash. This now bounds the conditional PCD-path issue across C03–C0A, without implying a runtime fault. Added C03 DXE disassembly and updated the mismatch/initialization records.

Summarized the six acquired update images in `logs/4700s-gfx-dxe-pcd-path-matrix.tsv`: C03 has a distinct but instruction-matched GFX DXE text section, while C06–C0A are byte-identical. In every examined image the 0x4c Get64 path is skipped on S3 resume only.

## 2026-11-27 continuation: resolve the visible pre-Get64 GFX DXE callback

Traced the call at GFX DXE RVA `0xdb9` immediately before Get64(0x4c). The GUID at RVA `0x2780` is `AmdNbioPcieServices`; its statically identified first method only retrieves a GUID HOB and does not update PCD state. This closes that visible callback as a token writer and increases concern about the unchanged default qword reaching the ATOM metadata memory-copy path. Other indirect writers and runtime behavior remain unknown. Added `logs/c0a-gfx-dxe-pre-get64-callback.md`; updated the PCD/initialization evidence. No hardware/system changes.

### Boot-mode gate found on that path

Traced the GFX DXE's global pointer at RVA `0x2f68` back to the EFI System Table configuration entry for `EFI_HOB_LIST_GUID`. At `0xdc8`, firmware compares the PHIT HOB BootMode field at offset `0x0c` to `0x11`, then skips the PCD/ATOM path on equality. TianoCore PI defines `0x11` as S3 resume. Thus the questionable pointer path is bypassed only on S3 resume; other modes proceed when the HOB pointer is valid. This does not show actual 4700S boot mode or resolve the runtime value/writer. Recorded the official PI/EDK II definitions and updated the conditional-fault wording. No hardware/system changes.

## 2026-11-27 continuation: resolve the visible pre-Get64 GFX DXE callback

Traced the call at GFX DXE RVA `0xdb9` immediately before Get64(0x4c). The GUID at RVA `0x2780` is `AmdNbioPcieServices`; its statically identified first method only retrieves a GUID HOB and does not update PCD state. This closes that visible callback as a token writer and increases concern about the unchanged default qword reaching the ATOM metadata memory-copy path. Other indirect writers and runtime behavior remain unknown. Added `logs/c0a-gfx-dxe-pre-get64-callback.md`; updated the PCD/initialization evidence. No hardware/system changes.

## 2026-11-27 continuation: recheck disputed Cyan GPU-info blob availability

Rechecked a new community claim that current `linux-firmware` ships `cyan_skillfish_gpu_info.bin`. The canonical upstream file URL returned 404; the host has only `navi10_gpu_info.bin.xz`; and the two previously signature-verified Fedora package snapshots do not contain the Cyan-named blob. A shallow Git tree fetch did not complete, so I do not claim a definitive upstream HEAD tree result. The community claim has no pinned package/version or blob hash in the cited text, so availability across current distro packages remains unresolved. Importantly, live BC-250 succeeds without that file because its 13fe runtime IP-discovery path bypasses the legacy request. The file would matter only to a no-discovery Cyan software route; this says nothing about 4700S hardware activation. Recorded exact boundary and conflict in `logs/cyan-skillfish-firmware-availability-recheck-2026-11-27.md`. Read-only inspection only; no runtime files changed.

## 2026-11-27 continuation: improve future PCI baseline evidence

Reviewed `capture-4700s-baseline.sh` against the experiment plan. Its PCI capture listed IDs/topology and sysfs BAR resources but did not preserve `lspci`'s verbose view of bridge/link capabilities and decoded PCI resources. Added `lspci -Dvvnn` to `pci.txt`, explicitly documented that it is a read-only config-space inspection, and corrected the README's stale claim that the script never reads PCI config space. The script still does not write PCI configuration, run a compute workload, or dump serial fields. This improves the first physical-board discriminator without touching the live BC-250. No test workload or hardware action was run.

## 2026-11-27: GFX DXE hook trace

Compared the 4700S C0A and BC-250 P5 GFX DXE callback paths. Both dispatch IDS hook `0xB000000D` during ATOM graphics-information-table construction. BC-250 additionally attempts a UEFI protocol lookup; 4700S logs and returns when the IDS callback is absent. The GUID name and runtime effect remain unknown, so this is not evidence that the BC-250 path enables the GPU. Captured addresses, evidence limits and reproduction steps in `logs/gfx-dxe-ids-hook-comparison.md`. No hardware or live system changes.


## 2026-11-27 continuation: verify Romanian asking-price wording

Opened the OLX listing directly and corrected the final-report link/title detail. The 500 lei offer is the standalone 4700S/board/16 GB GDDR6/cooler kit within a larger PC listing; 800 lei is the larger configuration. The seller advertises local testing. This confirms an asking offer only, not availability, condition, or GPU operation. Updated `logs/boardview-market-recheck-2026-11-27.md`, `SOURCES.md` and `FINAL_REPORT.md`; no seller contact or purchase.

## 2026-11-27 continuation: bound factory-capture coverage by memory SKU

Audited AMD's current and previous-version support listings and searched for explicitly 8 GB and 16 GB factory SPI captures. C03 release notes support both memory capacities, but collected C03–C0A are update packages, not SKU-specific board dumps. A repair forum advertises a 16 GB 16 MiB dump behind a credits/VIP gate; it was not downloaded, and no free 8 GB counterpart was found. Added `logs/4700s-factory-capture-availability-2026-11-27.md` and cross-referenced the coverage limit in `FIRMWARE_COMPARISON.md` and `SOURCES.md`. No gated material or hardware accessed.

## 2026-11-27 continuation: extend `$INV` consumer scan to DXE and firmware variants

Added a reproducible scanner for representative `$INV` graphics-tag immediate encodings in all extracted TE and PE32 executable sections. Scanned ten BC-250 stock/modified firmware images and all six acquired 4700S updates. In every BC-250 image, hits are confined to the same seven PEI modules already known to serialize the records; none appeared in PE32 sections. No selected-key hit appeared in the six 4700S images. Representative GFX/SMU/Fabric hits were manually checked as record serialization. This narrows, but does not close, the `$INV` hardware-consumer question because dynamic keys, other code formats/sections and PSP runtime paths are out of scope. Added `scripts/scan-uefi-tag-all-code-xrefs.py`, per-image index and detailed bounds in `logs/bc250-gfx-tag-consumer-search.md`; updated initialization, register and comparison docs. No execution on hardware or system modification.


## 2026-11-27 continuation: correct 4700S memory bandwidth evidence

Rechecked the performance claims against teardown/review sources. A tested 16 GB 4700S sample is reported with a 256-bit GDDR6 interface at 14 Gb/s per pin, yielding 448 GB/s raw theoretical; reviewers measured roughly 90–93 GB/s for CPU copy/AIDA workloads. This improves the earlier wording that bus width had no published evidence, while preserving the key limit: GPU-visible capacity and usable GPU bandwidth remain unmeasured. Package-count reporting differs across reviews, and the 8 GB variant was not physically characterized. Updated `PERFORMANCE_ANALYSIS.md`, `COMPUTE_MINIMUM.md`, `FINAL_REPORT.md`, and `SOURCES.md`; no hardware benchmark was run.


## 2026-11-27 continuation: protect baseline capture output

Static review found that the future baseline script could overwrite named files if its requested output directory already existed, and its output permissions depended on the caller's umask. Changed it to refuse any existing target directory and create output files under `umask 077`; documented that raw ACPI/PCI captures may contain identifying details. The script remains read-only toward hardware and the operating system. I did not run the collector because it interrogates the current host and is intended for a future 4700S. Updated `EXPERIMENT_PLAN.md`; no live hardware action.

## 2026-11-27 continuation: cross-check Cyan driver paths against live-kernel source

Compared seven AMDGPU files at the live kernel’s mapped OGC `v7.3.5-ogc2` source tag against upstream stable v7.3.5. Public Fedora packaging workflow maps `ogc2.1.fc45` to source tag ogc2 plus build number 1; all seven files match byte-for-byte. The Cyan IDs/flavor split, legacy missing-GPU-info failure path, and GFX10 WGP-to-CU reporting behavior remain as previously analyzed. Exact installed RPM/config were not captured, but the source mapping is now established. Recorded tag hashes and packaging workflow evidence in `logs/linux-v7.3.5-ogc-cyan-cross-check.md`. This clarifies driver applicability but gives no evidence a 4700S GPU is exposed or powered. Read-only research only.

Further verification: fetched the v7.3.5-ogc2 OGC patch asset and detached signature, verified the signature against the repository-published key in an isolated temporary keyring, and checked its AMDGPU file list. It changes two display-facing AMDGPU files and none of the seven Cyan/GFX10 source files compared. This strengthens the source applicability check; it still does not establish anything about 4700S activation. No machine configuration or hardware was changed.

## 2026-11-27 continuation: search all 4700S TE code for alternate token-0x4c setters

Added scripts/scan-pcd-token-writers.py and disassembled every TE executable section in C03 and C06–C0A (50–59 sections per image, zero disassembly failures). A targeted search for immediate token 0x4c near PCD PPI Set64/SetPtr/Set64Ex/SetPtrEx vtable calls found exactly one candidate in each image: the known AmdNbioGfxARIPei Set64 call. No second direct literal-token setter was found. Added per-image candidate TSVs, a summary and method/limitations to logs/4700s-pcd-token-writer-scan.md; cross-referenced GPU_INITIALIZATION.md and the PCD-to-ATOM trace. This narrows the alternate-writer hypothesis for direct PCD PPI calls but leaves computed/indirect token writes, database/HOB mutation, DXE protocol calls, and PSP/SMU paths untested. Static research only; no firmware or hardware changed.
## 2026-11-27 continuation: bound a C0A DXE PCD setter search

Extended the ABI-aware heuristic scan for literal token 0x4c passed to x64 PCD_PROTOCOL setter slots across all six acquired 4700S update images (171 PE32+ images per update, zero objdump failures). All six strict scans produced no candidates. Preserved two C0A SMBus GUID-byte false positives and documented the argument-register correction. This rules out only the recognized nearby direct-call pattern; arbitrary protocol identity, register dataflow, computed tokens, wrappers, database/HOB mutation, PSP/SMU and runtime remain unresolved. Added per-image TSVs, summary and method/limits note; cross-referenced initialization and sources. Offline static analysis only; no firmware or running hardware changed.
## 2026-11-27 continuation: identify one host-side SMU PPI use as CPU identity setup

Disassembled C0A and BC-250 P5 `AmdCcxVhAriPei` around references to the `AmdNbioSmuServices` PPI. Both locate it, call interface slot +0x30 with selector 0x2f, and feed a successful result to writes of MSRs C001_0030–C001_0035. AMD Family 17h documentation identifies that range as the processor name string. This shows this observed SMU service request is CPU identity setup, not a GPU enable command; it does not map selector 0x2f to an embedded-SMU queue ID or close other callers. Added exact disassembly and all-TE GUID xrefs, and updated SMU sources/analysis. No live SMU request or hardware access was performed.

The all-TE scan also exposed two C0A `AmdSocBl5AriPei` references to the same SMU PPI, which the first client summary had omitted. Traced both to the PPI `+0x14` value-read method and preserved its fixed/computed addresses. Their register meanings and role remain unknown; do not extend the CPU-name interpretation to this separate SoC path. BC-250 P5 has no literal match in its corresponding SocBl5 PEIM. This refines the client inventory without claiming a GPU activation path. Exact evidence is in `logs/smu-service-processor-name-callsite.md`.


## 2026-11-27 continuation: identify 4700S SoC SMU reads as BIST error reporting

Traced the C0A `AmdSocBl5AriPei` SMU `+0x14` value reads to topology checks and matched their failure branches to embedded `Non-CCX BIST ERR` and `CCX BIST ERR` messages passed to `AmdIdsDebugPrint`. Cross-checked the separate C03 listing and BIST strings; C06–C0A share the C0A SoC PEIM body hash. This is a diagnostic path, not an observed GPU enable sequence. The register bits and whether “Non-CCX” covers GFX remain unknown, so this does not establish GPU defect or disablement. Added `logs/4700s-socbl5-bist-read-path.md` and corrected the prior “unclassified SoC path” descriptions. Offline static analysis only; no hardware or firmware was modified.


## 2026-11-27 continuation: bound the SoC BIST check predicates

Followed the BIST diagnostic path through both callers and the nested helper. C0A tests bit 6 of the `0x5d250` value before reading `0x03810038`; it reports Non-CCX error when that second value is nonzero. The CCX helper reads `0x5d260`, `0x5d270`, and conditionally a complex-indexed address; the caller emits a CCX error if the helper returns nonzero. C03 has corresponding call blocks. Added these control-flow details to `logs/4700s-socbl5-bist-read-path.md` and the initialization note. The register fields remain unmapped, so graphics coverage remains unknown. No register writes or hardware access.


## 2026-11-27 continuation: cross-platform BIST code found in BC-250

A broad raw-body scan flagged BIST strings in several images; follow-up analysis constrained the result to the inventoried `AmdSocBl5AriPei` TE module. Both messages occur in all six acquired 4700S PEIMs and all ten inventoried BC-250 PEIM variants. BC-250 P5 disassembly contains the same check constants and matching branch structure, despite lacking the 4700S `AmdNbioSmuServices` literal GUID; its service-acquisition route differs and is unresolved. This corrects the prior framing: the BIST path is shared across these firmware sets, not unique to 4700S. Initially added `scripts/scan-socbl5-bist-coverage.py`; this was subsequently generalized to `scripts/scan-soc-bist-coverage.py` to include 4800S, with final table `logs/soc-bist-module-coverage.tsv`; updated the BIST, SMU, initialization and final-report notes. No hardware access or modification.


## 2026-11-27 continuation: extend SoC BIST check to 4800S dumps

Constrained the new cross-platform check to TE module bodies through `logs/uefi-inventory.tsv`. Both 4800S full dumps contain `AmdSocBl6ProxPei` with identical body hashes; disassembled both and confirmed the same BIST strings, status constants and nested bit-check/control-flow pattern. Refactored the coverage utility to include `AmdSocBl6ProxPei`, producing a 18-image table (6 4700S updates, 10 BC-250 variants, 2 4800S dumps). Updated the bounded finding and summary docs. Strings/control flow show a shared diagnostic, not whether graphics is among the tested blocks; no hardware access or modification.


## 2026-11-27 continuation: resolve the 4800S BIST service identity

Decoded the 4800S BIST helper's `LocatePpi` GUID from `AmdSocBl6ProxPei/.data.bin`: `.data+0x1a0` is the same `AmdNbioSmuServices` GUID used by 4700S, and the helper calls interface slot `+0x14` for reads. The following GUID at `.data+0x1b0` is `EFI_PEI_READ_ONLY_VARIABLE2_PPI` used by adjacent variable accessors, not the BIST reader. This separates the BIST service from nearby variable code and shows the 4700S/4800S path uses the same named service, while BC-250 uses a different unresolved GUID route. Updated bounded analysis and summary docs. No hardware/register writes.

## 2026-11-27 continuation: widen the SMU PPI reference scan

Ran the existing TE GUID scanner against both 4800S dumps and BC-250 P5 for `AmdNbioSmuServices`. Both 4800S firmware copies have literal references in `AmdSocBl6ProxPei` and the same CCX/PCIe/SMU-provider modules; BC-250 P5 contains the CCX/PCIe/SMU-provider references but none in `AmdSocBl5AriPei`. Preserved the raw output in `logs/smu-service-ppi-xrefs-4800s-bc250-extended.txt`. This independently bounds the known service reference pattern and supports the distinct BC BIST service lookup; no dynamic behavior is inferred. No hardware or firmware was changed.
## 2026-11-27 continuation: compare the BIST read with PSPEmu's SMN models

Fetched and pinned PSPReverse/PSPEmu source at commit `b00465d276400a8d0aca090e62e7844ad25ed254`. Its unknown-SMN model includes `0x18080064` and `0x18480064`, returning bits 9 and 10 set for an emulated older bootloader; it contains no models for the adjacent BIST addresses `0x5d250`, `0x5d260`, or `0x5d270`. Because this is an emulator covering Zen through partial Zen2, not an AMD register manual or target-hardware observation, it does not decode the 4700S predicate or establish GFX relevance. Preserved source copies and SHA256s, added the bounded comparison to the BIST note and SOURCES. No hardware access or modification.

## 2026-11-27 continuation: audit newer BC-250 unlock research and tools

Pinned four public repositories at exact commits: the September 2026 BC-250 research roundup, the 40-CU AMDGPU patch, and Linux/EFI CPU-core unlock tools. Read the source patch and code without building/running them. Confirmed the CU patch is a post-PCI-enumeration `gfx_v10_0_get_cu_info()` path gated on device 0x13fe; it writes CC enumeration, SPI dispatch and RLC WGP power-gating masks. The published two-gate test pertains to an already initialized BC-250 GPU and cannot establish endpoint exposure or a 4700S activation path. Also confirmed the CPU unlock tool is a distinct SMU queue-3 operation that writes an SMN core-presence mask; it is unrelated to GPU bring-up. Saved pin/archive hashes and limitations in `logs/community-unlock-source-hashes.tsv` and `logs/community-unlock-research-audit-2026-11-27.md`; linked from SOURCES. Reported performance remains community author evidence and was not independently reproduced. Read-only research only.

## 2026-11-27 continuation: preserve the full-resolution 4700S review gallery

Saved the nine original 4032×1960 Tom's Hardware photos for its reviewed 16 GB PC47 system under `sources/pcb-photos/toms-hardware-2021/`. Extended `scripts/manifest-pcb-photos.py` to include direct original URLs, byte sizes, dimensions and SHA-256 hashes; regenerated the 32-row photo manifest. Inspection confirms these images add higher-resolution board/component views but do not map GFX rail connections or show the die-side PCB with the heatsink removed. The review's retail-disabled statement is secondary reporting, not a fuse or electrical proof. Updated `PCB_COMPARISON.md` and the photo-source README. No physical hardware interaction.

# 2026-11-27 continuation: reverse-engineer community “unlocked” 4700S BIOS images

Acquired the public BIOS-Mods C08 and C0A archives linked by posts #2 and #6 of the “AMD 4700S BIOS unlocking request” thread. Preserved archives and paired 16 MiB images under `originals/community-bios-mods/`, added source URLs to `logs/downloads.tsv`, and retained the exact UEFIExtract reports. Compared each community image against its matching official update image: all 272 non-volume FFS entries parse, exactly Setup and AMITSE differ, and the other 270 match in parsed size/CRC. Extracted/decompressed both PE32 modules and parsed Setup IFR. Setup changes 35 bytes in `.rsrc`; the GFX Configuration page becomes visible but remains a subtitle with no controls. AMITSE changes 35 bytes in `.data`; its `.text` matches stock. No graphics initialization FFS module changes. The forum thread describes the files as menu/P-state oriented and does not claim GPU enablement; downloaded images were treated as untrusted and never booted or flashed. Added `logs/4700s-community-bios-mod-analysis-2026-11-27.md`, `scripts/compare-uefi-ffs-reports.py`, and four-way extracted module/IFR artifacts under `extracted/modules/4700s-community-bios/`; cross-referenced Firmware Comparison, GPU Initialization, Hypotheses, Sources, Final Report and README. Static finding: a hidden GFX Setup toggle is not present in these “unlocked” images. Firmware/board policy and silicon constraints remain unresolved. No system or hardware changes.

## 2026-11-27 continuation: refine 4700S kit purchase-value assessment

Adjusted the final report to distinguish GPU-research value from complete-platform value. The 4700S kit's 8-core/16-thread CPU and 16 GB GDDR6 can be useful together at a negotiated 400 lei if the board is tested and the buyer has a purpose for the full platform; the GDDR6 is soldered and not a separate DIMM resale/upgrade. The GPU recovery remains speculative upside. The 500 lei advertised listing and local-test wording are seller claims; 400 lei is a user-reported possible negotiation and has not been confirmed with the seller. No purchase/contact occurred.

## 2026-11-27 continuation: quantify the unlocked Setup IFR delta

Counted parsed Setup IFR controls and form records in all four stock/community C08/C0A module artifacts. Each has 40 forms, 261 controls and 66 navigation references; community versions replace 35 stock suppression expressions with `False`, but the GFX form `0x274F` still has zero controls. Added `scripts/summarize-uefi-ifr.py` and its hash-bearing TSV output `logs/4700s-community-setup-ifr-summary.tsv`; documented exact counts in the analysis note. This strengthens the finding that the community mod changes page visibility without introducing a GFX option. No firmware/hardware was run or modified.

## 2026-11-27 continuation: resolve the stock Setup P-state visibility condition

Traced Setup IFR QuestionId `0xFF` to byte offset `0xFB` in the main `Setup` variable (GUID `EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9`), then read that field from extracted `StdDefaults/Setup` bodies. C06–C0A standard defaults set it to zero, so the `PSTATE Adjustment` control is not hidden under those defaults; C03 has the older 0x173-byte Setup structure and sets it to one, hiding the control. C08/C0A community and stock default bodies are byte-identical. Therefore the community BIOS modification does not create the normal-default P-state option, though whether selecting it changes CPU behavior remains unknown. Added the bounded parser `scripts/summarize-4700s-setup-defaults.py`, output `logs/4700s-setup-pstate-defaults.tsv`, and cross-references. These are embedded defaults, not evidence of a physical board's saved NVRAM. No hardware or live-system access.

## 2026-11-27 continuation: compare PSP PEI directory parsing across platforms

Disassembled the 4700S C0A `AmdPspPeiV2` directory helpers and compared the extracted payload body with BC-250 P5. The generic lookup code is highly shared: 50 matching blocks of at least 16 bytes cover 8,742 bytes, or 95.52% of the larger module body. The inspected caller passes selector `0x40`; another helper uses `0x70` for a BIOS-directory lookup. This did not reveal a type-0x20 GPU-data handoff in this PSP PEI module, so the BC-only hardware-IP discovery object remains unexplained by the inspected code. Added `scripts/compare-psp-pei-bodies.py` and a bounded analysis in `logs/hw-ip-config-analysis.md`. This is static disassembly only; no hardware, registers, or firmware were changed.

## 2026-11-27 continuation: trace the Linux Skillfish2 discovery consumer

Checked the retained upstream/OGC-matching Linux v7.3.5 AMDGPU source. `1002:13fe` is matched as Cyan Skillfish2, and that driver's discovery path reads a validated table from TMR-backed VRAM or system memory after PCI probe; the fallback path uses driver-scratch or ACPI TMR metadata. The table configures discovered IP blocks/topology and is not a mechanism for creating a missing PCI function or powering up the GPU. Added exact source-path notes to `LINUX_DRIVER_ANALYSIS.md` and linked the boundary in the PSP discovery analysis. This makes the firmware-producer trace the next static target; no live system or hardware was modified.

Then scanned the complete current PE32/TE section inventory for direct discovery/TMR marker strings and the raw AMD IPDS signature. The scan covered 4,525 sections across 20 firmware images with no missing paths and found no literal matches. This is weak negative evidence only; it cannot see numeric lookup IDs or encoded/generated data. Added `scripts/scan-uefi-gfx-discovery-markers.py`, result JSON, and a scope/limitation note in `FIRMWARE_COMPARISON.md`. This leaves numeric directory lookup and generic handoff interfaces as the next source-analysis path.


## 2026-11-27 continuation: audit public 4700S activation claims

Reviewed public coverage/discussion specifically for a demonstrated 4700S GPU endpoint or compute result. The sources located offer secondary editorial speculation (Hardwareluxx/Notebookcheck) or user conjecture (Reddit); none reports PCI enumeration, AMDGPU initialization, Vulkan compute, or shader execution. A search-result page that denied retrieval was excluded. Added evidence grades, scope limits, and criteria for a stronger positive/negative result in `logs/public-4700s-gpu-activation-claim-audit-2026-11-27.md`, linked from SOURCES and FINAL_REPORT. This leaves activation unknown; it neither proves permanent fuse disablement nor establishes a recoverable path. No system, hardware, or firmware was modified.

## 2026-11-27 continuation: determine whether SoC BIST failures gate graphics

Re-read the exact C0A SoC PEI caller blocks around the `Non-CCX BIST ERR` and `CCX BIST ERR` calls. After each debug call returns, control flow increments the loop index and continues; these caller blocks do not exit PEI, write a GPU mask, or configure a GPU register. Added exact control-flow addresses and the caveat that the debug implementation/status-bit meanings remain unknown to `logs/4700s-socbl5-bist-read-path.md`; updated the final synthesis. This weakens the theory that these checks are themselves the software GPU-disable switch, while preserving the possibility that the underlying undocumented status reflects a defect. Static analysis only; nothing was run on hardware.

## 2026-11-27 continuation: capture runtime IP-discovery sysfs on a future 4700S

The existing first-boot collector recorded PCI, driver and firmware details but omitted the AMDGPU `ip_discovery` sysfs hierarchy, which can distinguish an exposed/initialized IP topology from a PCI-only endpoint. Added a read-only TSV snapshot of each exported die/IP/instance's hardware ID, version, harvest value, and base-address list to `scripts/capture-4700s-baseline.sh`; documented its scope in README and the physical experiment sequence. The script only reads the already-published sysfs files and prints an explicit empty result if absent; this edit does not inspect the live BC-250 through the collector or change system state. Static review only; no test execution.

## 2026-11-27 continuation: refresh Romanian 4700S asking prices

Directly reopened the user's earlier OLX reference and a second current post. The first now asks 535 lei for the kit (it previously showed 500); the second asks 500 lei for a kit and advertises local testing. Updated the market audit, source list and purchase conclusion: 400 lei remains a reasonable tested-platform price if the user has a use for the full kit; 500 lei should be justified by CPU/platform value, with GPU recovery treated as speculative. Listing availability, condition and the user's negotiation are unverified. No seller contact or purchase occurred.

## 2026-11-27 continuation: classify a newer public 4700S modding report

Reviewed TechEnclave post #402 (2026-07-25), which had surfaced in a recent indexed search. It reports Linux tuning and BAR experiments on a 4700S paired with an explicitly identified NVIDIA RTX 3050 using the NVIDIA driver. It is evidence of recent platform use, but it does not identify or test the integrated GPU. Added it to the public activation-claim audit and SOURCES with that boundary. No posted configuration or tuning steps were applied.

## 2026-11-27 continuation: distinguish headless compute from display-IP initialization

Traced the pinned RADV queue reporting path and rechecked the read-only BC-250 capture: its queue is compute-capable while reporting `present support = false`, and the captured `vulkaninfo` ran without `DISPLAY`. This demonstrates no monitor/presentation surface is needed for compute-queue exposure. It does not prove AMDGPU can skip display-IP initialization; the same boot contains display/HPD warnings. Clarified this boundary in `COMPUTE_MINIMUM.md` and `LINUX_DRIVER_ANALYSIS.md`. For a future 4700S, the requirement is no display output, while any dependency on its discovered/display IP blocks remains to be measured. No dispatch or hardware change was made.

## 2026-11-27 continuation: grade historical “bypassed GPU” wording

A targeted indexed search surfaced a 2022 Reddit thread where commenters call the 4700S GPU bypassed or laser-disabled. Reading the thread shows this is informal discussion about console-SoC reuse, without a 4700S PCI trace, fuse read, BIOS analysis, or compute test. Added it to the public claim audit and SOURCES as speculation, separate from the review evidence and the 2026 discrete-GPU mod report. This wording does not raise confidence in permanent fusing.

## 2026-11-27 continuation: bound C0A PSP PEI directory selectors

Enumerated every direct caller of the two directory helpers in C0A `AmdPspPeiV2`. The type-entry helper is called with `0x40`; the second helper is called with `0x70` and `0x61`. The 0x70 result is validated as `$BL2`; the 0x61 result is validated as `$APOB` and its records are traversed. No direct call in this module passes 0x20. Added caller-level disassembly evidence to `logs/hw-ip-config-analysis.md` and the PSP summary. This makes the ordinary host PSP PEI lookup path less likely to be the BC-250 type-0x20 handoff, but does not exclude PSP firmware's parser, other modules, or runtime data generation. No firmware/hardware was executed or changed.

## 2026-11-27 continuation: cross-check PSP directory callers on BC-250

Traced the matching BC-250 P5 `AmdPspPeiV2` callers rather than inferring them from body similarity. It uses the same selectors 0x40, 0x70 and 0x61, with `$BL2`/`$APOB` checks. A nearby literal 0x20 is passed to a helper that performs 32-bit `SHRD`/`SHR` pair shifts; it is not a directory lookup. Documented the exact addresses and the limit: neither analyzed host PEI module directly requests PSP type 0x20, so any BC-250 type-0x20 processing must be elsewhere or in the PSP firmware itself. The TMR publication route remains unresolved. Static disassembly only.

## 2026-11-27 continuation: audit host PSP DXE type-0x20 lookup

Compared the 4700S C0A and BC-250 P5 `AmdPspDxeV2` disassemblies. Both same-GUID, same-size images are distinct. A bounded immediate-operand scan found no direct `0x20` directory-selector argument in common explicit argument forms. This does not exclude computed/indirect protocol arguments or PSP/other-module processing. Combined with the PEI audit, host publication of the BC-250 signed type-0x20 hardware-IP object into live discovery remains unresolved. Added `logs/psp-dxe-type20-selector-audit.md`. Static offline work only; no live host change.

## 2026-11-27 continuation: pin the AMDGPU discovery-table boundary

Followed the Cyan Skillfish2 path in the pinned AMDGPU discovery source. The kernel reads and validates an existing IP-discovery binary from the reserved VRAM tail, with ACPI/TMR fallback; a newer source snapshot also checks default VRAM and scratch-register TMR locations. AMDGPU consumes the table and does not itself select PSP flash type 0x20 or synthesize a missing PCI endpoint. This localizes the unknown transfer to firmware before driver parsing, while leaving the PSP/AGESA publisher unidentified. Added source locations and version caveats to `logs/hw-ip-config-analysis.md`. Static source analysis only; no live system changes.

## 2026-11-27 continuation: assess new PSP mailbox IP-discovery proposal

A recently posted upstream v6 patch proposes `GET_IP_DISCOVERY` over fixed PSP mailbox registers for a narrow A+A passthrough case (BAR0 size zero), copying the PSP-held table to guest physical memory. Current upstream-master files inspected for discovery/PSP symbols do not contain this proposal, and the pinned live v7.3.5 source does not either; it is not treated as merged. This reveals a second, virtualization-specific kernel acquisition route, but does not explain bare-metal BC-250 type-0x20 publication or expose a missing 4700S endpoint. Added the scope/status distinction and source links to `LINUX_DRIVER_ANALYSIS.md` and `SOURCES.md`. No system or firmware changes.

## 2026-11-27 continuation: disassemble PSP ABL1 GFX mode calls

PSPTool 3.8 decompression and ARM Thumb analysis of ABL1 v22.4.6.0 found matching `GnbSmuRequestChangeGfxModeCAR` / `PSPSMC_MSG_ChangeGfxMode` helpers in both 4700S C0A and BC-250 P5. Each is directly called under a status/state gate from its `CAR GDDR6 DRAM Initialization - Phase 1` routine; a related mode-switch helper calls SVC `0x28` with argument `0x0c`. This is positive evidence of a surviving early GFX-control path in 4700S and corrects any claim that all pre-OS graphics requests are absent. It does not prove the service succeeds, establish mode semantics, or show PCI/AMDGPU/Vulkan/compute. Added a reproducible body extractor, Capstone caller script, Ghidra ARM project/export, detailed trace and updates to initialization/hypothesis/final-report docs. The ABL SVC IDs are distinct from analyzed Xtensa SMU queue slots. Offline analysis only.

## 2026-11-27 continuation: resolve PSP SVC 0x28 transport semantics

Pinned and archived PSPReverse's public `svc_syscall_table.txt` at commit `c70d3520b02b3be73937c9068327de2cdb5dd430`. Its entry identifies PSP SVC `0x28` as “Send message to SMU and get result” (argument details are not documented). Re-reading the ABL Thumb instructions makes the register roles clear for this call site: `r0=0x0b` is the message ID, `r1` is the requested mode, `r2` points to result storage. The direct 4700S and BC-250 callers both pass mode zero and call under the same observed status/state gate during CAR/GDDR6 Phase 1. This provides stronger evidence that the 4700S has a retained PSP-to-SMU GFX-mode request path. It remains unknown whether the 4700S SMU implements/accepts message 0x0b, what mode zero means, or whether the command enables GPU infrastructure. Updated the detailed trace and core docs; local source SHA-256 `6c0f9dd2b7ef73ad440d63ae57df802de27843f7437cdb6a81ffd4b5d61fe0bf`. The syscall table is community reverse-engineering documentation, not an AMD ABI spec. Static work only; no system changes.

## 2026-11-27 continuation: expand ABL1 GFX request to nine firmware releases

Added `scripts/extract-abl-comparison.py` to locate ABL1 entries through PSPTool's Python API, validate the `$PS1` wrapper/body length and emit source-image/body SHA-256 metadata. Extracted and disassembled ABL1 from all six acquired 4700S updates (C03, C06–C0A) and BC-250 P2/P3/P5. All nine contain the `GnbSmuRequestChangeGfxModeCAR` helper and one direct CAR/GDDR6 Phase 1 caller using the same status/state gate and mode argument zero. 4700S C03/C06/C07/C08 ABL1 bodies are byte-identical; C09 and C0A update the code while retaining the call; BC-250 P2/P3 are identical and P5 updates the body while retaining it. This narrows ABL1 release-version removal as a cause, not the unresolved later firmware/IP-discovery/board/silicon boundaries. Added full matrix, warnings, hashes, offsets, reproduction steps and limits in `logs/abl/firmware-matrix.md`, plus references in firmware, GPU-init, SMU/PSP, README and experiment docs. PSPTool logs unrelated malformed-entry warnings in the images; the targeted ABL1 size checks pass and C0A/P5 body hashes independently reproduce earlier extractions. No signature validation claim is made by the new script. No firmware was changed and no hardware was touched.

## 2026-11-27 continuation: trace 4800S GFX disable and CU fuse handling

Static disassembly of byte-identical `AmdNbioGfxPROXPei` modules from both 4800S dumps reveals an `AmdNbioGfxInit` PCD `0xcb` gate that logs `iGPU is disabled` and returns when zero. Later PCD `0xc2` separately gates `GfxCuDownConfig`. That helper reads literal `0x3ec28`, logs its value as `RLC_GC_FUSESTRAP_DEBE_0`, counts set bits after mask `0x7f7f7f7f`, logs “bits are fused off,” and conditionally passes additional literals to a local write helper. Exact call flow, hashes, addresses, decoded versus unresolved semantics and no-transfer caveat are in `logs/4800s-gfx-fuse-trace.md`; references added to HYPOTHESES, GPU initialization, register evidence, comparison, experiment plan and final report. This is a useful example of controller-level PCD gating separated from CU fuse handling, but no PCD names/defaults or write-register effects are mapped and it does not prove similar 4700S logic. The two inspected 4800S images have no ABL1 type-0x31 and use ProjectXBDK, so this is a UEFI GFX PEI path, not ABL. Static only; no hardware/register/firmware writes.

## 2026-11-27 continuation: bound the 4800S GFX PCD gate semantics

Followed local PCD token `0xcb` into `AmdNbioPciePROXPei` and found two more accesses, so it cannot yet be labeled a graphics-only switch from the GFX caller alone. The extracted PcdPeim database has no token-name table. Initially its `0xcb` offset appeared outside the standard `Length + UninitDataBaseSize` bound; a later audit across unique 4700S, BC-250 and 4800S databases found this pattern across every platform, with all recognized scalar offsets inside the aggregate including `LengthForAllSkus`. That supersedes the implication that this was a 4800S-specific anomaly; runtime allocation/default semantics still require tracing the AMD PcdPeim implementation. Added `scripts/audit-pcd-db-layout.py` and `logs/pcd-database-offset-comparison.md`; full IFR semantics remain unparsed. No hardware or firmware changed.

## 2026-11-27 continuation: add measured BC-250 LLM reference data

Found and verified the public `akandr/bc250-rocm` repository at commit `25a8d2a05132f4366f0fbc5c1b6036486c5ecce7`, fetched its README/INVESTIGATION/license for offline provenance, and recorded file hashes. It reports one-board 40-CU RDNA1 BC-250 results at 1500 MHz with 18-sample medians; e.g. Qwen3 8B Q8_0 at 394.7/39.0 tokens/s Vulkan prefill/decode, and a 14B Q4_K_M at 199.8/35.1. Added the source analysis to `logs/bc250-public-compute-benchmark.md` and integrated caveated context into PERFORMANCE_ANALYSIS and FINAL_REPORT. These results give a measured related-board reference but are not CU-linear estimates or 4700S evidence; our live 24-CU BC-250 was not benchmarked or modified. No workloads were run on the user's machine.

## 2026-11-27 continuation: refine 4700S nominal CU ceiling and public-test audit

Rechecked first-generation 4700S coverage after the targeted search: Hardwareluxx reports the 4700S/Ariel configuration as 36 CUs but says the GPU is inactive and questions whether it is functional or GPU-defective salvage; a Russian WTFTime report states the reviewers did not attempt an unlock. These are secondary reports, not silicon measurements, but clarify that 36 is a reported nominal design ceiling and that early reviews were not failed unlock experiments. Updated the activation-claim audit, HYPOTHESES, PERFORMANCE_ANALYSIS and FINAL_REPORT accordingly. No public source found in this search demonstrates 4700S PCI enumeration or compute. No hardware was tested.

Revalidated the conflicting 4700S C08-on-BC-250 report against the current and archived guide state. The live GitHub branch still points at archived unsigned commit `0a2557b0ed2e0fc848ad9baf05f8dc17a5377651`, and the guide still has only a dated second-hand sentence; it provides no original forum/Discord post, ROM hash, board/flash identifiers, PCI topology, or UART/boot log. The same page says other available 4700S images failed on BC-250, but those reports are also unsourced in the guide. Pinned the source revision in `SOURCES.md` and `logs/4700s-c08-on-bc250-claim.md`. The anecdote remains non-evidence for the 4700S internal GPU or cross-platform BIOS compatibility.

## 2026-11-27 continuation: bound missing 4700S factory BIOS versions

Extended the factory-image search to historical community BIOS bundles and owner reports. TechEnclave posts report C04 on retail boards, but the available BIOS ZIP contains only C06–C0A; no C04/C05 image was located. C03 release notes explicitly support both 8 GB and 16 GB systems, while the only identified 16 MiB factory-dump lead is gated and describes a 16 GB board. Therefore the available update packages do not resolve SKU-specific factory NVRAM or board variation. Updated `SOURCES.md` and the availability log. Rechecked the manifest, found stale entries for those two edited files, and refreshed them; this documents a bounded search result, not proof that private or unindexed dumps do not exist. No system or hardware was modified.

Removed a duplicated photo-gallery paragraph in `PCB_COMPARISON.md`; no electrical inference changed. Recomputed the documentation/artifact hashes after the edits and verified the listed files with `sha256sum -c logs/SHA256SUMS`.

## 2026-11-27 continuation: recheck purchase-price evidence

Opened both Romanian OLX listings directly after the prior market note had recorded one at 535 lei. The current page and its description show 500 lei for that standalone kit; the second post also shows 500 lei, each with seller-offered local testing. Corrected `SOURCES.md`, `logs/boardview-market-recheck-2026-11-27.md` and the purchase discussion in `FINAL_REPORT.md`. The user's possible 400 lei offer remains unconfirmed, and the capacity of their specific listing is unknown, so the recommendation now explicitly says to verify whether it is the 8 GB or 16 GB variant before valuing it. These are asking prices and seller claims, not inspection results. No contact or purchase occurred.

## 2026-11-27 continuation: resolve the 4800S fuse-read address namespace

Traced the `0x3ec28` argument through the 4800S GFX PEI local read helper. The accessor aligns the argument, writes it through an index aperture at context-base offset `0xb8`, then reads a dword through the adjacent `0xbc` data aperture. Compared this code shape with coreboot `amdtool/smn.c`, pinned the upstream commit, and preserved the source/hash. This supports classifying `0x3ec28` as an SMN index for this 4800S path rather than a direct MMIO offset. The context base translation, register fields and following writes remain unresolved; nothing is transferable to the 4700S from this finding. Added `logs/4800s-smn-fuse-register-access.md` and cross-referenced the register map and report. Static analysis only; no register or hardware access.

Extended that follow-up to the retained Linux/AMDGPU source trees and generated GC 10.1 headers. No exact register name or address definition was located, and exact web searches yielded no attributable AMD register map. Recorded this bounded negative result in the SMN trace: the access namespace is now better identified, but the bit fields remain unresolved and may require vendor-only documentation.

## 2026-11-27 continuation: add a functional PS5 Oberon compute reference

Found public repository `LEE-CHENYU/ps5-rocm`, pinned it to commit `150e7d3926ce3540ae64742dd4529eac7dad22d8`, and preserved its scripts, patches, test sources, output logs and license. Audited its saved phase-4 output: the owner reports `AMD Custom Zen 2 (Oberon)`, `gfx1013`, 18 HIP multiprocessors, five 1M-element vector-add runs with zero mismatches, and five SGEMM runs with max absolute error `2.15e-6`. Its capability log reports 5.24 TFLOP/s FP32 and successful allocation of 11 GiB; the repo's own README interprets 18 multiprocessors as 36 nominal PS5 CUs, while its saved `rocminfo` capture lacks the direct CU line. I therefore record direct kernel correctness, but caveat 36 as repository interpretation/nominal topology. This is materially better evidence that the sibling PS5 GPU design can compute when initialized, not proof of any 4700S unit's health or endpoint. The PS5 setup requires custom platform/kernel and BC-250 memory/TLB patches; no partial-CU experiment appears in the repo. Added `logs/ps5-oberon-gfx-compute-evidence-2026-11-27.md`, cross-referenced the final, Linux and performance analyses, and revised wording that had treated gfx1013 as simply unrelated to the PS5-derived 4700S. No PS5/BC-250 test was run here and the active machine was untouched.

## 2026-11-27 continuation: audit a BC-250 VCN power-domain report

Pinned `thelamer/bc250-vcn` at `e53aa40d8a51c11a1a0fa939928164938924c4b0` and preserved its README. It reports VCN 2.0.3 listed with harvest zero and an SMU power-domain transition, but says a separate clock/reset/isolation gate still prevents command submission. The single-file snapshot includes no raw captures or code, so this remains an owner-reported, unverified result. VCN is distinct from the GFX shader complex; the only value for this investigation is reinforcing separate discovery/power/clock/reset/command milestones. Its internal SMU function/domain/register details are explicitly non-transferable; no tool was run and no register or firmware was changed. Added source, evidence-grade and limits to the SMU/PSP, hypothesis, experiment and README docs.

## 2026-11-27 continuation: add offline SPI backup consistency checker

Added `scripts/verify-spi-backups.py` for the eventual physical-board phase. It reads two files only, checks the documented default 16 MiB size (overridable after chip identification), rejects empty/uniform images, reports SHA-256 and byte mismatches, and explicitly limits what a pass proves. Linked it from the backup procedure and README. No hardware interface was opened and no firmware was read or written. Per session instruction, no tests were run; source was reviewed manually.

## 2026-11-27 continuation: audit firmware and unlock-source coverage

Reconciled the acquisition manifest against the extracted firmware roots and pinned community sources. Confirmed six acquired 4700S update releases (C03, C06–C0A), separate C08/C0A community Setup images, five public BC-250 update/base bundles plus modified P5/MeiMei/Robin material, two 4800S full SPI images, and preserved GPU/CPU unlock and SMU-research repositories. The concrete gaps remain 4700S C04/C05 binaries and SKU-identified 8/16 GB full SPI reads; the only noted 16 GB dump lead is gated. Recorded scope and artifact paths in `logs/acquisition-coverage-audit-2026-11-27.md`; this does not claim private/unindexed coverage. No archive was executed or firmware modified.

## 2026-11-27 continuation: narrow the Linux PCI-ID branch for future 4700S capture

Preserved the installed PCI ID Project database snapshot (hwdata 0.413, 2026-10-31) and compared Ariel/Cyan identifiers with the pinned AMDGPU v7.3.5 ID table. The database calls `1002:13E9` Ariel/Navi10Lite and lists PS5/Cyan entries `13DB/13FB/13FC` plus BC-250 `13FE`; the kernel source matches the latter IDs to Cyan Skillfish but does not contain `1002:13E9`. `1022:13E9` is a separate chipset function. This gives a concrete post-enumeration driver check but no verified 4700S device ID; adding a PCI match would not activate absent/uninitialized hardware. Added the exact evidence and capture guidance to `logs/4700s-candidate-pci-id-audit-2026-11-27.md`, `LINUX_DRIVER_ANALYSIS.md`, and `EXPERIMENT_PLAN.md`. Static only; no device or driver state changed.

Extended the PCI-ID audit after noticing `1002:145A` is named “Dummy Function (absent graphics controller)” in the preserved database. The current public index associates its only observed instance with subsystem `1002:1681` (Rembrandt), class 130000 and 16 GT/s ×16; `1022:145A` is a separate Zeppelin/Raven/Raven2 function. No evidence ties either placeholder to 4700S, so they are explicitly not treated as expected 4700S GPU IDs. Added this evidence limit to the PCI-ID audit, driver analysis and source index. No physical PCI state changed.

## 2026-11-27 continuation: recheck public GFX-rail evidence

Repeated exact public searches for the 4700S rear-board label `TP_APU_VDDCR_GFX_RUN_B`, board number `109-S04840-00C`, and schematic/boardview combinations. The indexed results exposed the known user-manual overview and owner photo essay, but no stock rail voltage, regulator/net mapping, enable sequence, or schematic. Appended the search boundary to `logs/boardview-market-recheck-2026-11-27.md`. This neither disproves GFX power circuitry nor changes the electrical-feasibility assessment; the needed measurement remains a passive stock-boot capture at the labeled point on an actual board.

## 2026-11-27 continuation: add a specimen acquisition checklist

Added `ACQUISITION_CHECKLIST.md` for a possible real 4700S purchase. It turns the project's decision boundary into checks for SKU/memory capacity, cold POST with a discrete GPU, stock platform function and preserving an unmodified specimen. It explicitly values the integrated GPU at zero, distinguishes soldered GDDR6 from removable RAM, and summarizes why 400 RON is reasonable only if the CPU/board kit is useful independently. Linked it from README. This does not verify the user's particular seller or offer; no contact or purchase was made.

## 2026-11-27 continuation: recheck the gated factory-dump lead

Searched the exact filename `W25Q128JV@SOIC8.BIN` and board-specific 4700S dump title. Public indexing returns the same EletrônicaBR file listing for a claimed 16 GB / 109-S04840-00C specimen; it explicitly requires credits or VIP access. No independent downloadable mirror or file hash surfaced. Updated `logs/4700s-factory-capture-availability-2026-11-27.md` to make clear this is one unverified gated lead, not an acquired full-SPI artifact; no access control was bypassed. The actual 8 GB and 16 GB board captures remain missing. Recomputed the changed log's manifest entry and checked all manifest rows.

## 2026-11-27 continuation: down-rank a shared GFX PCD anomaly

Compared the BC-250 P5 GFX PEI/DXE path directly against the 4700S PCD finding. BC-250 also makes an 8-byte Set64 call to a 16-bit `0xe6` datum (default `0x177`), its provider rejects the width, and its GFX DXE has the analogous Get64/ATOM destination flow. A bounded scan of BC-250 P5 disassembly found no other direct literal-token caller through DXE PCD Set64/Set64Ex slots; computed or indirect writers remain possible. Since the live BC-250 GPU is visible and initializes, the static mismatch alone cannot explain 4700S GPU absence. Added the cross-check and explicit uncertainty about both runtime pointer values to `logs/bc250-gfx-atom-pcd-cross-check.md`, `GPU_INITIALIZATION.md`, `FINAL_REPORT.md`, and README. Static source/image analysis plus existing read-only capture only; no live firmware variables were read and no hardware state changed.

Made that negative-result scan reproducible with `scripts/scan-pcd-disassembly-writers.py`. It scanned the 21 x64 assembly listings currently retained for BC-250 P5 and found zero literal `0xe6` candidates at the selected DXE PCD Set64/Set64Ex slots; its TSV is `logs/bc250-pcd-e6-dxe-writer-scan.tsv`. Narrowed the log wording to this selected listing corpus: it is not a firmware-wide scan, and un-disassembled modules, computed or indirect writes remain unexamined. No test suite was run.

Expanded the scan to the full extracted BC-250 P5 UEFI executable set, superseding the earlier 21-listing coverage. `scripts/scan-pcd-pe32-writers.py` disassembled 171 x64 PE32 images with zero objdump failures and found zero direct literal-token `0xe6` Set64/Set64Ex candidates. The existing TE scanner processed 55 TE images with zero failures and found exactly one literal-token PCD PPI setter: the known GFX PEI Set64 at slot `+0x48`. Saved both outputs as `logs/bc250-pcd-e6-pe32-writer-scan.tsv` and `logs/bc250-pcd-e6-te-writer-scan.tsv`; refined `logs/bc250-gfx-atom-pcd-cross-check.md` to distinguish this wider result from complete dataflow analysis. The runtime token value is still unknown because indirect, computed or non-PCD updates remain possible.

## 2026-11-27 continuation: recheck 4700S-on-BC-250 boot claims

The current BC-250 Hub firmware page repeats the conflicting “none boot” and “C08 booted with external GPU” reports. It adds no ROM hash, raw log, PCI topology or graphics result; recorded as current-page corroboration only. No change to the conclusion that the reports do not demonstrate 4700S onboard GPU enumeration. Detailed audit: `logs/4700s-c08-on-bc250-claim.md`. Static public-source check only; no hardware or firmware changed.

## 2026-11-27 continuation: separate PSP-private and Xtensa SMU message namespaces

Cross-checked ABL SVC `0x28` message argument `0x0b` against the extracted Xtensa queues. The ABL strings call the private PSP→SMU command `ChangeGfxMode`, but the separately decoded host queue-0 `0x0b` is mapped by BC-250 queue documentation as `RequestCorePstate`. The communities' notes explicitly identify these as separate interfaces. Therefore queue-0 slot presence cannot establish support for the ABL graphics-mode request. Added the boundary and the exact missing discriminator to `logs/abl/svc28-smu-message.md` and `SMU_PSP_ANALYSIS.md`. This narrows the static claim; no runtime command or hardware operation was performed.

## 2026-11-27 continuation: search related PSP bootloader for SVC dispatcher

Extracted the signed 4800S PSP bootloader body from an already archived full SPI image and analyzed it with Ghidra 12.2 ARM LE. The decoded listing contains no SVC instruction or ChangeGfxMode string. Its SVC-vector-like target resolves under linear disassembly to cache-maintenance code, so runtime mapping/ownership is unclear and the check is inconclusive. This cannot establish 4700S SVC behavior; the examined 4700S update packages lack a bootloader entry. Saved body, manifest, Ghidra listings, and Java export script; detailed scope/repro: `logs/psp-svc-dispatcher-cross-platform-check.md`. No hardware or firmware changed.


## 2026-11-27 continuation: trace ABL SVC 0x28 into both 4700S trusted-OS dispatchers

Analyzed the 0.20.0.A and 0.20.0.B signed trusted-OS bodies with Ghidra ARM LE v7, then read the callback pointer initialized at body offset 0x3cc. The SVC vector handler at 0x240 calls the pointer; the stored Thumb entries resolve to each image's outer dispatcher (0x4439 / 0x453d). Both route ordinary IDs into a worker whose service table starts at 0x51; lower IDs such as ABL's 0x28 return status 9. A special context branch returns 0x0e for IDs other than 0x75. This conflicts with PSPReverse's “send message to SMU” table label and substantially weakens the claim that the retained ABL ChangeGfxMode call can succeed. The board's live PSP context and possible alternate dispatcher remain unknown. Added exact offsets/control flow and reproduction pointers to `logs/psp-trusted-os-4700s-svc28-dispatch.md`; corrected the ABL/SMU analysis, hypotheses and final synthesis to call this an attempted, unresolved request. No SVC was invoked and no hardware/runtime state was changed.


## 2026-11-27 continuation: BC-250 control shows TOS SVC rejection is not SKU-specific

Extracted BC-250 P5 trusted-OS 0.1C.0.3 and analyzed it with the same Ghidra ARM workflow used for 4700S TOS 0.20.0.A/B. Its vector callback pointer at body offset 0x3cc resolves to dispatcher 0x4544; the inner worker at 0x46a0 uses the same 0x51 lower service bound and returns status 9 for SVC IDs below it. Its privileged-context branch also restricts service IDs. BC-250 P5 ABL1 contains the same SVC 0x28 GFX-mode call, and BC-250 is the working GPU reference. Therefore the TOS table result is a generic service-context boundary, not evidence that the 4700S-specific ABL request fails or that this is the disable mechanism. It indicates PSPReverse and the analyzed TOS likely describe different call contexts/interfaces. Added BC-250 body, manifest and Ghidra instruction/function exports; expanded `logs/psp-trusted-os-4700s-svc28-dispatch.md`; revised the core analysis to remove the earlier implication that success was doubtful based on TOS alone. No runtime command, system modification or hardware change.


## 2026-11-27 continuation: scope the public SVC 0x28 table to SEV

Re-read the pinned PSPReverse syscall-table entry and its `Used by` field: the documented 0x28 “Send message to SMU and get result” service lists SEV, but not ABL, and the argument registers are blank. Combined with the identical low-ID rejection in 4700S and BC-250 P5 trusted-OS dispatchers, this confirms that the public table is not an ABL-specific handler trace. The ABL source itself labels its message arguments, but the runtime SVC namespace/receiver is unresolved. Revised `logs/abl/svc28-smu-message.md`, the ABL comparison, source index, firmware/initialization analysis and synthesis to make this distinction explicit. No runtime service was invoked.


## 2026-11-27 continuation: show the GFX-mode call is non-fatal in all sampled ABLs

Parsed the preserved Capstone call windows for all nine ABL1 bodies (4700S C03/C06/C07/C08/C09/C0A and BC-250 P2/P3/P5). In every build the direct BL to `GnbSmuRequestChangeGfxModeCAR` is followed immediately by `ldr r0,[r4,#4]`; the helper return in r0 is overwritten without a test, and subsequent initialization continues. The helper does log a nonzero SVC status, but the calling phase treats this as best effort rather than a fatal gate. Added the exact per-build addresses and interpretation limits to `logs/abl/gfx-mode-return-status-audit.md`; linked it from the ABL/SMU, GPU initialization, hypotheses, README and final synthesis. Exact-name searches of retained sources did not find a mode enum or documented meaning for mode zero; that remains unknown. Static firmware analysis only; no service or hardware was touched.
## 2026-11-27 continuation: identify unresolved ABL1 entry continuation

Inspected the C0A Ghidra listing and byte-level entry stub, then extracted the dword at body offset `0x10` for all nine retained 4700S/BC-250 ABL1 bodies. Each is a Thumb-tagged indirect-call target whose numeric value is outside that body's raw RVA range; the value is reused by identical builds and changes in later releases. Because the ABL load base and PSP runtime map are not available, the target cannot yet be resolved or called an SVC handler. This is a concrete lead to resolve through package load/relocation metadata, and it remains distinct from the trusted-OS dispatcher trace. Documented the exact table, reproducible snippet and interpretation limits in `logs/abl/abl-entry-indirect-target-audit.md`, with a cross-reference in `SMU_PSP_ANALYSIS.md`. No firmware, hardware or running system was modified.

## 2026-11-27 continuation: correct incomplete PSPTool ABL extraction and rerun comparison

Audited the `$PS1` length fields after finding the ABL entry's indirect target numerically outside the old body. PSPTool's `get_signed_bytes()` truncates these compressed ABL1 entries to `size_signed` even after decompression, while header `size_uncompressed` is about 91–95 KB. The prior `abl-body`/`abl-matrix` files and Ghidra export covered only ~47–49 KB; their whole-image negative findings are withdrawn. Added `scripts/extract-full-abl-body.py`, which decompresses the stored zlib stream and checks the exact `$PS1 size_uncompressed`, then generated full bodies and SHA-256 manifest for all nine 4700S/BC-250 images. Reran the GFX helper/caller analysis on every complete body: one direct caller per sampled image, same offsets and immediate ignored return as before. Updated the matrix, audit docs and final report to mark the correction and bounds. Audited the retained trusted-OS entries separately: their `$PS1 size_uncompressed` is zero and stored body length equals size_signed, so this specific length mismatch does not apply to those dispatcher artifacts. No hardware, firmware or running configuration was modified.

## 2026-11-27 continuation: compare ABL4 memory commands across platforms

Used the corrected full-body extractor on ABL0–ABL4 from 4700S C0A and BC-250 P5. Full ABL4 code contains paired, aligned `svc #0x28` calls in both builds: `r0=7` beside `GnbSmuPStateChangeCAR`/`PSPSMC_MSG_SwitchToStartupDfPstate`, and `r0=0xd` beside `GnbSmuSwitchToMemTrainingPstateCAR`/`PSPSMC_MSG_RequestMemoryTraining`. This gives a second, independent ABL call family using the same supervisor-call number as ABL1's GFX request, with distinct message IDs, but still does not identify the runtime SVC receiver. Saved the cross-platform call-site evidence in `logs/abl/abl4-pspsmc-memory-requests.md` and the complete ABL0–4 body hashes in `extracted/psp/abl-all-full/manifest.json`. No SVC was invoked and no hardware/firmware changed.

## 2026-11-27 continuation: audit PSPTool length mismatches across preserved PSP entries

Scanned every `$PS1` payload in `extracted/psp-uncompressed/` for `size_uncompressed` versus actual decompressed output length. Found 50 mismatch records, all duplicate ABL0–ABL4 payloads in C0A and BC-250 P5 copies; the two current trusted-OS bodies have no compressed stream and are unaffected. Extracted full ABL0–ABL4 bodies for both products using the new zlib-validated routine (4700S ABL0–4: 7,952 / 91,120 / 30,336 / 81,104 / 87,984 bytes; BC-250 P5: 7,952 / 94,624 / 30,336 / 85,200 / 92,096 bytes). Their manifests and hashes are at `extracted/psp/abl-all-full/manifest.json`. Added the source-level cause and audit scope to `logs/abl/full-body-extraction-correction.md`; no firmware or hardware was changed.

## 2026-11-27 continuation: rerun headless disassembly on full C0A body

Imported the corrected 91,120-byte 4700S C0A ABL1 body into Ghidra 12.2 ARM:LE:32:v7 with the local Java runtime. Exported 8,242 decoded instructions/81 functions; auto-analysis stops at 0x10fc4 within a 0x163f0-byte body and still omits the known 0x58a8 GFX helper/SVC 0x28 at 0x58cc that Capstone and string context verify. Thus even full-size Ghidra output is not whole-body coverage; previous Ghidra negative claims are explicitly bounded. Reproduction and coverage counts: `logs/abl/ghidra-full-body-c0a.md`; export files: `disassembly/abl-c0a-full/`. No system or hardware change.



## 2026-11-27 continuation: derive and apply ABL runtime load map

Used the full ABL0 Thumb listing to trace its own runtime loader: C0A and BC-250 P5 have byte-identical 7,952-byte ABL0 bodies; the mapped ABL0 main function loads ABL stages 0x31–0x34 at 0x57000, computes entry 0x57100, then branches there. This resolves the Thumb pointers at ABL1 body offset 0x10 to valid in-body functions for C0A and P5. Rebased and Thumb-seeded Ghidra output exposes the C0A ABL1 graphics helper (`svc #0x28`) and caller at proper runtime addresses. It confirms the request is in the stage's active flow but does not reveal the SVC receiver, define mode zero, or show the GPU becomes enumerable. Created `logs/abl/runtime-load-map-and-svc-context.md`; corrected earlier unresolved-pointer and base-zero disassembly notes so they are explicitly superseded. No service was invoked, no hardware/register state was read or written, and no firmware or boot configuration was changed.


## 2026-11-27 continuation: extend ABL load map across firmware generations

Extracted and hash-compared ABL0 from all nine retained 4700S/BC-250 update images, then traced each entry using Capstone. ABL0 maps at 0x54100 throughout; early C03/C06/C07/C08 plus BC-250 P2/P3 load ABL1 code at 0x56100, while C09/C0A and BC-250 P5 load it at 0x57100. All nine ABL1 Thumb entry pointers now map to in-body function prologues under the correct version-specific base. Added `scripts/audit-abl-runtime-map.py` and `logs/abl/abl-runtime-map-matrix.tsv`; expanded the load-map analysis and main report. This confirms where to decode the GFX request in the sampled packages, not whether the request succeeds or the GPU is recoverable. A 4800S ABL0 entry uses an uncompressed `$PS1` format and was intentionally excluded from this zlib-only matrix. Nothing was written to firmware or hardware.

## 2026-11-27 continuation: refresh the live BC-250 read-only baseline

Re-ran the existing read-only capture script on the confirmed Bazzite BC-250 and preserved an independent snapshot under `logs/live-bc250-2026-11-27-refresh/`. PCI confirms graphics 1002:13fe behind the Ariel bridge, with audio and PSP sibling functions; amdgpu/KFD report the 24-CU gfx1013 topology. RADV 26.3.1 enumerates the adapter as an integrated GPU with a graphics/compute/transfer queue and no presentation support. Its advertised memory heaps total about 14.91 GiB; sysfs and AMD-SMI separately show a 512 MiB visible VRAM window plus roughly 14.75 GiB GTT. These are driver-reported memory properties, not physical partition measurements or successful full allocation. Firmware versions and telemetry limitations are summarized in the new capture README. No Vulkan workload was dispatched; no register or firmware was written; no configuration or boot setting was changed; no reboot occurred. Updated Linux-driver, performance and final report references.


The refreshed RADV-only Vulkan dump is byte-for-byte identical to the earlier same-day RADV dump (84,191 bytes), so the adapter identity, headless compute queue and advertised memory heaps were stable across the two captures. Other capture files differ in formatting or coverage and are not used for this identity check.


## 2026-11-27 continuation: audit PSP bootloader availability across retained images

Parsed the existing PSP directory inventory by image. No retained 4700S C03/C06–C0A or BC-250 stock/modified image has a type-0x1 `PSP_FW_BOOT_LOADER` entry; the two 4800S SPI images share one 0.2C.0.6 entry and wrapper hash. Confirmed BC-250 P5 and AMD 4700S C0A are 16 MiB image inputs, so their absence is not merely due to extracting a BIOS-region fragment. Added a reproducible inventory script and per-image TSV, documented the interpretation boundary, and updated the SVC cross-platform and final analyses. The missing handler may be in immutable PSP ROM; the related 4800S binary did not resolve it. No live service or hardware was accessed.


## 2026-11-27 continuation: recheck 4700S Romanian asking prices

Reopened the two OLX pages previously used in the acquisition estimate. At this check, one lists the standalone 16 GB kit for 535 lei and the other for 500 lei; both offer local testing. One page appeared as 500 lei in an earlier same-day index observation, so the report now describes the page-specific latest check and treats asks as changeable. The user's possible 400 lei negotiation is still unconfirmed; no seller was contacted. Updated `logs/boardview-market-recheck-2026-11-27.md` and item 7 of `FINAL_REPORT.md`.

## 2026-11-27 continuation: trace 4800S PCD database extension into the iGPU gate

Static disassembly of the retained 4800S `PcdPeim` now resolves how the PCD HOB handles the all-SKU extension: it allocates `Length + LengthForAllSkus`, zeros that data area, and copies only raw `Length`. Token `0xcb` is UINT16 at offset `0x75a` while raw Length is `0x680`, so its byte is initially zero in that HOB absent an intervening writer. The 4800S GFX PEI reads the token with Get8 and branches to the literal `iGPU is disabled` exit on zero. A bounded binary-listing review also found two later DXE Set8-shaped writes of zero to that token; they occur after PEI and do not establish an earlier override or a user-facing control. This strengthens the conclusion that the sampled 4800S firmware takes an explicit software-disabled path by default, but does not identify the 4700S mechanism or transfer the PCD to it. Added `logs/4800s-pcd-gfx-disable-gate-trace.md` and updated the hypothesis, initialization, README and final synthesis. The PCD-name table is absent, dynamic/computed writers and runtime behavior remain unverified. Static analysis only; no hardware, PCD service, register or firmware was touched.

## 2026-11-27 continuation: cross-reference the 4700S attribute-2 range as likely graphics UMA

The 4700S GFX PEI's private memory-info-style payload uses 24-byte records with Base/Size/Attribute/Reserved fields and clears Base/Size for attribute value 2 when PCD token 0x4b is zero. Public AMD AGESA documentation defines the standard AmdMemoryInfoHob's matching descriptor layout and says its UMA ranges are reserved for graphics display; an AMD-authored VanGogh reference header assigns `AMD_MEMORY_ATTRIBUTE_UMA` the value 0x2. This makes the 4700S descriptor's UMA meaning a strong cross-reference, but not a proven structure identity because the 4700S caller uses a private GUID, not the public AGESA HOB GUID. Added a dedicated source-backed note and corrected the hypothesis/final report wording to say “likely UMA” and distinguish this memory-range suppression from PCI/GPU power activation. Sources: official AGESA PDF and AMD-authored EDK II patch, linked in the note and `SOURCES.md`. No binary or hardware state changed.
## 2026-11-27 continuation: cross-check token-gated SMN indices in 4800S GFX PEI

Compared the two SMN-style indices gated by 4700S/BC-250 token 0x4b/0x82 against 4800S GFX PEI. The 4800S graphics PEI also touches indices 0x101234d0 and 0x1012349c when a separate PCD token 0xe7 is nonzero, but with different masks/values. This is useful evidence that these indices occur in a graphics-initialization context; it does not name their fields or prove the 4700S PCD's effect is GPU endpoint activation. Recorded the comparison and its strict interpretation boundary in `logs/4700s-pcd-4b-multi-consumer-gate.md`. Static firmware analysis only; no system or hardware changes.

## 2026-11-27 continuation: check exact firmware SMN indices against public Linux register maps

Searched public Linux AMDGPU register sources for firmware indices 0x1012349c and 0x101234d0. Upstream Linux NBIO v6.1 code names nearby addresses 0x10123488, 0x1012348c and 0x10123494 as RCC BIF strap registers, but does not map the two exact addresses. This is only a nearby-address clue from a particular NBIO generation, not a valid field-name transfer to 4700S. Updated the multi-consumer gate note with the source and explicit limitation. No hardware access or system change.

## 2026-11-27 continuation: consolidate the sampled 4700S graphics firmware path

Cross-checked the existing ABL1, GFX PEI/DXE, PCIe/NBIO/SMU and PSP inventory traces to distinguish known graphics-related code from actual GPU bring-up. The samples contain an early conditional graphics-mode request, a likely UMA/memory-description path, GDDR6/UMC metadata generation and several policy-gated indexed writes; none of the traced 4700S paths yet demonstrates PCI GPU exposure, GFX IP power/reset/clock release, CU activation or shader execution. BC-250 has the larger GFX PEI/table path and PSP IP-discovery object. Added a linked, evidence-bounded path census and cross-referenced it in the final report and source index. Static analysis only; no machine or hardware state changed.

## 2026-11-27 continuation: resolve ordered GFX gates in related 4800S firmware

Traced the complete 4800S GFX PEI control sequence and decoded PCD datum offsets for tokens 0xcb, 0xe7 and 0xc2. The master 0xcb gate logs `iGPU is disabled` and jumps over later work when zero; after it passes, 0xe7 gates a graphics/NBIO indexed-write batch; later 0xc2 gates the GfxCuDownConfig fuse/status path. All three values are in the zeroed PCD extension in the retained image. Focused direct-token writer scans for c2/e7 found no candidates in 49 PEI TE bodies, 180 PE32 bodies/81 PE32+ disassemblies, or 174 x64 PE32 images; these are heuristic bounds, not runtime proof. Added `logs/4800s-gfx-gate-hierarchy.md` and cross-referenced initialization, firmware comparison, hypotheses, register map, README and final report. This is a 4800S comparator only; no equivalent 4700S three-gate path has been established. No firmware, registers or hardware changed.


## 2026-11-27 continuation: independently verify 4800S PCD service slots

Cross-checked the 4800S GFX PEI accessors against the retained, pinned EDK II `PCD_PPI` header: IA32 slot `+0x04` is Get8 and `+0x18` is GetBool, matching the caller sequences for tokens 0xcb/0xc2 and 0xe7. Recorded the ABI check and bounded zero-default inference in `logs/4800s-pcd-getter-slot-crosscheck.md`. The values begin zero in the observed PCD HOB construction path, but no direct-writer scan proves they remain zero at runtime; the result is a 4800S comparator only and does not establish the 4700S mechanism. Static analysis only; no system or hardware state changed.

## 2026-11-27 continuation: decode every 4700S GFX PEI entry callback

Followed the pre-entry function-pointer dispatcher beyond the direct-call CFG. Decoded all three callback records in C03 and C0A (C06–C0A share the C0A executable body): two predicate/action pairs end in no-op actions; the third conditionally applies processor debug/HDT state through MSR C001100A and DR/CR registers. No first-stage callback action performs GPU endpoint, IP power/reset/clock or CU configuration. Recorded the full C03/C0A address and condition trace in `logs/4700s-gfx-pei-callback-table-complete.md`; updated the entry trace, GPU initialization, README and final report. This closes one indirect dispatch branch only; other PCIe/NBIO/SMU/PSP/DXE paths remain. Static firmware analysis only; no live state or hardware was changed.

## 2026-11-27 continuation: correlate gated SMN indices with generated NBIO block map

Archived a pinned upstream Linux NBIO v6.1 offset header and added a small reproducible range-check script. With an explicitly candidate NBIO base of 0x10120000, the 4700S/BC-250/4800S-shared graphics-path indices 0x1012349c and 0x101234d0 resolve to 0x349c and 0x34d0, both within Linux's generated RCC/BIF strap-decoder address block. This strengthens a register-family lead but does not name either register, establish the 4700S IP revision/base mapping, or demonstrate a GPU-enable effect. Updated register map, initialization, strap hypothesis, source catalog and dedicated correlation log. Script reproduction succeeded; source and modified-file hashes are recorded and checked. No live register access or hardware/system changes.

## 2026-11-27 continuation: corroborate candidate NBIO base against named Linux SMN address

Downloaded the pinned upstream Linux NBIO v6.1 implementation and matched its `smnRCC_BIF_STRAP2=0x10123488` address to generated register slot 2 at block base 0x3480: `0x10120000 + 0x3480 + 4*2 = 0x10123488`. This independently corroborates the candidate base and dword-slot mapping for NBIO v6.1. The two firmware indices map to block slots 7 and 20, which remain unnamed in the generated header. Updated the earlier tentative note and register documentation to make this stronger-but-bounded conclusion explicit. Reproduction now reports slots 0x7 and 0x14. This remains a Linux v6.1 comparison, not evidence that 4700S implements that revision or that these writes activate its GPU. No live registers/hardware/system changed.

## 2026-11-27 continuation: decode candidate NBIO 2.3 strap registers and correct the PCIe-write interpretation

The older Linux NBIO 2.3 generated maps resolve the two firmware addresses more specifically than the v6.1 range check: 0x1012349c's low offset matches `RCC_DEV0_PORT_STRAP0`, and 0x101234d0 matches `RCC_DEV0_EPF0_STRAP2`. The v2.3 mask header names bit 2 of the former `STRAP_ACS_EN_DN_DEV0` and bit 17 of the latter `STRAP_ACS_EN_DEV0_F0`, matching exactly the firmware's set masks. If 4700S uses compatible NBIO 2.3 semantics, these operations configure PCIe Access Control Services, not GPU power/reset/CU activation. This weakens the idea that these particular writes expose the GPU; it does not resolve the token's separate likely-UMA and unknown-SMU effects or prove the 4700S IP revision. Expanded `map-nbio-smn-index.py` to match legacy generated `cfg*` offsets; preserved both headers; updated register map, initialization analysis, strap hypothesis, source index, README and final report to correct prior register-unknown wording. Analysis only; no live access or system/hardware change.

## 2026-11-27 continuation: cross-validate 4700S NBIO writes against older Linux register definitions

Pulled the pinned Linux NBIO 2.3 offset and mask headers. The same register slots resolve two ways: MM register slots 7/20 with NBIO BIFDEC1 base 0x3480 produce low offsets 0x349c/0x34d0; generated cfg names at those offsets are `RCC_DEV0_PORT_STRAP0` and `RCC_DEV0_EPF0_STRAP2`. The associated NBIO 2.3 masks define bit 2 as downstream-port ACS enable and bit 17 as function-0 ACS enable, matching the firmware operations exactly. Thus, if 4700S uses this compatible NBIO generation, its PCD-gated writes enable PCIe ACS features, not GPU clocks/power/CUs. NBIO v6.1's nearby named SMN strap address corroborates the 0x10120000 base, but cannot confirm the 4700S IP version. Updated the hypothesis and report to downgrade these writes as direct resurrection candidates, preserved source headers and hashes, and expanded the mapping utility to print candidate slot/name matches. Reproduction output and all 564 hashes verified. No live register writes or hardware changes.

## 2026-11-27 continuation: check NBIO family relevance against live BC-250 IP discovery

Cross-referenced the preserved BC-250 firmware/sysfs IP-discovery table (38/38 entries match) with upstream Linux's HWID enum. NBIF HWID 108 is NBIF and reports version 2.1.1 on the live BC-250. Pinned Linux v7.3.5 groups NBIO 2.1.1 with `nbio_v2_3_funcs`, so the NBIO v2.3-compatible register family is directly relevant to the working reference platform. This increases confidence that the ACS names are meaningful for BC-250 and a likely related ASIC family, but still does not prove 4700S's IP revision or its runtime writes. Added exact source links/hashes and scope limits to the mapping note and source catalog. No live access beyond retained read-only baseline; no changes to reference system.

## 2026-11-27 continuation: decode the related 4800S writes to the same PCIe strap pair

Applied the NBIO 2.3 masks to the separately observed 4800S GFX PEI writes at 0x1012349c/d0. The 4800S path sets downstream-port ARI, and sets EPF0 SR-IOV enable, encodes 8 VFs, enables MSI per-vector masking and ARI. This independently shows that graphics-initialization code uses the same address pair for PCIe capability policy on a related platform. It further weakens the hypothesis that the 4700S's pair are GFX engine enables, while not proving 4700S NBIO revision or live strap state. Added exact mask/value arithmetic to the cross-reference log and summarized it in initialization, README and final report. Static only; no hardware/system changes.

## 2026-11-27 continuation: resolve SMU DXE token getter ABI and trace its source word

Rechecked `AmdNbioSmuV10Dxe` at C0A VA 0x64a against the retained EDK II x64 native `PCD_PROTOCOL` field order. The earlier SMU note incorrectly called the `+0x08` slot Get16; it is Get8 (SetSku is at offset 0, Get8 at +8). The routine loads token 0x120 and 0x121 as 32-bit source words, and zero token 0x4b clears bit 6 in the first word before passing it through low-level indexed configuration helpers. The destination operands include 0x03b109a0–0x03b109ac and remain semantically unmapped, so the path is not evidence of a GPU-enable command. Added a dedicated trace, corrected SMU and cross-module docs, and linked the ABI source. Static disassembly only; no live register/hardware changes.
## 2026-11-27: 4700S SMU PCD gate traced into Q2 mailbox

Continued the C0A `AmdNbioSmuV10Dxe` trace: the value returned by record accessor `[record+0x0e]` is the command ID passed to helper `0x2ee8`, which sends a Queue 2 SMU mailbox message with five arguments. PCD token `0x120` supplies argument slot 2 (`0x03b109a0`); when token `0x4b` is zero, bit 6 of that argument is cleared. Q2 command/response/argument addresses and 4-byte argument stride independently match the retained BC-250 community sender source. The numeric command ID remains data-driven and unmapped, so the finding does not identify GPU enablement or a GPU control. Updated trace and SMU inventory. Static disassembly only; no system/hardware state changed.

## 2026-11-27: SMU token path identified as post-CCX feature policy

Resolved the context around the Q2 send. The DXE module maps protocol GUID `addf9be3-1eb8-4472-95d1-f8cdde58e5bb` to `AmdCcxDxeInitComplete` in the retained DxeCore GUID/name table and registers callback VA `0x4b4` through an event/`RegisterProtocolNotify` helper. The callback strings identify it as `CallbackAfterCcxDxeDone` and log PCD tokens `0x120` and `0x121` as `AllSmuFeatureControlDefines`. Token `0x4b` clears bit 6 in the first word before sending it in a Queue 2 mailbox argument. The data-driven SMU message ID and PMFW feature-bit name remain unresolved, so this looks like post-CCX SMU feature policy and does not establish GPU endpoint activation. Updated SMU, GPU-path, register-map, hypothesis and report wording. Static analysis only; no system/hardware state changed.


## 2026-11-27 continuation: SMU policy command is selected from a custom HOB

Traced the C0A SMU DXE callback's command-table input. Helper VA `0x4c24` searches HOB GUID `30b174f3-7712-4cca-bd13-d0b8a8801997` and returns its payload; the parser filters record rows, then the callback selects a unique row with dword `[row+8] == 0` and takes its command ID from `[row+0xe]`. The same GUID occurs in multiple PEI executable bodies, but the producer is not identified yet; GUID occurrence alone is not producer evidence. Added `logs/4700s-smu-policy-hob-trace.md` and cross-reference in `SMU_PSP_ANALYSIS.md`. This makes the command explicitly data-driven but still does not identify it as GPU-related. Static analysis only, no host/hardware changes.

Cross-platform corroboration: found a public coreboot FSP-S debug log for a separate Cezanne platform reporting GUID HOB `30b174f3-7712-4cca-bd13-d0b8a8801997` with total length `0x1018`. It independently confirms this is a real AMD Cezanne vendor HOB, but the reporter labels it unknown and does not decode it; it is not 4700S/Cyan evidence. Added source caveat to `logs/4700s-smu-policy-hob-trace.md` and `SOURCES.md`.

## 2026-11-27 continuation: identify the SMU policy HOB as APOB and find the 4700S ABL4 record path

Identified HOB GUID `30b174f3-7712-4cca-bd13-d0b8a8801997` as AMD APOB (AGESA PSP Output Buffer), using public coreboot/CERT references. Ghidra analysis of the complete 4700S C0A ABL4 body then found its own `Create APOB` path: code sets group 1, type 2 and a topology-derived third field before passing the descriptor/data to the APOB HMAC/copy helper. This matches the group/type filter in `AmdNbioSmuV10Dxe`. The exact selected row, command semantics, and mask-bit meaning remain unresolved; this does not establish a GPU-enable command or recoverable GPU. Added `logs/abl/4700s-c0a-apob-smu-policy-record.md`, full-body disassembly/decompilation artifacts, and updated `SMU_PSP_ANALYSIS.md`. Static analysis only.

## 2026-11-27 continuation: resolve the APOB descriptor's third field

Followed C0A ABL4 helper `0x330` into `0x965c` and the PSP boot-service wrappers. The packed field is `(SocketId << 8) | PhysDieId`, not CU/GPU topology: the examined stubs return SocketId=0 and PhysDieId=0, while neighboring wrappers report one socket, one die and one die per socket. The record's fourth field (`0x764`), row correspondence, Q2 command and SMU feature-bit meaning remain unresolved. Corrected the detailed APOB trace, SMU inventory and HOB trace. Evidence is static Ghidra disassembly plus embedded log strings at offsets `0x96ac`, `0x9bf0`, `0x9c28`, `0x9c64`, and `0x9ca0`; no hardware or running system changes.

## 2026-11-27 continuation: verify whether APOB policy data is stored in the static ROM

Ran an inventory across 21 extracted PSP BIOS images: all 21 `APOB` source files are zero-length and all 21 `APOB_NV_COPY` files are entirely `0xff`. This includes 4700S C0A and BC-250 P5 (empty APOB source; NV-copy SHA-256 `7d2c7ac4…3782c62f`) and both 4800S dumps (64 KiB erased NV copy). The PSP directory reports APOB destination `0x4000000`, consistent with runtime output rather than a stored table. Coreboot's public PSP format describes directory type `0x61` as AGESA PSP Output Block and `0x63` as its NV copy/replay path. This explains why static ROM scanning cannot provide the selected Q2 command; it does not prove ABL4's descriptor is the exact row SMU DXE later selects. Added reproducible `scripts/analyze-apob-static-payloads.py`, JSON inventory, detailed limits, and updated the SMU/HOB/hypothesis/final-report wording. Static local analysis only.

## 2026-11-27 continuation: identify the actual APOB GUID-HOB producer

Traced C0A `AmdPspPeiV2` beyond literal GUID xrefs. At `0x9e40c94–0x9e40ca0` it requests BIOS-directory entry type `0x61` (instance `0xff`); at `0x9e40cc6` it validates the returned `$APOB` signature. It then calls a wrapper with payload length `0x1000` and GUID `30b174f3-7712-4cca-bd13-d0b8a8801997`. The wrapper adds the 24-byte GUID-HOB header, calls PEI Services table slot +`0x34` (`CreateHob`, verified against retained EDK II `PiPeiCis.h`), writes the GUID and returns the payload address. A following helper copies 0x1000 bytes; exact source object/row layout remains unresolved. This establishes `AmdPspPeiV2` as the GUID-HOB producer, and the HOB size is 0x1018, matching the external Cezanne log. BC-250 P5 has the same-shaped type-0x61 lookup / signature check / same GUID / 0x1000-byte HOB path. The APOB command path is shared plumbing; payload differences, Q2 command meaning and feature-bit meaning remain unknown, so this still does not establish GPU control. Added `logs/4700s-smu-hob-producer-trace.md` and corrected the HOB/APOB interpretation in SMU, hypotheses and final-report docs. No live hardware/system changes.

## 2026-11-27 continuation: inspect the HOB producer's payload-copy and memory-range handling

Imported the retained C0A `AmdPspPeiV2` executable section into Ghidra at its preferred image VA and decompiled entry routine `0x9e40c40`; artifacts are `disassembly/4700s-c0a--C0A/AmdPspPeiV2-apob-function.c` and `logs/4700s-c0a-psppei-apob-decompile.log`. The decompilation confirms the prior assembly trace and makes two limits explicit: the 4 KiB GUID-HOB payload is copied from a stack address whose full range/structure is not yet understood, and the SMU command row mapping remains unresolved. It also shows the PEIM rounds the validated APOB object size at +8 to a 4 KiB boundary and passes the APOB object plus rounded size to a second helper that creates a type-2, 0x30-byte memory-allocation HOB. Documented this as memory-range handoff evidence, not GPU activation or CU configuration. Static only; no hardware/system modifications.

## 2026-11-27 continuation: close the APOB HOB-to-SMU row pointer trace

Resolved the earlier uncertainty about whether the SMU's chosen row came from the GUID HOB payload itself or its pointed-to APOB object. Producer stores at the first 16 bytes are a validity byte, size dword and 64-bit APOB address; `AmdNbioSmuV10Dxe` loads that pointer, bounds the record walk by the APOB object's size, filters group/type `1/2`, selects the row with field +8 equal to zero, then reads its command at +0xe. The remainder of the 4 KiB HOB copy is not consumed in this traced DXE path. This gives a concrete handoff but leaves runtime APOB contents, selected command semantics and the feature-bit meaning unknown. Updated `logs/4700s-apob-guid-hob-to-smu-row-bridge.md`, `logs/4700s-smu-hob-producer-trace.md`, `logs/4700s-smu-policy-hob-trace.md`, `SMU_PSP_ANALYSIS.md`, `HYPOTHESES.md`, and `FINAL_REPORT.md`; corrected older progress statements only by adding this superseding entry. Static binary analysis only; no hardware or running-system changes.

## 2026-11-27 continuation: refresh the BC-250 live read-only PCI baseline

Re-ran only `uname`, `lspci -nn -t`, and reads from PCI/DRM sysfs. The current Bazzite host still exposes Cyan Skillfish `1002:13fe` at `0000:01:00.0`, with audio `1002:13ff` and PSP/security `1022:143e`; AMDGPU is bound. Driver memory-accounting counters report 512 MiB VRAM and 15,466,496,000 bytes GTT, with low current usage. Preserved exact output at `logs/bc250-live-check-2026-11-27.txt` and cross-linked `REGISTER_MAP.md`. This confirms current endpoint/baseline continuity only; the counters do not measure GDDR6 bandwidth or prove a compute dispatch. No privileged commands, writes, reboot or system changes.

## 2026-11-27 continuation: explicitly disassemble C0A Q2 feature-mask handlers

The C0A Queue 2 map identifies slots `0x05` and `0x06` at handler VAs `0x1d570` and `0x1d5bc`; the first entry was omitted from Ghidra's automatic function list even though the queue pointer and Xtensa `entry` opcode were valid. Added `scripts/AnalyzeXtensaTargets.java` to define supplied known entries and export their function bodies. Headless analysis of the exact 0.46.12.0 C0A PMFW now shows slot `0x05` ORs two argument dwords into its two-word feature-state pair, invokes the 64-index feature reconciliation routine at `0x1d438`, and copies the new pair out. Slot `0x06` complements the two dword masks, clears those bits from the same pair, and invokes the same reconciler. This confirms set/clear feature-mask semantics from C0A code; the APOB-selected command remains unknown, so we cannot say its DXE callback invokes either slot. If it does, token 0x4b's bit 6 is a PMFW feature bit, but the feature name and physical effect remain unresolved. Added `logs/xtensa/c0a-q2-feature-mask-handlers.md` and target-specific disassembly outputs; updated SMU, hypothesis and final-report summaries. Ghidra used only on offline firmware; no live SMU message/register or host state touched.


### 2026-11-27 — Bound PMFW bit-6 interpretation by platform/version

Archived pinned Linux v6.18 `smu_v11_8_pmfw.h` and confirmed Cyan Skillfish names bit 6 `FEATURE_GFX_DPM_BIT`; its Cyan driver consumes that definition in its DPM mask. This applies to the BC-250/Cyan interface only. The 4700S C0A payload is PMFW 0.46.12.0 and has no identified matching feature map, so its bit 6 remains unnamed despite the similar generic mask handler. Added exact evidence and a reproducibility note at `logs/cyan-v11-8-vs-4700s-feature-bit-audit.md`, with references in `LINUX_DRIVER_ANALYSIS.md`, `SMU_PSP_ANALYSIS.md`, and `SOURCES.md`. No hardware state was changed.


### 2026-11-27 — Compared the per-feature SMU callback tables

Disassembled and compared the C0A/4700S and BC-250 P5 Q2 feature reconciler paths. Added `scripts/compare-smu-feature-callbacks.py` and a 64-entry pointer comparison. Index 6 in C0A resolves to a two-instruction constant-success stub; P5 index 6 resolves to a substantial callback that checks a state value, invokes helpers and writes a data field. Since the Cyan Linux interface calls P5 bit 6 GFX DPM, this is new evidence of a missing/changed per-feature transition routine in C0A, conditional on semantic alignment. The C0A feature name, APOB-selected command and any alternate path remain unresolved. Recorded method and limits in `logs/xtensa/c0a-p5-feature-callback-index6.md`; no hardware touched.

Follow-up: scanned both complete stripped SMU bodies for the feature-state global pointer values. Each occurs once as a constant; C0A's direct literal users are confined in the disassembly to generic feature-mask reconcile/set/clear/query/init paths. Added a reusable scanner and occurrence TSVs. This finds no direct bit-6 hardware action through that global but is explicitly not exhaustive of computed or dynamically passed pointers. Evidence and limits appended to `logs/xtensa/c0a-p5-feature-callback-index6.md`.

### 2026-11-27 continuation — decompiler cross-check of callbacks

Ran Ghidra's Xtensa decompiler on the exact C0A and P5 index-6 callback targets. C0A output is literally `return 1`; BC-250 P5 checks a state value, calls multiple helpers, writes a global field and invokes a helper with `(7, 0.5f)`. Saved outputs `logs/xtensa/c0a-index6-callback.c` and `bc250-index6-callback.c`, and added their hashes/method to the callback audit. The helper/field semantics are still unnamed. No tests, live SMU commands or hardware modifications.

### 2026-11-27 — Trace returned SMU driver-interface version

Traced Q0 message 3 in both C0A and BC-250 P5. Each firmware writes driver-interface version 8 and success status through the same mailbox helper pattern. Pinned Linux v6.18 defines message 3 as `GetDriverIfVersion`, expects Cyan `MP1_DRIVER_IF_VERSION 0x8`, and says the version is incremented when interface structures change. This makes the Cyan feature-bit mapping applicable to C0A with stronger ABI evidence: C0A index 6 is likely GFX DPM, but its callback remains a constant-success stub rather than P5's substantive routine. Added `logs/xtensa/smu-driver-interface-version-audit.md` and archived the missing upstream headers under `sources/linux-v6.18-smu/`. This sharpens the evidence for a missing firmware transition path, but does not establish GPU power-on, endpoint exposure or CU functionality. No live messages/registers or hardware state changed.


### 2026-11-27 continuation — trace SMU feature-mask PCD defaults

Added a reproducible global-token-to-PEI/DXE PCD database audit and checked the saved C0A and BC-250 P5 raw databases using EDK II token-routing semantics. Global tokens 0x120/0x121 route to UINT8/BOOLEAN entries in C0A with zero-filled defaults; the corresponding BC P5 entries are UINT8 defaults 1 and 1. The SMU callback nevertheless calls Get32 for both tokens. Thus in the extracted defaults the bit-6 clear is already a no-op on either board; the BC dword values span adjacent byte entries, so they must not be read as well-typed 32-bit feature masks. A literal/direct PCD setter scan across 179 C0A and 172 BC P5 x64 PE32 images found no candidates for these tokens; wrappers, computed IDs and other non-direct paths remain unexcluded. This weakens the “default feature disabled by token 0x4b” interpretation and leaves intended runtime values unresolved. Full evidence and caveats: `logs/4700s-smu-feature-pcd-default-audit.md`; reproduction: `scripts/audit-smu-feature-pcd.py`. Static analysis only; no hardware or running-system changes.

### 2026-11-28 — Record read-only BC-250 Linux reference

Captured the working BC-250's existing Linux enumeration and sysfs/kernel-report data: PCI `1002:13fe`, AMDGPU/SMU interface v8, SMU FW 88.6.0, 24 active CUs, KFD target `gfx1013`, 512 MiB reported VRAM aperture, and ~14.4 GiB GTT budget. Vulkan RADV and OpenCL enumerate the GPU while `DISPLAY` is unset, a direct headless-compute software baseline. Firmware IP-block versions and Bazzite/kernel/Mesa package versions are preserved. User requested that the BC-250 not be broken; no firmware/config/register writes or reboot occurred, and live inspection stopped. Remaining research will use offline artifacts. Evidence/limits: `logs/bc250-live-readonly-reference-2026-11-28.md`; driver analysis updated in `LINUX_DRIVER_ANALYSIS.md`.

### 2026-11-28 continuation — cross-check partial-CU driver path offline

Reviewed the retained v7.3.5 AMDGPU GFX10 CU enumeration and the BC-250 unlock patch without further host queries. `gfx_v10_0_get_cu_info()` expands each active WGP into two CUs; `amdgpu.disable_cu` only adds disabled bits, and the CC inactive mask is ORed with it, so the standard driver mask cannot unmask harvested WGPs. The community unlock modifies distinct enumeration and SPI dispatch controls, which is a separate post-enumeration mechanism and cannot be assumed to apply to 4700S. Added `logs/linux-cu-mask-initialization-path.md` and updated `COMPUTE_MINIMUM.md` with the live read-only BC baseline. Partial operation is representable in 2-CU WGP increments for the known GFX10 path, but no 4700S topology or minimum bootable CU count is established. No live BC-250 inspection after user safety request.

### 2026-11-28 continuation — offline PCB and CU-path evidence review

Reviewed the existing PCB photo/source audit: one 16 GB 4700S specimen has a silkscreened `TP_APU_VDDCR_GFX_RUN_B`, but no public source maps it to a populated regulator output or establishes voltage/current at stock boot. Thus the board does not look like a design with no named GFX rail, but electrical capability remains unknown. Cross-checked retained Linux GFX10 source: active WGPs expand to two CU bits; the normal user disable mask is subtractive, while the BC-250 community unlock changes separate enumeration and SPI dispatch controls. Added detailed source trace `logs/linux-cu-mask-initialization-path.md`; existing board and no-boardview limits remain in `PCB_COMPARISON.md` and `logs/boardview-market-recheck-2026-11-27.md`. No BC-250 live queries or changes occurred.

### 2026-11-28 continuation — reconcile final report with latest evidence

Updated numbered answers 1–3 in `FINAL_REPORT.md` to cite the saved live BC-250 Linux baseline, qualify the C0A SMU mask with its byte-width/zero-default mismatch, and connect partial-CU plausibility to the exact WGP-to-two-CU Linux accounting path. The report still states that no 4700S endpoint, healthy CUs or GFX rail operation has been demonstrated. All live access remains stopped at the user's request.

### 2026-11-28 continuation — audit both SMU callback directions

A review of the Q2 feature reconciler showed two callback arrays, for set→clear and clear→set transitions; the earlier C0A/P5 comparison covered only the first. Parsed the second table and traced its callsite. At feature index 6, both C0A entries point to the same unconditional `return 1` stub; P5 uses a state/data handler for set→clear and a separate conditional state guard for clear→set. The reconciler's return-1 branch accepts and records a software feature-state transition. Thus the corrected conclusion is that C0A can change its tracked feature bit but does not contain P5's direction-specific callback logic at this index; neither result proves a physical GFX-DPM transition or GPU activation. Added `logs/xtensa/c0a-p5-feature-enable-disable-callback-audit.md`, generated both pointer-table TSVs, and corrected `FINAL_REPORT.md`, `SMU_PSP_ANALYSIS.md`, `HYPOTHESES.md`, `LINUX_DRIVER_ANALYSIS.md` and the interface/callback audit notes. Offline firmware/source analysis only; no hardware queries or changes.


### 2026-11-28 continuation — earlier 4700S SMU callback releases

Compared both 64-entry feature callback tables in the saved C03 0.46.D.0, C06 0.46.10.0 and C07 0.46.11.0 SMU bodies. Feature index 6 points to the same `0x1d2c8` stub for either transition direction in all three; the listing is a constant return-1 callback. Combined with C0A 0.46.12.0, this pattern is present in all four analyzed 4700S builds, unlike the substantive direction-specific callbacks in BC-250 P5. Added reproducible pointer tables and a release matrix/evidence note. This only establishes behavior on that feature-callback path; bit naming and boot-time usage remain qualified, alternate graphics paths are unexcluded, and physical GPU status is unknown. Analysis remained offline; the BC-250 was not queried or changed.


### 2026-11-28 continuation — close BIOS-package coverage for SMU callback finding

Cross-checked the PSP inventory for all sampled 4700S BIOS packages C03/C06/C07/C08/C09/C0A. The C07/C08/C09 type-0x8 signed wrappers have the same full SHA-256; C03, C06 and C0A are distinct. Added `logs/xtensa/4700s-feature-index6-release-matrix.md`, which records the distinction between six BIOS images and four unique PMFW bodies and maps both index-6 callback directions. This strengthens release coverage without overstating independent binaries. Static files only; no BC-250 machine state accessed or changed.

### 2026-11-28 continuation — audit BC-250 CPU/GPU unlock boundaries offline

Reviewed the saved CPU unlock shell/EFI tools and the 40-CU custom-amdgpu source without executing them or querying live hardware. The CPU path sends SMU message `0x98` to a volatile core-enable mask; the GPU path changes CC enumeration, SPI WGP dispatch, and RLC WGP power-gating from inside an already-entered GFX CU enumeration routine guarded by PCI ID `13fe`. This establishes why the 24→40 CU method is downstream and cannot activate a GPU absent from PCI or initialize 4700S GFX. Found a source-level safety issue: the script's probe modes restore CC and SPI but not the RLC mask they also write. Added `logs/bc250-unlock-mechanism-boundaries-2026-11-28.md` and linked it from comparison, experiment and final-report docs. No scripts were run; no live BC reads, register writes, configuration changes, or reboot occurred.

### 2026-11-28 continuation — trace pre-Vulkan AMDGPU failure boundary

Read the retained upstream v7.3.5 AMDGPU source from device IP initialization through GFX10 `hw_init`. Phase 2 propagates IP block failures; GFX init resumes RLC, resumes CP/KIQ/KCQ, and ring-tests every configured GFX/compute ring before reporting success. Firmware-loading mode, RLC timeout, CP/resume, ring test, GPUVM and later shader correctness are now explicitly separated in `logs/amdgpu-gfx10-init-failure-boundary-2026-11-28.md`. Linked the result to compute minimums, Linux driver notes and the future 4700S experiment plan. This makes no claim about a 4700S PCI ID or bootability. Source-only work; no host commands, register access or changes.

### 2026-11-28 continuation — compare hypothetical 4700S performance with low-cost Romanian GPUs

Captured current indexed OLX asking-price examples and matched them to primary GPU specifications: RX 580 8GB around 300–400 RON, RX 6600 8GB around 850–950 RON. Recomputed the scale comparison against 4700S hypotheses: 16 CUs at 1.5 GHz or even the PS5-derived 2.23 GHz peak remains below RX 580's published 6.17 TFLOP/s; only the optimistic full 36-CU/2.23 GHz case exceeds RX 6600's 8.93 TFLOP/s. Kept every result theoretical and flagged GDDR6 GPU access, actual CU health and clocks as unknown. Added dated snapshot `logs/affordable-gpu-market-snapshot-2026-11-28.md` and linked from both performance reports. No purchase recommendation is inferred from listing price alone; no BC-250 hardware or settings were accessed.


### 2026-11-28 continuation — revalidate project integrity and required deliverables

Audited the required report files and workspace directories; all 12 named deliverables are present and non-empty, as are `originals/`, `extracted/`, `scripts/`, `disassembly/` and `logs/`. A full checksum pass initially exposed 74 stale manifest rows across 20 edited text files; no firmware or other binary artifact was among the mismatches. Refreshed those text-file hashes and reran `sha256sum -c logs/SHA256SUMS`: all 716 rows pass. Updated the README handoff with the 2026-11-28 result/safety state. The 4700S physical GPU/rail state remains unverified and prevents a conclusive activation verdict.

### 2026-11-28 continuation — official BIOS listing and 4800S fuse-name follow-up

Rechecked AMD's 4700S current and previous-download pages: C0A remains the only BIOS listed and the prior-download page shows chipset packages, not older BIOS releases. This is public-page evidence only; it neither proves other releases do not exist nor authenticates locally preserved files. Also recorded the bounded negative search for the 4800S `RLC_GC_FUSESTRAP_DEBE_0` / `0x3ec28` field map: the firmware trace proves an SMN-style index/data access, but the bits and 4700S relevance remain unknown. Updated `SOURCES.md` and the dated source note. All work was offline/static with respect to the BC-250: no hardware queries, register access, writes, config changes or reboot.

### 2026-11-28 continuation — user-authorized safe BC-250 read-only refresh

Following the user's explicit permission to research the BC-250 while keeping it safe, performed a narrow live read-only refresh: `uname`, `lspci -nnk`, filtered current-boot kernel journal reads, and DRM sysfs link enumeration. It reconfirmed GPU `1002:13fe` bound to AMDGPU, successful SMU/KFD/GFX topology, and 24 active CUs. The log also contains display IRQ/HPD dummy-handler warnings and two SDMA fence fallback messages; these are preserved without speculative diagnosis. No register tools, writes, configuration/service changes, or reboot. Added the observation to `logs/bc250-live-readonly-reference-2026-11-28.md`.

### 2026-11-28 continuation — make console-platform distinction explicit in handoff

Added the source-backed distinction that 4800S coverage associates it with Xbox Series X-derived silicon while 4700S coverage associates 4700S with PS5/Ariel. This narrows 4800S GFX-disable/fuse evidence to related-platform clues and guards against treating its register/PCD behavior as a 4700S template. Updated final report and README handoff; source attribution and limitations are in `logs/4800s-platform-origin-and-transferability.md`. No hardware interaction in this step.

### 2026-11-28 continuation — correct interpretation of BC-250 SDMA fallback warning

Traced the exact message in upstream Linux v7.3.5 `amdgpu_fence.c` at the same commit used for the installed kernel source comparison. The fallback timer is a backup to interrupt-driven fence handling; the warning is printed only when the timer callback sees and processes fence-sequence progress. Corrected six research passages that had called it a fence timeout. The two boot-time messages prove fence progress at that moment, but not a successful Vulkan/compute workload or the cause for fallback polling. Added `logs/bc250-sdma-fence-fallback-interpretation-2026-11-28.md` and pinned the exact source in `SOURCES.md`. Attempts to download a local copy hit GitHub 429 and googlesource 404, so the URL is the reproducible source; no hardware was changed or exercised.

### 2026-11-28 continuation — pin the CU-mask hook to exact AMDGPU call order

Traced v7.3.5 `gfx_v10_0_hw_init()` through `gfx_v10_0_constants_init()` and `gfx_v10_0_get_cu_info()`: CU masks are read/applied after initial GC register setup, before RLC and CP resume. This refines the boundary: the hook is early relative to RLC/CP scheduler startup but still requires an enumerated PCI GPU, selected GFX10 IP block and working GC register access. It cannot power or expose a missing endpoint. Added exact ordering to `logs/linux-cu-mask-initialization-path.md` and updated the BC-250 unlock, minimum-compute and future-experiment notes. Offline source inspection only; no CU script or hardware path was exercised.

### 2026-11-28 continuation — make live GPU queries opt-in in the future capture script

Static audit of `scripts/capture-4700s-baseline.sh` found that `amd-smi list` ran in the default capture, even though a first-pass baseline should avoid vendor telemetry queries. Changed the script so AMD-SMI and Vulkan are both explicit opt-ins; default capture remains PCI/sysfs/kernel-journal/ACPI/metadata, preserves no-overwrite behavior and rejects unknown options before creating output. Updated README and experiment plan. No script was executed on any hardware. Static audit and exact scope: `logs/4700s-baseline-collector-audit-2026-11-28.md`.

### 2026-11-28 continuation — verify current Romanian 4700S kit asks

Directly reopened the two OLX pages used in the buy/no-buy analysis. IDkLc4T currently shows 500 lei for a stated 16 GB GDDR6 kit and offers in-person testing; the optional RX 550 and case/PSU are separate. ID 306746451 continues to show 500 lei for the standalone kit, though its full-system GPU details vary in search rendering. Updated the market log, sources and final-report purchase answer: a 400 lei offer would be below these asks but remains unconfirmed, and GPU value remains zero until a physical test. No seller contact or purchase was made.

### 2026-11-28 continuation — targeted public search for 4700S GPU unlock results

Searched for 4700S iGPU/GPU activation, BIOS unlocks, candidate ID 1002:13E9/Ariel/Navi10Lite, compute results and Russian-language unlock terms. No reproducible 4700S PCI enumeration, AMDGPU probe or compute result appeared. The updated BC-250 guide repeats conflicting claims about cross-booting 4700S BIOS on BC-250 hardware; these do not test or activate the 4700S GPU. Recorded the bounded search and evidence grade in the public activation audit and linked it from SOURCES. No hardware action.

### 2026-11-28 continuation — synchronize latest activation-search limits into handoff

Added the 2026-11-28 targeted public-search result to `FINAL_REPORT.md` and `README.md`. The sampled 4700S C03–C0A disassemblies do not contain the 4800S literal `iGPU is disabled`, but this string absence cannot exclude a silent or alternate-module gate. Current cross-flash anecdotes concern 4700S firmware on BC-250, not activation on a 4700S. No new endpoint/compute evidence; the physical board remains necessary for that verdict.

### 2026-11-28 continuation — distinguish “GPU disabled” from “GPU known good”

Recorded the commercial/product distinction prompted by the question of why AMD would sell a CPU-only APU: public descriptions establish that 4700S graphics are disabled, while the common defective/salvage explanation remains an inference and AMD has not disclosed the exact defect or mechanism. Clarified that an APU rail/testpoint or reported VRM phase count cannot prove GPU health, rail population, or load capability. Added `logs/why-4700s-shipped-with-disabled-gpu-2026-11-28.md` and retained physical rail validation as open. No BC-250 hardware or configuration was touched.

### 2026-11-28 continuation — independently verify PCD protocol method offset

Checked the exact EDK II x64 `EFI_PCD_PROTOCOL` layout against both GFX DXE call sites: the leading `SetSku` entry shifts `Get64` to slot `+0x20`. This confirms that the 4700S token `0x4c` and BC-250 token `0xe6` calls are Get64 calls, while preserving the key caveat that runtime values and dispatch are unobserved. Added reproducible layout evidence in `logs/pcd-get64-slot-layout-audit-2026-11-28.md`. No BC-250 hardware access or modification.

### 2026-11-28 continuation — validate the public C08 archive independently

Downloaded the C08 updater from the direct TousLesDrivers mirror listed for AMD's official release. The preserved copy is 3,719,437 bytes and SHA-256 `42220eeec203c3a0b3002b125f0d60a1940c016837f262e04a5a0ebc1e80d645`, exactly matching the existing C08 archive and ZIP member inventory. This confirms a second source path but adds no unique firmware and does not close the reported C04/C05 gap. Recorded in `logs/4700s-c08-mirror-validation-2026-11-28.md`; no flashing or system interaction.

### 2026-11-28 continuation — check 4700S GFX PEI for the 4800S CU-fuse helper

Scanned the extracted 6,720-byte GFX PEI executable from C03 and C06–C0A for the 4800S `GfxCuDownConfig` name, `RLC_GC_FUSESTRAP_DEBE_0` label and literal SMN index `0x3ec28`; none appears. C06–C0A share the same body hash. This narrows the 4800S-specific visible fuse routine to a different platform/module and does not exclude other or encoded 4700S fuse handling. Added the reproducible evidence to `logs/4700s-gfx-pei-cufuse-signature-audit-2026-11-28.md` and linked it from the initialization and hypothesis docs. No BC-250 hardware access or changes.

### 2026-11-28 continuation — add result-driven physical-board go/no-go gates

Expanded `EXPERIMENT_PLAN.md` with a decision table separating absent PCI endpoint, unpowered/energized GFX test point, AMDGPU probe failure, zero/incomplete CU topology, initialized CUs, and successful shader execution. Each outcome now maps to a bounded next diagnostic and explicit stop condition; none uses BC-250 register/unlock tooling or jumps to firmware writes. No hardware was accessed.

### 2026-11-28 continuation — recheck missing early 4700S BIOS images

Targeted search found direct C04 owner reports and a request for its ROM, but no attached/downloadable image; the shared archive begins at C06. C04 is therefore a reported retail version with no collected binary. C05 has neither a found image nor a verified release report and remains unverified. Updated the acquisition audit and sources without treating search absence as proof of nonexistence. No firmware or hardware writes.

### 2026-11-28 continuation — sync newest evidence into the numbered final report

Added a dated report update linking the C04/C05 acquisition status, byte-identical C08 mirror verification, module-bounded 4700S GFX PEI fuse-signature scan, and result-driven physical test plan. Kept the main verdict conditional: no physical 4700S GPU/rail/compute result exists. No BC-250 hardware was accessed or modified.

### 2026-11-28 continuation — verify PS5 Linux reference has not advanced

Compared the local audited PS5 Linux patch repository with remote `refs/heads/main`; both resolve to `0f615dc9e9416179b6545714f9cf4a0a643701ab` (2026-11-25). Rechecked archive and patch SHA-256 against the preserved audit. No newer upstream patch was missed, so the CU-mask conclusions remain unchanged: this is post-discovery WGP masking evidence, not 4700S endpoint or power-on evidence. Recorded the reproducible freshness check in `logs/ps5-linux-patches-remote-freshness-2026-11-28.md`. No BC-250 host access or changes.

### 2026-11-28 continuation — refine the GPU-rail inference from the board photo

Revisited the saved 4700S PCB images and the source-backed hypothesis record. The rear photo's `TP_APU_VDDCR_GFX_RUN_B` label is weak evidence against the entire board omitting every GFX-related power net, so the prior language was too agnostic about that narrow possibility. It still cannot prove the power stage is populated, connected, enabled, adequately rated, or that the SoC GFX load is healthy. Clarified this boundary in `PCB_COMPARISON.md`, `HYPOTHESES.md`, and the CPU-only product-context note. This is photo review only: no physical 4700S measurements and no BC-250 access or changes.

### 2026-11-28 continuation — recheck public boardview and rail sources

Searched the 4700S board identifiers and GFX test-point label against public repair/forum listings. The owner photo essay reports NCP81022N on its pictured revision and the repair thread inventories NCP81922, but neither provides rail voltage or output mapping; visible comments request a boardview. This preserves the modest inference from the labeled TP while leaving rail population, connection and operation unresolved. Added `logs/boardview-rail-source-recheck-2026-11-28.md` and a source index entry. No gated files were accessed and no hardware was probed; the BC-250 remained untouched.

### 2026-11-28 continuation — make future baseline captures self-verifying

Static review confirmed the default 4700S collector only writes its new output directory and reads PCI/config, sysfs, boot journal, ACPI, module metadata and already-readable driver firmware info; AMD-SMI and Vulkan remain explicit opt-ins. Added collector path/hash metadata and a deterministic per-capture SHA-256 manifest so a future stock-board snapshot can be checked for accidental alteration. Updated the experiment-plan handling instructions. No script was run against hardware and no BC-250 access or change occurred.

### 2026-11-28 continuation — close original-firmware and script hash-coverage gaps

A current-state audit found that the checksum file had 641 unique paths after duplicate PROGRESS rows were removed, while README still claimed 726 entries. More importantly, only 33 of 117 files under `originals/` and 34 of 84 authored script files were listed. Added SHA-256 rows for every file under `originals/` and every source file under `scripts/` (excluding generated `__pycache__`), reaching 776 unique manifest entries. Updated the README and documented the manifest's scope and limits. The full 776-entry `sha256sum -c logs/SHA256SUMS` check passes, and a second path-set check confirms zero unhashed files under `originals/` and zero unhashed source files under `scripts/`. No firmware or host hardware was modified.

### 2026-11-28 continuation — trace AMDGPU's one-WGP topology floor

Read the pinned v7.3.5 GFX10 CU enumeration path at function level. It expands one active WGP to two CU bits, sums/records the topology, and has no explicit zero-CU/minimum-CU rejection in `gfx_v10_0_get_cu_info()`; `hw_init` still has later RLC/CP/ring-test gates. The generic `amdgpu.disable_cu` input only adds USER inactive-WGP mask bits and cannot clear CC hardware disables, so it is not an unlock interface. This modestly supports software representability of a 2-CU topology, while leaving one-WGP dispatch and empty-array hardware behavior unproven. Added `logs/linux-minimal-wgp-topology-support-2026-11-28.md` and linked it to compute, driver, and final-report notes. Source-only analysis; no driver build, register access, or BC-250 changes.

### 2026-11-28 continuation — add newly surfaced C02 BIOS owner reports

A targeted early-firmware search found two independent public owner statements reporting a 4700S board on C02 (a Morele buyer review and a YouTube owner description), in addition to the known C04 reports. AMD's current page lists C0A and its previous-version page lists old chipset drivers but no old BIOS. No C02/C04/C05 image or C02 official release record surfaced. Updated the firmware-coverage status without mislabeling these reports as authenticated packages; evidence and limits are in `logs/4700s-c02-bios-report-audit-2026-11-28.md`. No firmware was downloaded or flashed and no BC-250 was touched.

### 2026-11-28 continuation — bound the pre-C02 search

Queried exact C01 BIOS and C01/C02/C03 combinations after the C02 reports surfaced. Results returned the same C02 owner report and no attributable C01 report or image. This is a bounded negative search, not evidence that C01 never existed. Added the query scope to the early-version audit; no new firmware or hardware interaction.

### 2026-11-28 continuation — pin down generic CU-disable coordinates on GFX10

Cross-checked `gfx_v10_0_get_cu_info()` against the matching generated GFX10 register mask header. `amdgpu.disable_cu` parses an `se.sh.cu` coordinate into a bit, then passes that bit directly to the 16-bit USER inactive-WGP field at bits 31:16; the topology code expands each active WGP into two adjacent CU bits. Thus a `cu=0` mask disables WGP 0 / CU bits 0–1, while `cu=1` addresses WGP 1 / CU bits 2–3 in this path. This does not unlock or independently target a single CU. Clarified `COMPUTE_MINIMUM.md`, `LINUX_DRIVER_ANALYSIS.md`, and the detailed minimal-WGP audit. Static source only; no registers, driver, or host hardware touched.

### 2026-11-28 continuation — refresh the 400 RON purchase comparison

Same-day OLX pages still show a 16 GB 4700S kit asking 500 lei with seller-advertised in-person testing; local RX 580 8 GB asks include 350–400 lei, and RX 6600 8 GB examples are around 900 lei. These are asking prices and seller claims, not tested items or completed transactions. Updated the market snapshot with direct listings and kept the purchase gate: 400 lei can make sense for a tested CPU/board/onboard-GDDR6 platform if independently useful, while assigning zero value to speculative iGPU recovery; at 500 lei, require the platform value to stand alone. No seller was contacted and no hardware was touched.

### 2026-11-28 continuation — qualify the silicon-salvage explanation with AMD's own general statement

Checked AMD's 2025–26 Corporate Responsibility Report: it explicitly describes wafer harvesting/redundancy repair and gives disabling a defective core as an example of repurposing an 8-core die for a lower-core-count product. This supports salvage as a plausible general engineering explanation for a CPU-only derivative. It does not confirm that the 4700S was made from GPU-defective PS5 silicon; Tom's Hardware says AMD declined to confirm that specific theory. Added this distinction to the CPU-only rationale and source index. No hardware or firmware was accessed.

### 2026-11-28 continuation — correct a console motherboard image misfiled as 4700S

Visually audited all seven images in the TweakTown 4700S article gallery. Images 5–6 are the Xbox Series X comparison motherboard front and reverse, not a 4700S board: image 5 visibly carries Microsoft branding, both views share the same board outline/mounting-hole layout, and WCCFTech's related gallery identifies the Xbox Series X motherboard as a comparison image. Renamed/retained both images under `sources/pcb-photos/comparators/`, updated the photo-manifest generator and README, and recorded the attribution audit. This removes image 6 from the 4700S evidence set; the separate eBay rear photo still supplies the GFX test-point label, but no electrical capability proof. No hardware was accessed.

### 2026-11-28 continuation — validate the remaining 4700S owner photo set

Reviewed all 19 archived TechEnclave close-ups. Representative photos visibly corroborate the stated 4700S board P/N `109-S04840-00C`, revision `1BA13-1.1`, NCP81022-family controller, ON 302045 power-stage parts and Hynix GDDR6 package. This confirms source/board attribution and component markings but still does not map a controller output to GFX. A fresh exact-ID web search again returned no public schematic or boardview; the repair forum points to its file-request/File Manager process. Recorded the scope and limits in `logs/4700s-owner-photo-set-audit-2026-11-28.md`. No board was accessed or probed; BC-250 untouched.

### 2026-11-28 continuation — refresh AMDGPU source analysis to current stable

The official kernel.org page now lists stable v7.3.6 (2026-11-23). Fetched eight relevant source files from peeled commit `1a0388846138eda9f6eb4258ff227a223afc2f52` and compared each against the v7.3.5 pinned counterpart: all eight are byte-identical, including the PCI match table, Cyan discovery/firmware routes, GFX10 CU/WGP code and register mask. To make the full comparison reproducible offline, also fetched the exact v7.3.5 counterpart for the generated mask header, which was not in the earlier seven-file package cross-check. This confirms the current driver conclusions in those files, not a whole-tree diff. Preserved snapshots, hashes and reproduction steps in both source-version trees and `logs/linux-v7.3.6-amdgpu-source-diff-2026-11-28.md`. No build, install, hardware, or register access.

### 2026-11-28 continuation — align the two FP32 estimate utilities

The short performance table/script previously stopped at 24 and 40 CUs, while the detailed analysis included the reported nominal 36-CU PS5/4700S design reference. That could blur the separate BC-250 40-CU comparator with the 4700S scenario. Updated `scripts/performance.py` and `PERFORMANCE.md` to use the same 1.0/1.5/2.23 GHz scenario columns and 2/4/8/16/24/36/40 rows, explicitly labeling 36 as reported nominal design and 40 as BC-250 only. Generated both utility outputs; each matches the documented values. This remains theoretical FP32 FMA arithmetic and assigns no 4700S GPU clock or healthy CU count. No hardware accessed.

### 2026-11-28 continuation — correct a console motherboard image misfiled as 4700S

Visually audited all seven images in the TweakTown 4700S article gallery. The previously archived image 6 was not a 4700S board: preceding image 5 visibly carries Microsoft branding, and the two have matching PCB outlines/mounting holes as opposite-side views; WCCFTech's related gallery explicitly identifies the Xbox Series X motherboard as a comparison image. Renamed the retained image under `sources/pcb-photos/comparators/`, updated the photo-manifest generator and README, and recorded the evidence boundary. This removes that image from the 4700S board evidence set; the separate eBay rear photo still supplies the GFX test-point label, but no electrical capability proof. No hardware was accessed.


### 2026-11-28 continuation — check 8 GB versus 16 GB board differences

Verified public specs list both memory SKUs, while archived high-resolution teardown photos are of 16 GB specimens. Targeted searches found no attributable 8 GB board teardown or schematic. The 8/16 GB population difference therefore does not resolve GFX rail capability or CU recovery; even the secondary report of a five-phase APU VRM does not map a phase to GFX. Recorded sources and limits in `logs/4700s-8gb-vs-16gb-pcb-evidence-2026-11-28.md` and `PCB_COMPARISON.md`. No physical board access; BC-250 untouched.

### 2026-11-28 continuation — recheck Cyan topology firmware mirrors

The kernel.org file endpoint and GitLab/GitHub raw mirror paths all returned 404 for `cyan_skillfish_gpu_info.bin`, after newer community text claimed some distro packages now include it. This bounds the upstream-file status but cannot exclude distro-specific packaging. Kept it classified as a possible post-enumeration legacy-driver dependency, not a hardware activation mechanism. No local host firmware or BC-250 state was accessed.


### 2026-11-28 continuation — scan for embedded ATOM ROMs beyond leaf boundaries

The original ROM scanner only checked leaves beginning with `55 aa`. Added `scripts/scan-embedded-atom-roms.py` to scan every offset in all full BIOS images and decompressed leaves, validating PCIR/ATOM pointers, bounds and checksum. It finds the same 55,296-byte `1002:13fe` ROM only in BC-250 firmware, with no ATOM ROM in the scanned 4700S C03/C06–C0A or 4800S images. This strengthens the conclusion that 4700S firmware lacks that board-specific VBIOS, but does not establish absent PCI exposure or inability to compute headlessly. Results and limits: `logs/atom-embedded-rom-scan-audit-2026-11-28.md`. No firmware or hardware changes; BC-250 untouched.


### 2026-11-28 continuation — identify the 4700S 302045 power-stage mark from its official datasheet

Visually rechecked the archived rear/front photos: they show the labeled CORE and GFX run test points and ON `302045` packages adjacent to inductors. Retrieved the official onsemi NCP302045 datasheet, verified its top-mark scheme and exact current-spec conditions, and preserved/hash-recorded it. The public photos plus device identity make a wholly absent GFX-related board power path less likely, but do not map a phase to GFX or prove the rail is energized/capable. Updated `PCB_COMPARISON.md`, hypothesis G, and the final report. No physical board access or measurements; BC-250 untouched.


### 2026-11-28 continuation — cross-check the GFX rail naming against Oberon pinout references

A community PS5 package pinout lists Oberon `CXD90060GG` VDDCR_GFX pins on `1.0V_SOC_VGFX`; a related VR-controller pinout maps GFX sense/reference pins to that net. This is consistent with, but does not electrically connect, the 4700S board's `TP_APU_VDDCR_GFX_RUN_B` label. Added the source boundary and evidence grade in `logs/ps5-vddcr-gfx-rail-label-correlation-2026-11-28.md` and reflected it in the electrical hypothesis. No 4700S measurements and no BC-250 access.

### 2026-11-28 continuation — flag conflicting 16 GB GDDR6 package counts

Compared the 16 GB board descriptions against the actual Golem rear-side photo. Tom's Hardware says its tested board has eight 16 Gb Hynix packages; Golem's review image shows six packages on the pictured rear face and calls these six devices, while WCCFTech describes eight 2 GB packages on another pictured specimen. Different board populations/revisions, face-only counting, or report error remain possible. We still have no independently attributable 8 GB board teardown. Amended the memory comparison to avoid assuming a universal package/channel layout; the 16-channel firmware string does not establish populated channels. No hardware access; BC-250 untouched.

### 2026-11-28 continuation — why a CPU-only kit is commercially plausible

Recorded the salvage rationale with evidence grades. Tom’s Hardware reports GPU-disabled PS5-derived silicon and a resale route, but says AMD declined to confirm the specific origin/defect story; AMD’s corporate report documents silicon harvesting generally, not this part. A console-qualification failure can coexist with healthy CPU cores, but public sources do not tell whether the GPU fault is partial, catastrophic, or accompanied by a product-level disable. This does not establish firmware-only recoverability. No hardware touched; BC-250 remains untouched. Detail: `logs/why-amd-sold-4700s-with-gpu-disabled-2026-11-28.md`.

### 2026-11-28 continuation — AMD's stated product rationale is noncommittal

Checked AMD's contemporaneous statement to Tom's Hardware: AMD described the kit as its own solution for high-core-count productivity, multitasking and light 3D, but did not explain the disabled GPU or confirm that it was PS5 salvage. This sharpens our wording: salvage/binning is a plausible industry inference; AMD's stated rationale was product positioning, not an admission of GPU failure. Added source and limits to `logs/why-amd-sold-4700s-with-gpu-disabled-2026-11-28.md` and `SOURCES.md`. No system or hardware accessed.

### 2026-11-28 continuation — extend explicit GPU-disable string scan across executable modules

Added a reproducible ASCII/UTF-16LE string triage script for extracted PE32/TE executable bodies and ran it over 4700S C03/C06–C0A and two 4800S SPI images (534 unique payloads). Only the 4800S GFX PEI body contains the explicit `iGPU is disabled` and CU-fuse helper strings; no corresponding literals occur in scanned 4700S executable bodies. A loose `GfxOff` hit was inspected and corrected as a false positive from `Telemetry_VddcrGfxOffset`; final matching uses word boundaries. This does not exclude silent/numeric GPU gating or establish 4700S impossibility. Logged evidence limits and command; no host/hardware access.

### 2026-11-28 continuation — trace PCD token 0x4b through runtime initialization

Disassembled the C03, C06 and C0A 4700S PcdPeim initializer, confirming it allocates the `Length + LengthForAllSkus` data area, zeroes it, and copies only raw `Length`. The graphics-policy token `0x4b` is at `Length+0x28` in all acquired 4700S databases; C07–C0A share C0A's PcdPeim body. Thus it starts at zero in the traced PCD HOB absent later mutation, not merely because the binary file lacks those bytes. The GFX PEI PCD dependency and zero branch then clear the likely UMA reservation. BC-250's corresponding token `0x82` is raw initialized to one. This increases support for firmware platform segmentation but does not show a master GPU-off switch or hardware recoverability. Added exact addresses/hashes, comparator and caveats to `logs/4700s-pcd-4b-runtime-zero-init-2026-11-28.md` and linked central docs. No system/hardware access.

### 2026-11-28 continuation — document the 4700S JSPI header for future backups

Checked the AMD 4700S manual (PID 21791450-A). It lists a 16 MiB BIOS ROM and provides a 12-pin JSPI header pinout, including 3.3V_SPI, SPI data, CS/CLK, ground, FCH_PWRGD, WP# and HOLD#. AMD's file host stalled; read the indexed manual content from a public mirror and recorded that provenance limit. Updated the future experiment plan: JSPI is a possible read-only backup point, but bus isolation, signal direction, exact flash voltage, RP2040 firmware and wiring must be verified first; do not power the board or drive power-good/control signals from the reader. No hardware or BC-250 access.


### 2026-11-28 continuation — verify RP2040 serprog path without touching hardware

Checked the locally backed-up Pico firmware manifest and README: the image is a Hanshow tag SWS/reset controller (`pico_hanshow_uart.bin`), not an SPI programmer; verified its SHA-256 against the local file. Checked upstream `anatol/rpi-spi`: a separate RP2040 can implement USB CDC serprog for flashrom, but that says nothing about the existing image, 4700S header electrical compatibility, or safe in-circuit isolation. Added the exact distinction and a staged read-only backup checklist to `logs/rp2040-serprog-compatibility-audit-2026-11-28.md`, `EXPERIMENT_PLAN.md`, and `SOURCES.md`. No firmware reflashed, no hardware connected, and the live BC-250 was not accessed.


## 2026-11-28: add a plain-language research verdict

Added an executive summary at the top of `FINAL_REPORT.md` covering GPU recovery likelihood, the firmware-init gap, conditional CU recovery, unresolved board power, safe first experiments, purchase value and research status. It clearly marks per-die GPU operation and electrical capability as unproven and does not claim BC-250 modifications. Updated the integrity manifest; validation passed for all listed files. No hardware or live system access.


## 2026-11-28: audit newly located pAMDora PSP payload sources

Reviewed the primary 39C3 page/subtitles and pinned three public ProjectSomnacin repositories without building or running them. The source contains C02-named ABL0/EL3 payloads and an RP2040 PIO SPI injector; its ABL0 address/size exactly matches the acquired 4700S C03 ABL0 record, suggesting an early 4700S firmware-family target. The public talk's double-read PSP race and a separate BC-250 follow-up are now distinguished. The payload source concerns PSP ROM extraction, not GPU or CU activation; fuse readout was not completed. Added a pinned-source audit, updated the PSP analysis, experiment plan, hypotheses, source list and final report. The working BC-250 was not accessed; no firmware built, hardware connected or system modified.

### 2026-11-28 continuation — exact-ID schematic/boardview search

Repeated the PCB-document search using exact combinations of the 4700S board number, revision, `MS-BA13`, and SPI flash marking. No public schematic or boardview surfaced; the only repair-thread result points readers to a gated file-request/File Manager workflow. This leaves the GFX rail net mapping unresolved and does not establish that no boardview exists in private or gated sources. Recorded query scope in `logs/boardview-rail-source-recheck-2026-11-28.md`. No gated artifact accessed, no hardware probed, and the BC-250 remained untouched.

### 2026-11-28 continuation — refresh BC-250 reference topology with read-only sysfs

Verified the live host is the BC-250 (`1002:13fe`) before collecting. Re-read PCI function bindings, DRM sysfs identity/VBIOS/memory accounting, KFD topology and memory bank, and filtered current-boot AMDGPU messages. The GPU remains bound to `amdgpu`, reports 24 active CUs, GFX10.1.3 topology and successful SMU v8 initialization; no changes, register tools, SMU query tools, compute workloads, driver actions or reboot were used. Preserved raw output and qualified memory-accounting/warning interpretation in `logs/bc250-live-readonly-refresh-2026-11-28.txt` and `logs/bc250-live-readonly-reference-2026-11-28.md`. This is a reference-baseline refresh only and provides no direct evidence about 4700S hardware.

### 2026-11-28 continuation — classify newly indexed 4700S Linux owner reports

Reviewed a recent 4700S Linux installer troubleshooting post and the July 2026 owner post that also appeared in the AMD subreddit. The former identifies a discrete RX 550 as its display card; the latter's PCI/BAR output is explicitly for an RTX 3050. Neither supplies full PCI enumeration or any result for the integrated GPU. A LocalLLaMA question about CPU offload to soldered GDDR6 has no measured 4700S result. Added this distinction to the public-activation audit so platform/Linux anecdotes are not misread as iGPU detection. No hardware or system was touched; GPU activation remains unobserved on a 4700S.

### 2026-11-28 continuation — final document and checksum-coverage audit

Verified all 12 required Markdown deliverables exist, are non-empty, and are listed in the checksum manifest. Independently checked every file in `originals/` (117/117) and every authored script source (77/77); hashes match, and a full manifest pass succeeds. This audit caught a stale README checksum count and wording that implied there had been no later live read. Corrected it to record the 04:05 +02:00 read-only BC-250 snapshot and the current 822-entry manifest. The final report continues to state that no 4700S GPU endpoint, rail behavior, CU count, shader dispatch or inference result has been measured.

4700S recovery USB reached EFI Shell. User's memmap photo shows largest low available region 0x01020000–0x03ffffff (47.875 MiB), and a large available region starting at 4 GiB. Installed Fedora 6.19.10 and rescue bzImage setup headers both report init_size 72.921875 MiB. This supports a low-address placement problem. The shell map is not an allocation trace from GRUB. No recovery flash performed.

Physical 4700S: photo confirms AFU C0A layout warning, operator selected A (no ROM update), status 4C Unsupported, shell prompt returned. No programming shown. Preserve recovery path and compare fresh firmware dump before choosing a restore method.

Recovery: NOW1.ROM and NOW2.ROM identical (SHA256 c6a47c20ea8527c4dd766c7e07968bf54f8e56d7264dde225181789bc044e4c1). All four prewrite-to-postwrite changes persist; 7999 additional byte differences vs postwrite remain unclassified. Archived both AFU reads. Copied and compared the prewrite read1.bin as C0A/BEFORE.ROM on ADATA; unmounted. Next test AFU /D only.

Physical AFU BEFORE.ROM /D: FFS checksums, ROM layout, size, ROM ID, verification OK; capsule header checking disabled. Verification only.

Recovery readback SHA-256 078f603c142ad514f8c40f3425d207568143762c05efeebbfb9e4bf713238d00
NOW1.ROM differing bytes 7999
NOW2.ROM differing bytes 7999
read1.bin differing bytes 4
0xab1010: AFTER=c1, last booting=c0
0xab1228: AFTER=00, last booting=01
0xab12d4: AFTER=00, last booting=01
0xab1462: AFTER=02, last booting=01

NOW1 versus AFTER: all 7999 byte differences inside first 128 KiB NVRAM volume. Grouped by named ASCII NVAR records in NOW1 via relative links (includes headers and superseded records): Counter({'FixedBoot': 1974, 'Setup': 1660, 'SbatLevel': 577, 'Boot0004': 570, 'Boot0001': 554, 'MonotonicCounter': 308, 'ConIn': 297, 'Boot0003': 277, 'DefaultBootOrder': 226, 'BootOrder': 172, 'FixedBootGroup': 164, 'AcpiResetVar': 156, 'UefiDevOrder': 143, 'OriUefiDevOrder': 143, 'OldBootOrder': 140, 'DefaultUefiDevOrder': 116, 'cr': 95, 'SetUpdateCountVar': 56, 'AmiMemInfo': 50, 'OsIndications': 36, 'CapsuleLongModeBuffer': 34, 'NBMemoryLength': 26, 'md': 23, 'copy': 19, 'AmiAcpiTableAddrS3': 18, 'SmbiosEntryPointTable': 18, 'SmbiosV3EntryPointTable': 18, 'SmbiosScratchBuffer': 18, 'del': 18, 'dir': 18, 'rd': 17, 'unmapped': 16, 'FPDT_Variable_NV': 14, 'NbAcpiS3Variable': 14, 'CpuS3Resume': 14})

Owner rear photograph WA0012 confirms GFX run test point on physical 4700S. See PCB_COMPARISON.md. No electrical measurement performed.

December 8: independently compared raw native 4700S driver log, BAR0 and UEFI captures and recalculated the BC-250 discovery header checksum. Results in LINUX_DRIVER_ANALYSIS.md. Offline only.

December 8: compared real GFX PEI writer instructions and helpers for C0A vs Robin5; correlated archived 4700S experiments with fresh BC-250 sysfs/KFD readings. See GPU_INITIALIZATION.md and disassembly/dec08-framebuffer-writers.txt.

December 8: byte-compared live BC-250 table with Robin5 type 0x20 and searched complete interior register-base lists across both firmware trees and two physical 4700S SPI captures. See FIRMWARE_COMPARISON.md.

December 8: verified the empty HARV record array versus 24 active CU bitmap bits and compared the exact 1100-byte table against all 20 extracted image files. Preserved six physical evidence files with hashes under logs/physical-comparison-dec08 and updated the final report with the current physical-board verdict.

December 8: captured BC-250 kernel-exported ACPI VFCT read-only. Found 24 differing bytes versus Robin5 static ROM, classified by ATOM directory; distinguished VFCT VBIOS delivery from XCC TMR fallback. See LINUX_DRIVER_ANALYSIS.md.

Compared the exact headless table and retry logs against the BC-250 boot journal and decoded the matching BC-250 graphics-bus address from VFCT. Offline source review separates GPU address from CPU aperture.

Verified corresponding graphics DXE instructions against paired static and live ATOM fields and consolidated the physical investigation and BC-250 control in FINAL_REPORT.md.

December 10 18:25 UTC: Tailscale marked 4700s last seen 18:20 UTC; direct Tailscale ping timed out. Historical SSH host key links the target to <LAN_IP>. Same-subnet ARP resolution failed and TCP/22 returned no route to host. No evidence of crash cause; the previous GPU retry logged its reset only after the invalid-aperture failure. Toshiba drive unavailable on BC-250.

December 13, read-only review of the Fedora drive attached to Debian. The drive’s PCB_COMPARISON.md records the owner's 0.7–0.8 V measurement at both CORE_RUN_B and GFX_RUN_B. No verified die-side rail continuity or power-good result. The December 11 combined-C03 log records queue 3 request 0x1b acknowledged and gate readback 3, while graphics status and framebuffer aperture reads stayed all ones. The saved Codex session describes C03 configuration key 0x16a=1 to request the conditional early ChangeGfxMode path. Candidate and independent post-write dump match SHA-256 46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547. The subsequent postboot.log identified 1002:13fe and stopped on unexpected identity; it provides no post-patch graphics result for the 13fd target.

December 13, address-map follow-up. Reviewed the Fedora drive's 4700S-graphics-register-map.tsv and paired-mmhub-{engine0,gfxhub-fb}-readonly.json. On 13fd, the four captured preparation offsets follow the C03 predictions. The MMHUB range returns structured values while GFXHUB framebuffer offsets 0xa5ac/0xa600/0xa604 all return 0xffffffff. On 13fe the same three offsets mirror the MMHUB framebuffer values. A bounded next offline lead is the C03 engine-0 request/ack pair: trace the caller of the 0x1f7ae–0x1f7c7 GC sequence against the MM sequence at 0x1f7e4–0x1f7fd, especially prerequisites and address translation. These are firmware-local access patterns; a CPU-accessible GC mapping remains unverified. No live register access.

December 13: Reconciled the earlier agent's C03 register map, combined gate result, paired hub captures and wake-handshake notes with the raw type-8 C03 and Robin5 literal pools and disassembly. Both encode the same internal GC base. BC has a direct caller for the paired invalidate routine; no immediate call targets the C03 equivalent. BC also uses that base to restore register state on a traced startup path. Reachability and CPU visibility remain distinct. See logs/xtensa/dec13-c03-bc-hub-access.md.

Offline C03 versus BC P5 mailbox check. Reproduce from the project root with python scripts/trace-smu-mailbox.py. Queue 3 command 0x1b reaches preparation on C03 and the wake handshake and restore on P5. C03 acknowledges even when its argument skips preparation. C03 has two indirect calls on the conservatively traversed path. One at 0x1ba5 takes a callback from structure offset +0x14 and then enters a self-loop if it returns. The other at 0x2ce1 takes its address from literal 0xd68. Static branches include both outcomes. This comparison does not establish a hardware response or compatibility of edited firmware. Results saved in logs/xtensa/mailbox-direct-flow.txt.
The C03 literal at 0xd68 decodes to 0x2144 in the extracted image (32-bit little endian).
Traced a second C03 route into preparation, the state-byte transitions, common scheduler-like code and conditional fault callback. See logs/xtensa/c03-secondary-preparation-path.md. Offline analysis only.
Decoded C03 command 9 submission and conditional completion poll during states 1–2 and aligned it with BC P5; details in logs/xtensa/c03-secondary-preparation-path.md.
Located BC request/ack at internal 0x0100b034. All four distinct 4700S primary images access that same register with bit 2. See c03-secondary-preparation-path.md and wake-register-accesses.txt in logs/xtensa.
Decoded C03 shared-register bit-2 caller, feature bit 12 gate, selectors and lookup tables. Both tables match BC P5; no bit-1 acknowledgment in the bit-2 helper. See c03-secondary-preparation-path.md.
Identified voltage as the input to the BC bit-2 table updater via both direct callers, exact SVI2 conversion formula, and its inverse inside the C03 preparation path. See c03-secondary-preparation-path.md.
Reconciled physical 13fd and framebuffer results with BC register preservation; added exact save/restore slots to FINAL_REPORT.md. Verified 1104-byte discovery prefix against extracted BC body.
Identified BC ATOM table 0x16 transfer from dword index 0x1a857 (byte 0x6a15c) via register 1 into 0x296b (byte 0xa5ac), plus immediate write to 0x2980. Verified entire tables 0 and 0x16 against archived live BC VFCT. See GPU_INITIALIZATION.md.
Decoded ATOM table 6 selector 1, connecting PEI size location 0x378c to the BC GPU upper bound. Reproduced both ends of the archived 512 MiB BC runtime VRAM window; see GPU_INITIALIZATION.md.
Header-independent BC framebuffer bytecode search completed on six 4700S releases and board stock; positive controls and per-release counts in logs/framebuffer-bytecode-scan.tsv. Reconciled discovery vs conditional GPU POST order.
Decoded the two ASIC_Init routes to ATOM table 0x16 and the early return gated by register index 0x53 mask 0x200. Added branch checks to check-bc-framebuffer-tables.py and reran successfully.
Reconciled the no-ATOM headless probe and the separate native and experimental driver failures. Verified that the printed GPU range exceeds the archived 48-bit MC limit by 240 MiB, distinct from the full-width invalid CPU aperture. See LINUX_DRIVER_ANALYSIS.md.
Verified the BC handshake loop and its literal addresses in archived Robin3 SMU 88.6.0, matching the hardware-reported version. Checked GART and PSP allocations against the framebuffer window. See SMU_PSP_ANALYSIS.md.
Verified a second PMFW preparation call in all four distinct 4700S images despite later empty mailbox slots. Identified two separate inverse-transition status polls shared with BC; details in SMU_PSP_ANALYSIS.md.
Resolved the actual state-byte initializer in six distinct PMFW builds: 2 in every one. Verified the C03 setter arguments and caller short-circuit. A single observed 2 cannot prove the path ran.
Decoded preparation entry counter and full-path-only duration/maximum fields; distinguished observations that prove entry from those supporting completion, including unchanged-value ambiguity.
Audited Cyan Linux table 6, the community expanded metrics patch, and archived reference telemetry. Found no exposed preparation timer; gpu_metrics system_clock_counter is host-generated.
Extracted and disassembled stock-board SMU 0.46.E.0; distinct from all four archived public primary builds. Stock and four recovery captures preserve identical SMU wrapper bytes. Verified missing 0x1b slot and retained internal prep caller on the actual board build.
Verified the physical backup secondary 0x12 body has only three nonzero words. In primary 0.46.E.0 both index-6 GFX DPM transition callbacks are the same constant-success stub.
Extracted physical stock graphics PEI. Five public releases match exactly, and rebasing C03 using its relocation directory reproduces the same executable.
Verified the physical graphics PEIM dispatch expression directly at board-stock.bin 0xe2a1e8. The BC module adds a fifth mandatory configuration interface across twelve images.
Checked the PEI apriori dispatch exception against the physical board and all 18 extracted 4700S and BC images. No graphics entry.
Mapped three of four native GFX PEI prerequisites directly to static descriptors in stock PCIe, memory HOB and PCD modules.
Resolved the fourth stock graphics dependency to a dynamically built descriptor in the 13-entry AmdSocBl5AriPei InstallPpi loop.
Distinguished absent AMD memory-info HOB from present-but-empty HOB in physical stock graphics initialization. Only the absent branch examined here explicitly sets the 0xd0–0xdf fallback.
Verified both PCD datum widths and defaults in the physical stock database and checked the high-256 capture against the literal missing-HOB fallback.
Matched the high-256 prewrite capture to its actual GFX executable: it unconditionally skips clearing the UMA descriptor. All four recovery captures share this difference from stock.
Audited 56 raw PEIM TE bodies stock versus read1. Only NBIO Base and graphics code differ. Confirmed PCIe code retains its distinct token gate.
Verified PCIe strap-writing sequence across all five physical images and checked archived BC capability visibility. PCIe ACS state remains unobserved.
Verified the SMU DXE callback executable in all five saved board images. Stock matches public C06–C09 and retains the bit-6 clear branch.
Verified the physical stock and prewrite SMU feature-word defaults independently. Bit 6 starts clear in both.
Resolved physical stock feature command as Q2 ID 5 and first two argument slots by tracing saved EDX through the sender stack frame.
Traced SMU DXE response polling and in-place readback. Distinguished input-mask diagnostic from post-request feature mask print.
Verified the optional debug protocol lookup and shared request-line category in physical stock SMU DXE.
Decoded actual Robin5 feature callback inputs 0x152 and 0x106; both raw windows are 0x01010101, and the sender gets command 5.
Mapped all eight Robin5 raw default-mask bit positions to both PMFW enable tables. Three nulls and one constant-success callback match across platforms.
Extended physical stock feature comparison to all four Cyan graphics clock indices. Three route to a single success stub on stock and six distinct routines on Robin5; index 19 is null on both.
Classified all 64 feature indices across both directions: four become return-1 on stock, including all three identified graphics-clock indices; two change in the reverse direction.
Extended graphics-clock callback comparison to all five archived 4700S primary firmware bodies; each contains one matching 128-slot table pattern.
Checked the dormant-copy hypothesis for all six graphics-clock callbacks using full-image byte searches and address-independent opcode sequence comparisons.
Extracted all five ABL stages from physical stock, matched each to C06/C07/C08 and prewrite, and bound the existing conditional graphics-mode call trace to the board.
Decoded the stock ABL1 Phase1 AgesaBootMode override and independent SVC-status gate preceding ChangeGfxModeCAR.
Traced selector 0x16a to the class-15 lookup and identified all-ones sentinel behavior in the stock ABL1 value-copy wrapper.
Mapped boot-mode override lookup to APCB 0x1707 types 15/16; selector absent in both physical stock and high-256 prewrite source records.
Compared the actual Robin5 boot-mode selector 0x161 with its APCB; the reference release also omits its explicit override.
Identified another independent 0x16a consumer and separate ConfigSocRail boot-mode branches in the physical stock ABL1.
Identified the extra mode-6 side effect as clearing the AutoCal configuration byte, with a second route to the same diagnostic value.
Resolved alternate AutoCal-clear branch to stock ABL1 GPIO0 bit-7 board-capacity test: set logs 8 GB, clear logs default 16 GB.
Traced board capacity detection beyond AutoCal to distinct DF/UMC port-mask programming on the stock bootloader.
Decoded the DF/UMC port update as a conditional 32-bit store and identified the logging-only helper path.
Compared the SMN write-helper flag across six 4700S and three BC-250 release bodies and checked the physical stock copy. All initialize it to zero. Per-image offsets saved in logs/abl/smn-write-default.tsv.
Traced nonzero ChangeGfxModeCAR supervisor status through diagnostic handler into a deterministic spin loop in all nine releases. Corrected the earlier inference about continued execution.
Decoded graphics assertion into the printable file/line pair ae6b/611 and event code 0x3009. Verified unique literal and narrow LDR reference per ABL1 image across nine releases.
Checked the five saved recovery images for the binary and rendered graphics assertion; zero hits across four distinct contents. Rechecked the prewrite versus AFTER byte difference directly.
Compared the physical EFI-shell memory-map photo with the low-placement model: observed 512 MiB reservation and 14,323 MiB contiguous high RAM; only 47.875 MiB in the largest available low chunk at shell time. See logs/4700s-efi-shell-low-memory.md.
Retrieved the exact Fedora kernel build named in the board logs. Its boot header advertises 76,464,128 bytes of initialization space, larger than every low available descriptor in the shell photo.
Traced Fedora 44 GRUB source package 2.12-53: kernel allocation restores both fallback ceilings to 0x7fffffff even with the above-4G kernel flag. Neither its preferred address nor its fallback fits the photographed map.
Compared the saved discovery capture directly with the unwrapped Robin5 P5 type-0x20 body: all 1,104 bytes identical, including the complete 1,100-byte declared table. The separate physical 13fd read returned 64 ff bytes.
Decoded the upstream v6.19.10 indexed VRAM fallback for the saved discovery probe: 16 dwords through MM_DATA when aperture-mapped=0. Physical RAM contents remain unmeasured.
Derived the conditional CPU counterpart for the high-256 discovery read, 0x46fff0000. Traced the upstream CPU path to a separate ACPI-described TMR and distinguished it from the APOB UMA reservation.
Traced Linux ACPI TMR lookup to AMD3000-series XCC objects and PCI mapping, and scanned stock 4700S bodies and reference BC-250 ACPI tables for the interface.
Verified the BC-250 discovery capture diverges from the BIOS wrapper immediately after the 1,104-byte body. Its remaining bytes have three region-specific periodic patterns and contain no second discovery header.
Decoded the BC-250 ioctl bitmap into per-array effective WGP masks: 0x07 active, 0x18 inactive within five slots, on all four arrays. Hardware and user mask contributions cannot be separated from this result.
Modeled aliasing of inaccessible and valid register values in the GC 10.1 CU count calculation. Either all-ones word mimics a fully disabled shader array; both zero words mimic full capacity.
Correlated the saved PSP early-init fault instruction and zero CPU registers with the v6.19.10 Cyan-specific function-table selection, and distinguished the later headless run reaching invalid aperture setup.
Reproduced both anomalous memory addresses from separate GFXHUB inputs; confirmed that the masked LOCATION_BASE alone reproduces both endpoints of the logged 256 MiB VRAM range.
Checked the physical stock GFX PEI and DXE binaries for all three representations of the BC-250 framebuffer register offsets. Recovered known SMN literals as positive controls, without finding a direct GC-map anchor.
Ran the P5 known-working control. Both apparent DXE register matches resolve to one RIP-relative global; the literal search cannot distinguish the two platforms.
Compared the actual 4700S and P5 GFX PEI window programming disassembly. Both share the equality gate and the same sequence of four indexed targets.
Separated the window-write guard from the optional Set64 return in both PEI images. Both record and fallback paths set the guard; a zero size skips Set64 and still reaches the guard.
Extended the matched GFX PEI path past framebuffer programming through TOP_MEM1/TOP_MEM2 and the following two indexed register transfers on physical stock and P5.
Found a differing stock default at the exit of shared graphics memory setup: P5 token 0x68 defaults to one while physical 4700S 0x55 defaults to zero. This condition gates an indexed 0xe370 write.
Traced optional 0xe370 value to the 0x13b0004c read on the window-programming path, identified the separate incoming edge, and derived the bit transformation.
Extended the optional 0xe370 default comparison to nine GFX PEI modules and their respective PCD databases. All six 4700S defaults were zero and all three Robin defaults one.

## Cross-check against the 4700S drive before new investigations

At the start of each new research question, and before calling a result new, check the 4700S drive's project notes, scripts, raw outputs and matching Codex session for prior work. Record the source path and distinguish confirmed hardware observations from a proposed or simulated test. Continue from the first unresolved question; if only archived copies are available, identify their scope and leave novelty provisional. Latest check: the Toshiba drive is absent from local lsblk. Its Debian host <TAILSCALE_IP> answered Tailscale ping, but two SSH attempts on TCP/22 timed out before authentication. The local physical-comparison-dec08 archive already documents the framebuffer SMN readback and failed GFXHUB register probe. These belong to the earlier agent. The e370/4800S comparison remains pending a full drive/session cross-check.
Checked the two archived 4800S images after retrying the drive host. Their corresponding 0xe370 path uses Get8(0xcc), backed by a zero-default four-byte token. SSH to the Debian drive host still timed out; direct comparison against its Codex history remains pending.
Checked exact short/long push-token Get8 calls and push 0xe370 across the stock and P5 TE module sets; results in logs/e370-te-consumers.tsv. No independently named consumer found by this search. Drive SSH still timed out before authentication.
Compared the e370 branch and its full 1,256-byte initialized PCD database against all four archived non-stock recovery images. Both match stock in every file; the sole TE byte change (0x282) is upstream. This excludes a direct edit of the branch/default in those images, not a runtime override. Drive SSH still times out. Hashes and comparison in logs/recovery-e370-code-and-default.tsv.
Resolved the physical stock Get8 width question by hashing PcdPeim and tracing its native DATA getter. Token 0x55 defaults to a low byte of zero; a two-byte datum does not invalidate this access. Drive host SSH remained unavailable.

Direct Toshiba cross-check succeeded via SSH ProxyCommand=tailscale nc %h %p. The kernel routed ordinary SSH to the LAN gateway. The previous read-only mount pointed to stale sdb3 and returned EIO; remounted the same Fedora partition by UUID on current sdc3, read-only with log replay disabled. Original /home/user/ai-projects/amd-4700s-research/STATUS.md reports queue 3 request 0x1b acknowledged, all four preparation registers changed, framebuffer gate verified at 3, graphics status and both aperture registers still all ones, independent 256 MiB unchanged. Do not repeat this experiment. The on-drive .codex/sessions/rollout-2026-11-26T23-50-37-01a219d6-cce9-7cd2-a054-f2e4404e6c96.jsonl includes the e370 instruction in disassembly and an explicit prior search for 13b0004c. Treat the sequence as previously seen. No physical e370 test was established by these hits. Static PCD metadata scan additionally finds zero name-table offsets and zero DynamicEx entries in the selected three databases (logs/e370-token-metadata.tsv).

2026-12-13 — Cross-checked the original SSD capture logs/live-bios/combined-c03-gate-run.jsonl via the read-only mount. Queue 3 message 0x1b argument 3 returned status 1. Register 0x387c read 0, 3, 0 across prepared, combined, restored. All three snapshots returned 0xffffffff at 0x8008, 0x801c, 0xa5ac and 0xa600. This historical test establishes a responding mailbox and a changing control register. It does not establish GPU execution, rail state or fuse state. No hardware test repeated.

Original SSD cross-check, December 13. The baseline, combined JSONL and follow-up credit capture share boot ID 936e767a-213e-4193-a61e-722338b7e885. In logs/live-bios/c03-prepared-credit-candidates-readonly.txt all three candidate credit offsets (0x9dcc, 0x9dd4, 0x9dd8) returned ffffffff. The size control read 0x100 before and after. Gate 0x387c was already zero, and four preparation registers retained their prepared values. Thus seven distinct graphics-related offsets returned all ones over this boot, only four verified during gate=3. Do not cite the credit reads as measurements during gate=3. The physical result establishes neither credit register identity on 13fd nor fuse state.

Recovery archive byte-count audit. read1.bin hashes to the two matching prewrite dumps documented in recovery-dec06/experiment.md. AFTER.ROM matches the documented experimental image hash and differs from read1 at four byte positions (five bits). NOW1 and NOW2 are identical. Compared with AFTER, NOW1 differs at 7,999 byte positions (55,003 bits), all between 0xa12a and 0x1fdcf, retaining all four altered APCB bytes. This establishes that neither archived NOW file represents a complete restoration of read1. It does not date the board's present flash contents or identify which change caused the latest no-video failure. read1 already included earlier UMA experiments.

Recovery delta classification (AFTER.ROM vs NOW1.ROM). Of 7,999 differing byte positions, 7,997 originally contained ff. The other two are 0xa95f (83 to 03) and 0xd4db (82 to 02). Every changed bit transitions from one to zero in this comparison. NOW1 adds 137 occurrences of the four-byte NVAR marker between 0xd50b and 0xf435. Together these observations strongly favor variable-store updates in previously erased space. The marker count alone is not a count of distinct named settings, and neither timing nor the actor responsible is established. This accounts for the large numerical delta separately from the four APCB changes.

Recovery variable reconstruction. In AFTER→NOW1 the two previously programmed bytes changed at the flag fields of named records Boot0004 (old description Fedora) and SbatLevel. Walking each NVAR record by its declared length from 0xd50b ends at 0xf497 after exactly 137 records. Newly appended Boot0004 descriptions in order are Fedora (0xe0fb), UEFI: ADATA USB Flash Drive, Partition 2 (0xee40), and UEFI: ADATA USB Flash Drive, Partition 1 (0xf2e7). The last retains flags 0x83, the earlier two have 0x03. The captures therefore include concrete USB boot-entry history. This does not identify which BootOrder was selected, establish an actual successful USB boot, or account for a no-video failure. APCB remains separately located and unchanged between AFTER and NOW1.

EFI photo cross-check against the two retained low-placement emulator cases. In the user's photographed memmap -b table the last low boot-services data row ends at inclusive 0x0cffffff. Its exclusive endpoint is 0x0d000000 (208 MiB), exactly the main low descriptor endpoint predicted in recovery-dec06/experiment.md for ascending input order. The reversed-order simulation predicts 0x50000000. The same photo lists reserved 0x51000000–0x70ffffff (512 MiB) and available memory starting at 0x100000000. This is a match on observed boundaries; the 208 MiB is an address span and includes already occupied regions. The photo cannot establish the exact allocation request GRUB failed, the contents of the early HOB, or the cause of the later black-screen event.

Read-only debugfs read of the original SSD ext4 boot partition sdc2: /vmlinuz-6.19.10-300.fc44.x86_64 is 18,479,464 bytes, SHA-256 4b37e4e542a62c580c751787848be6c99e6f908f6712c8c6da85516b8d541de2. HdrS protocol 0x20f, kernel_alignment=0x200000, pref_address=0x1000000, init_size=0x48ec000. The largest low available row visible in the EFI shell photo has 0x2fe0 pages (47.875 MiB), below the installed kernel's contiguous initialization footprint of 72.921875 MiB. This supports a placement failure for loaders requiring that low contiguous region. The shell and GRUB snapshots need not be identical. The first installed-disk photo reports a kernel read error; the explicit allocation error is from the live USB, whose binary has not been measured.

Read-only SSD integrity cross-check. The regular kernel on ext4 /boot, the rescue kernel on ext4 /boot, and the packaged vmlinuz under the separate Btrfs root /usr/lib/modules/6.19.10-300.fc44.x86_64 all yielded SHA-256 4b37e4e542a62c580c751787848be6c99e6f908f6712c8c6da85516b8d541de2. A persistent truncated or divergent regular boot copy is therefore unsupported. Rescue uses the identical kernel and has the same initialization footprint. This does not authenticate the three against an external vendor copy or reproduce the original GRUB read through the 4700S firmware.

Original SSD system journal attribution. Last recorded AMD 4700S CPU boot babdbe73ba094ff88df87d6411b21f54 (journal reports December 11) ended with systemd shutdown, filesystem sync, SIGTERM and Journal stopped. The two subsequent boot IDs fe8b43e40ee649d480dd9004e4a3ad79 and 5eb0427800cf4f1bbf1003627dff992c both identify AMD BC-250 in DMI and CPU0, BIOS P3.00. Thus they cannot demonstrate a later successful Linux boot on the 4700S. One boot's wall clock moved backward, so hardware attribution uses boot IDs, CPU strings and DMI. The BC logs supply an installed BIOS version label only, not a byte match to an archived image.

Offline C0A bit-combination audit: logs/c0a-feature-combination-audit.tsv enumerates all 16 subsets of initially clear indices 1, 6, 7 and 31. For each requested 0→1 transition, the archived enable table and disassembly show only entry, return value 1, and return. None of the 15 nonbaseline combinations introduces an active enable callback. This is a static test of dispatch targets, assuming these transitions are accepted for processing. Generic mask bookkeeping and later consumers remain outside the test.

On a fresh upstream 6.19.10 probe, discovery in amdgpu_device_ip_early_init (amdgpu_device.c:2845,4739) precedes amdgpu_device_ip_init (:4887). GMC software init calls amdgpu_bo_init (gmc_v10_0.c:883), which calls amdgpu_ttm_init (amdgpu_object.c:1080). The latter installs the VRAM aperture mapping (amdgpu_ttm.c:1973,1981). Thus the normal first discovery read in the VRAM branch is expected to use MM_INDEX/MM_DATA before this mapping exists. This narrows the previous two-path interpretation. A failing discovery header on that path does not independently establish what a direct aperture read would return. Historical custom builds require their own source comparison.

Original SSD cross-check, December 6 bounded probe. logs/live-bios/amdgpu-native-tmr-header-readback-2026-12-06.md:18 records pos=0xfff0000, bytes=64, aperture-mapped=0 and 64 FF bytes. research-artifacts/cyan-ipd-readback-instrumentation/0002-bounded-64-byte-tmr-header.patch reads with the upstream VRAM helper then deliberately exits with -EINVAL. The indirect path is therefore established for this specific capture. The probe stopped before attempting discovery parsing. Keep its exit separate from the independent ordinary boot signature failure. The original agent already established this result.

Original SSD archive, paired PCI status. logs/live-bios/amd4700s-c03-paired-status-20261211-092834.log records successful PCI config reads bracketing the indirect 64-byte read, both 0x0810, all data FF. Bit 0x0800 (signaled target abort) was already set. This comparison cannot attribute that flag to the read or exclude a repeated abort with the sticky bit already set. Separately, logs/live-bios/4700s-bar0-vram-tmr-read-2026-12-06.md documents 10,240 FF bytes through BAR0 at the same relative offset. The independent physical memory sample at 0x46fff0000 differed in 10,202 bytes. No demonstrated alias connects those locations. Repeating the BAR0 test or the paired status test adds no discrimination under the same conditions.

BC250_5.00_clv.bin raw directory check. The $PSP directory at file offset 0x8e0000 has zero-based entry 6 at 0x8e0070: 20 00 00 00 50 06 00 00 00 19 98 ff 00 00 00 00. Its type is 0x20, size 0x650, location 0xff981900. Relative to the 16 MiB image base 0xff000000, this resolves exactly to the known wrapper at 0x981900. The 16-byte entry supplies no separate runtime destination. Locating the publisher now requires a consumer of that entry or a separate placement descriptor. The matching runtime payload does not identify which processor copied it.

BC250_5.00_clv.bin secondary reference scan. The 4-byte little-endian wrapper address 0xff981900 occurs once in the entire raw image, at 0x8e0078 inside the PSP directory. Absolute payload address 0xff981a00 and file offsets 0x981900 and 0x981a00 have zero literal matches. The four-entry $BHD at 0xab0000 contains no 24-byte descriptor whose low-24-bit flash source plus nonzero sub-image size covers the wrapper. Other raw $BHD/$BL2 hits had impossible entry counts. This check weakens the idea of a separate plain-address copy descriptor in this image. A type-based lookup, computed address, or reference inside compressed code would evade this scan.

BC-250 PSP trusted OS 0.1C.0.3 body SHA-256 259a31d52ec847df23596ae1c7e736212ff6bab7793af741b83fa62e439ade68. In its decoded instruction listing all three exact movs r0,#0x20 sites feed stores. At 0x5778 the value goes to byte [r5+9]. At 0xf6fc it becomes a stack field before svc 0xf2 with r0=1. At 0x11e20 it becomes a fifth argument to 0xed96. That callee loads it into r8 and forwards it in a stack request containing 0x3115 before svc 0xf2 at 0xedc6. None establishes a directory read. Computed selectors, other operand registers and indirect request handlers remain outside this check.

The 0x3115 request is shared across all three examined trusted-OS listings. Both 4700S builders (body offsets 0xef94 and 0xec68) assemble the same request fields and invoke svc 0xf2 as the BC-250 builder at 0xed96. In the 4700S -a listing, caller 0x114ee also supplies fifth argument 0x20, second argument zero and a local buffer for the fourth argument, followed by the same r9 versus 0x4154 test as the BC caller. This specifically rules out absence of the request builder and this argument pattern from the archived 4700S firmware family. Execution, meaning and publication destination are unresolved.

Control-flow check for request 0x3115. In BC TOS the direct branch at 0x11e10 tests saved status r7 for zero. In 4700S variant -a the corresponding branch at 0x114d2 tests r4 for zero. Both precede the fifth argument 0x20. On the BC path through 0x11dc6, r7 receives svc 0x74 return; modes r5=1 or 3 skip a later svc 0xf2, while other modes reaching 0x11ddc replace r7 with its return. Hence the final branch is a shared status test with multiple producers. No boot capture establishes which predecessor ran. Treating the branch as a single GPU-enable flag would misinterpret the code.

BC request 0x3115 argument interpretation. At 0x116f0–0x116f8 the caller sets r2=32 and passes the same stack buffer later used as argument four at 0x11e2a. A buffer length is a concrete alternative interpretation of the fifth argument 0x20. After the call, both BC and 4700S -a branch on r9 versus 0x4154, overwrite r0 on either path, and return the saved pre-call status (BC r7 at 0x11e4e, 4700S r4 at 0x11510). The request may have side effects but its scalar return does not decide success of this caller. Deprioritize this immediate as a discovery-directory selector.

The 10 KiB BC runtime capture contains neither the exact 256-byte type-0x20 header nor any of the eight aligned 32-byte chunks from its 256-byte signature. Only the 1,104-byte payload is confirmed present. This constrains the runtime object format within the sampled window only; it does not identify a verifier or copy routine.

Capture provenance qualification. The original SSD reference folder contains the dated BIN, parsed JSON and CRAT capture. The archived live-CU report cites the BIN; the inspected references do not specify a physical address or acquisition command. Upstream v7.3.5 amdgpu_discovery.c lines 372–373 point the debugfs blob at the driver buffer. Treat the observed byte match as data available at runtime, with physical addressing unverified. The parsed binary header declares 1,100 bytes, plus four zero bytes to the 1,104-byte firmware payload boundary.

BC-250 runtime check: kernel 7.3.6-ogc4.1.fc45.x86_64, card0 device 0x13fe, amdgpu discovery parameter -1. No ip_discovery.bin* present in /usr/lib/firmware/amdgpu at inspection. This is evidence against explicit mode-2 file sideload on this boot. It does not establish the acquisition route of the archived December 6 capture or a physical destination.

Correction from original SSD raw captures. On physical 4700S boot [REDACTED_UUID], logs/live-bios/cyan-tmr-scratch-live-read-2026-12-05.txt records MP0_SMN_C2PMSG_33=0x80000000 at BAR5+0x58184. Same capture: RCC_CONFIG_MEMSIZE=0x100 and scratch 0–2 zero. Separately c03-ready-mailbox-passive.json records 0xffffffff at that offset on boot [REDACTED_UUID]. The previous statement that no mailbox reading was recorded is superseded. These are isolated samples on distinct boots, without a measured transition or shader test. Neither establishes the value during the driver poll on a third boot.

Original SSD c03-discovery-mailbox-timeline.tsv: on boot 696fe0a5 the invalid discovery signature was logged 671 microseconds after the modesetting initialization message. Queue 0 and queue 3 postboot mailbox responses occurred later (about 34.66 and 36.47 seconds since boot). These cannot establish a GPU-ready transition before the earlier failure; neither response measures a CU harvest fuse.

Original SSD evidence for hypothesis F: logs/live-bios/4700s-cu-mask-candidate-read-2026-12-06.md records two whole all-ones dwords at BAR5+0x89bc and +0x89c0 on boot [REDACTED_UUID]. Addresses came from the Cyan family map with unvalidated GC base for 13fd. Counting inactive bits from these reads is invalid. The separate BC-250 DRM query on December 6 gave four rows of 0x3f (24 active CUs against 40 topology slots). This paired evidence distinguishes a real driver bitmap from an indeterminate register read; neither yields a physical fuse count on 4700S.

Original SSD stock-driver traces resolve the C03 probe-time mailbox ambiguity for two later probes. Each of logs/live-bios/c03-stock-discovery-rreg.trace and c03-stock-discovery-selectors.trace contains exactly one read of dword index 0x16061 returning 0xffffffff, one of 0xde3 returning 0x100 and 2,560 reads of MM_DATA index 1 returning 0xffffffff. The driver proceeded immediately from the all-ones mailbox to the size and 10 KiB indexed read. These trace timestamps are around 41,700 and 41,736 seconds, distinct from the 17-second first boot probe. The passive Dec 5 0x80000000 sample is also a separate observation.

Original SSD system journal queried by exact boot ID. Both mailbox boots report Fedora 6.19.10-300.fc44.x86_64 and BIOS version string 5.13. Their DMI BIOS dates differ: 05/28/2021 for 0a0e42cb (0x80000000 passive sample), 04/08/2021 for 696fe0a5 (0xffffffff). This is a concrete firmware identity difference; DMI strings do not identify flashed bytes, settings or the causal change. Both report 16/16 memory slots populated.

Six archived 4700S package release notes and extracted UEFI body.bin trees checked. C03 release notes date 2021-04-08 and its decompressed Setup content includes 04/08/2021, matching the April boot. No literal ASCII or UTF-16LE 05/28/2021 found in the six extracted trees, and none of their release notes is dated May 28. This identifies C03 as an April firmware family match, without authenticating the flashed bytes. The May boot remains unidentified by this stock-release comparison; inspect the board-specific pre-modification SPI dump for the same Setup date.

Verified board-stock.bin SHA-256 ad11c68edd03db7347a3f99d0a0b5564ae8919fdc225b82739cd5cf96beba67f. Its extracted Setup PE32 (192128 bytes, SHA-256 1e606bde3fdb3bf114bab2f3137eba15a773558d53c60be43b35efd3feb14ec6) embeds UTF-16LE 05/28/2021. Public C03 Setup PE32 (150496 bytes, SHA-256 603693cc3918c1e35244e7cc2266f8322c6ded098427f44c64586b3d1e3376f0) embeds 04/08/2021. Both observed boot dates now match actual archived firmware families. Neither date authenticates a complete boot image or identifies the cause of the mailbox difference.

Raw PSP directory comparison of board-stock.bin and C03. Both off-chip SMU slots (types 8 and 0x12) have size 262656 in both images, but their header version bytes at +0x60 change from 00 0d 46 00 (April) to 00 0e 46 00 (May). All five ABL stages also change header version bytes, from 00 07 04 21 to 00 26 05 21. ABL4 grows from 39872 to 39936 bytes. In contrast the complete extracted C03 UMC firmware and xHCI object each match exactly once in the May raw dump. This isolates changed firmware families, without assigning mailbox behavior to any one component; the DMI family match does not establish which image or controller version actually executed.

At root PSP directory offset 0x8e0000 the six May board-backup entry types absent from public April C03 are 0x01, 0x02, 0x04, 0x0c, 0x28 and 0x51. Four (01,02,28,51) also appear in BC-250 P5 CLV. None of their complete declared flash byte ranges is identical between May and BC; types 02 and 28 have identical sizes across those two images. Type 01 is only 12 bytes on May, versus 46592 on BC, so a shared type alone cannot establish equivalent executable contents. Discovery type 20 is absent in both 4700S root directories. This compares a board flash snapshot with a vendor update image, so directory absence in C03 cannot establish absence from the actual C03-dated board boot.

Recovery snapshot check: NOW1.ROM, NOW2.ROM, AFTER.ROM, read1.bin and board-stock.bin share the same 18-entry PSP root table at 0x8e0000 (SHA-256 prefix 5d452659da6b3265b039). Public C03 has 12 entries there. These files supply no independent record of the April-dated boot.

BC P5 post-ack control flow (SMU 0.58.7.1, header stripped). After bit 1 is seen at 0x0100b034, instructions 0x2a330 through 0x2a33f load literal [0x171dc]=0x12f2c, read internal word 0x12f38, and if bit 0 is set write word AND 0xfffffffe there before returning. This is a separate address from the request register and the AND preserves bits 31 through 1. The following helper at 0x2a344 uses literals 0x01130600 and 0x01109a00. Early read-modify-writes touch 0x01130800, 0x01109dcc, 0x01109dd4 and 0x01109dd8. The observed sequence narrows the downstream consumers but does not assign physical block names, prove GPU power or read a CU fuse.

Alignment of board-original 046E preparation and BC P5 0587. Following the common command-9 submission/completion calls, two helper pairs (046E 0x23a64/0x23d48, BC 0x24594/0x24878) have corresponding initial instruction sequences despite relocated literals/calls. At the return from the second helper, 046E 0x27fd5 loads 2 and calls its state setter. BC instead begins the additional block at 0x2a25d and only loads 2 at 0x2a2a4, a 71-byte interval containing the request/poll call plus additional setup. This localizes an omitted instruction sequence in the parent on the May image; any equivalent behavior inside other callees remains unproved. State 2 alone therefore cannot establish a completed handshake.

BC P5 request data provenance and follow-up stores. Literal words at 0x17fac and 0x17fb0 are 0x7576 and 0x7570. The routine initially saves the old 0x0100b00c word to its stack, then overwrites both halfwords before the write, leaving no original bits in the result. Thus 0x75767570 is fixed on this code path, independent of any previous register contents. Parent register a6 is assigned 1 at 0x2a1d5; after normal return it writes 1 to both 0x0100b004 and 0x0100b008. The following literal 0x17fa8 resolves to 0x0100b200 and the store at 0x2a282 writes 0xf to 0x0100b2e0. No block identity or CU mask follows from these literal values.

BC P5 second use of the post-ack register: routine 0x200f8 loads a4=1 at 0x20104 and pool word 0x17564 into a8 at 0x20178. At 0x2019d and 0x201a3 it writes zero then one to internal 0x0100b008 with a memory barrier between. It then updates fields of 0x01109dd8 using packed bits from another word, a destination also used by helper 0x2a344 after the handshake. Independent code references tie the two address ranges together. This does not identify their hardware owner or establish that 0x0100b008 is an enable bit.

Cross-build scan for adjacent stores at displacement 0x208 separated by memw (any data registers, same base register). Two sites in each of five 4700S primary listings and three in BC P5. In board-original 046E the two candidates at 0x1f499 and 0x1f4e2 resolve via literal loads to 0x0221f008 and 0x01f38008, respectively. The BC-specific third site at 0x2019d resolves to 0x0100b008. This bounded motif search excludes those two apparent matches as equivalent-address sequences; it cannot exclude differently compiled access.

BC 0587 post-ack helper at 0x2a9d4. Both outcomes of the bit-0 branch at 0x2a292 converge on this call. Literal pools resolve to 0x0115aa00 and 0x0113ea00. The helper reads high word at 0x0115ac1c and low at 0x0115ac20, adds two to the low word with carry into the high word, and stores low then high at 0x0113ede4 and 0x0113ede8. It returns before the next configuration helper and state 2. This arithmetic transfer is a further cross-firmware search signature; its unit and hardware purpose are unknown.

Attribution correction: original SSD logs/status-before-combined-c03-test.md lines 27, 31, 195 and 199 already document the BC ack loop, normalized comparison, firmware-local to fabric mapping, and absence of forwarding of the sampled ack. Recent local traces overlap prior work. No live target read or identified responding hardware block is documented there.

Mirrored the 90014-byte original SSD checkpoint as logs/physical-comparison-dec08/ssd-status-before-combined-c03-test.md, SHA-256 3104321191f34c88869f0345147e86584edb8823b1559c230d9aaa259491c95a verified against its read-only source. Relative links inside the snapshot refer to the SSD project.

Owner measurement from original SSD PCB_COMPARISON.md:105 and archived checkpoint line 21 supersedes the earlier photo-only assessment. On the read1.bin normal boot with 256 MiB high UMA and 1002:13fd exposed, the owner reported approximately 0.7–0.8 V at both CORE_RUN_B and GFX_RUN_B. Ground reference was not recorded. This supports voltage at the labeled node on that boot. Rail independence, connectivity to the die, load current, sequencing relative to the PMFW handshake and shader power remain unresolved. The readings are owner-reported; no new electrical test was performed.

BC runtime table page association: decoded GC, SDMA0 and SDMA1 all list segment 2 dword base 0x02402c00. Verified the little-endian base in each record in the archived runtime BIN. Multiplication by four gives byte base 0x0900b000. Earlier agent’s candidate fabric addresses 0x0900b00c and 0x0900b034 therefore land at +0x0c and +0x34 of this shared base. This gives a graphics/DMA association at page level only. The table gives no per-register owner, field semantics, access permission or 4700S equivalent.

Independent page-association control. Steam Deck LCD F7A0133 signed type-0x20 body also assigns dword base 0x02402c00 as segment 2 to GC 10.3.1 and SDMA0 5.2.1. Both records have exactly the same three bases as the BC-250 graphics and DMA records. This supports a shared architectural page across these two designs while weakening any claim that its base alone identifies a BC-specific startup operation. No 4700S equivalent or per-register ownership is established.

Compared the instruction sequence for the BC post-acknowledgement 64-bit transfer across six primary controller listings. Only the BC positive control matched. See [per-image counts](logs/xtensa/post-ack-carry-motif.tsv).

Offline BC discovery cross-check for the post-acknowledgement transfer. Applying the candidate +0x08000000 fabric translation and converting discovery dword bases to bytes recovers GC and both SDMA instances on the handshake page as a positive control. No advertised segment starts on either transfer page (0x0915a000 or 0x0913e000). The table gives bases, not lengths, so this test cannot assign the registers or exclude a larger segment. [Address-by-address results](logs/xtensa/post-ack-discovery-pages.tsv).

Offline independent-board mask test. [Checker](scripts/check_wgp_shadow.py) accepts four ascending candidate bytes and four factory DRM CU masks from the same board. The BC reference (four 0x18 bytes, four 0x3f masks) accepts both encodings and every one of 24 lane permutations. A synthetic asymmetric control (bytes 1,2,4,8 and CU masks 1020,1011,975,831) accepts exactly one forward order and rejects the reversed encoding. An independent physical capture is still needed.

Reviewed 33 issue bodies/comments from BC unlock issues 4, 10, 17 and 18. Issues 10 and 18 report distinct asymmetric 24-CU layouts. None of the reviewed text contains 5d5c. With leftmost pair assigned WGP0, issue 10 predicts one low-five disable field 0x14 and three 0x18; issue 18 predicts one 0x11 and three 0x18. These are prospective low-forward model predictions, not hardware reads. [Issue 10](https://github.com/duggasco/bc250-40cu-unlock/issues/10) · [Issue 18](https://github.com/duggasco/bc250-40cu-unlock/issues/18)

Verified glyph order against archived cu_map.sh (SHA-256 123cac725f66a3c5e02927cae0fc39cd220b78215b54bdb67620f62e6a1be513). Its primary map renders DRM bitmap bits 0 through 9 from left to right. The optional health overlay separately hardcodes the first six CUs as present unless a FAIL overrides them; use the primary rows for mask comparisons. Decoded all eight issue rows in [predictions](logs/bc250-public-map-predictions.tsv). The precise script revision each reporter ran and the factory status of their configuration are unverified.

Offline discovery-location comparison. With valid nonzero VRAM size on bare metal, archived 6.19.10 reads the default VRAM location. Archived 7.3.6 first tests the four-byte signature there and, on mismatch, uses DRIVER_SCRATCH_2 as a byte size and DRIVER_SCRATCH_0/1 as a 64-bit offset if the size is nonzero. An existing capture of these three firmware-published fields could distinguish a relocated table from a missing default header. No target values or successful alternate lookup were established.

Cross-checked the read-only original SSD. C03 boot 64d5f970 post-reprobe recorded 0x378c=0x100, four prep and four graphics values. None cover BAR5 byte offsets 0x250, 0x254, 0x258 (Linux 7.3.6 scratch dword indices 0x94–0x96). Text search of live-bios files matching *bar5*, *reprobe*, and *boot*.jsonl also found no named fields or hexadecimal byte-offset matches. Binary dumps and differently named or encoded records are outside this search. Alternate table location remains unknown.

Original SSD raw capture audit. Enumerated all 16 .bin/.raw/.dump files under logs/live-bios. The 4096-byte December 4 live-pci-recheck/full-0000-01-00.0.bin begins 22 10 5a 14, identifying PCI configuration for 1022:145a, unlike the later graphics endpoint 1002:13fd at the same bus address. Reading its bytes at 0x250 would mix both device and address space. The full project filename search found no BAR5/resource5/MMIO file also named as a dump, raw binary, snapshot or capture. The alternate discovery pointer remains unmeasured in these records.

Discovery coverage audit on original SSD. TMR-analysis.json records a 10,240-byte CPU-side capture at physical 0x46fff0000 with zero occurrences of the discovery signature. That interval covers 0.003815% of 256 MiB. The indirect driver trace read the same relative interval, so it adds another access path without adding address coverage. No full-size UMA capture surfaced among live-bios files over 9 MiB named for UMA/TMR/BAR0/VRAM/GDDR/memory. The 16 MiB prewrite/postwrite images describe BIOS configurations. A relocated table elsewhere in the carveout cannot be excluded from this evidence.

Cross-check of the two December 6 forced-profile runs. The donor-assisted 12:19 kernel journal and the separate 16:46 legacy preflight recorded the same VRAM range. Its inclusive length is exactly 256 MiB, starting 16 MiB below the 48-bit boundary and extending 240 MiB beyond it. Thus the logs agree on the size and reproduce the same erroneous placement across two discovery paths. Their shared candidate GFXHUB register mapping prevents using this agreement as independent hardware validation. See [journal](logs/physical-comparison-dec08/cyan2-headless-retry-kernel-2026-12-06.txt) and [preflight](logs/physical-comparison-dec08/cyan-legacy-gmc-preflight-result-2026-12-06.md).

The two invalid bases have distinct inputs. Linux 6.19.10 gfxhub_v2_0_get_fb_location reads GCMC_VM_FB_LOCATION_BASE (candidate BAR5 0xa600), masks to 24 bits and shifts left 24, yielding VRAM base 0xffffff000000 on all ones. gfxhub_v2_0_get_mc_fb_offset reads GCMC_VM_FB_OFFSET (candidate 0xa5ac) and shifts the entire word left 24, yielding aperture base 0xffffffff000000. gmc_v10_0.c uses these accessors at lines 672 and 719 respectively. Both outputs are explained by the observed all-ones inputs. They provide no independent measurement of physical memory placement.

Verified discovery sample address against independently reconstructed UMA endpoints; calculation and cross-boot caveat recorded in FINAL_REPORT.md.

Original SSD provenance check for UMA. GFXMEM3-decoded.json descriptor 3 gives base 0x460000000, size 0x10000000 and attribute 2. GFXMEM3.BIN and TMRDUMP.BIN have distinct archive mtimes (16:31 and 23:22 on Dec 5). Only TMRSTART/TMRDUMP/TMRSTAT are listed as fresh outputs of the latter UEFI run. Co-location cannot establish same-boot HOB provenance. The TMR status independently confirms the 10 KiB was reserved on the read boot, without identifying all bounds of that reservation.

Correction to the earlier filename-limited scratch-register search. Original SSD logs/live-bios/cyan-tmr-scratch-live-read-2026-12-05.txt explicitly records December 5 physical BAR5 reads at 0x250, 0x254 and 0x258: all zero, while C2PMSG_33 was 0x80000000 and MEMSIZE was 0x100. Thus the newer driver would receive no alternate discovery location via those registers on that capture. This does not establish their values on the later C03 boot.

Cross-linked original SSD captures by boot ID 0a0e42cb-71e5-4b11-9eb3-3c6e47a23f3b. At 20:18 EET, scratch 0/1/2 returned zero, ready 0x80000000 and MEMSIZE 0x100. At 22:41 on that boot, BAR5 byte 0x5a800 (IP_DISCOVERY_VERSION) returned 2 on unbound 1002:13fd. Both reports record PCI command 3. This establishes a responsive version register and an empty alternate handoff on the same boot, sampled at different times. Neither identifies the signed SMU build or proves discovery data was published.

Discovery-version read dependency in the archived matching kernel. The invalid binary signature at line 507 sets -EINVAL before the error exit. Successful validation returns before the only named register read in this file. At line 648 only hardware value 4, with software discovery mode other than 2, invokes a RAS boot-status query. The handler then returns the original error. The separately measured hardware value 2 therefore provides evidence of register responsiveness but supplies neither a table version for parsing nor an alternative discovery path in this routine. [Kernel source](sources/linux-v6.19.10-upstream-audit/linux-6.19.10/drivers/gpu/drm/amd/amdgpu/amdgpu_discovery.c:648).

The PCI-identified 24-CU BC reference reports a 10,668,912,640-byte device-local heap, but maxBufferSize and maxMemoryAllocationSize are each 0xfffffffc (4 GiB minus four bytes). A 9 GiB weights payload resident entirely in ordinary Vulkan buffers would therefore require at least three buffers on this captured stack, before allocator overhead, scratch buffers and KV cache. This is a lower bound, not a measured model footprint. The RADV report identifies 0x13fe; the separate logs/vulkan.txt identifies llvmpipe and cannot serve as a hardware reference. [RADV device limits](logs/live-bc250-2026-11-27/vulkan-radv.txt) and [heap capture](logs/live-bc250-2026-11-27/vulkan-memory-heaps.txt).

Reconciled the performance report with the later 13fd PCI enumeration. Reviewed the separate November BC clock snapshots and found no workload-linked clock sample there to calibrate the hypothetical frequency columns.

Replaced the obsolete pre-hardware README verdict and promoted the evidence-backed physical-board verdict to the front of FINAL_REPORT. The November baseline remains dated separately.

Rehashed all six archived public 4700S primary SMU wrappers: four distinct hashes, with C07–C09 identical. The archived owner-board C04 contributes the fifth primary version. Corrected the stale C04 acquisition statement in FIRMWARE_COMPARISON.md. [Wrapper hashes](logs/xtensa/public-4700s-primary-wrapper-hashes.tsv).

Compared all six public secondary SMU wrappers and cross-checked the shared PSP entry filenames in C07–C09. See FIRMWARE_COMPARISON.md.

C07–C09 extracted APCB comparison. Each pair differs at exactly three offsets in the 8192-byte entry: 0xc, 0xd and 0x10. The entire declared payload (0x20 through 0x487 inclusive) is identical, as is trailing padding. No changed configuration record in this entry can account for a release-dependent GPU startup difference. [Byte and hash comparison](logs/apcb-c07-c09-payload.tsv).

Rehashed the extracted PE32/TE executable sections indexed under graphics-related module names for C07–C09. AmdNbioGfxARIPei, AmdNbioGfxARIDxe and GraphicsConsole each matched byte for byte across all three builds. This controls for changes inside these executables. Their callers, supplied configuration and dispatch conditions remain separate questions. [Per-release hashes](logs/c07-c09-graphics-executables.tsv).

C07–C09 graphics dispatch comparison. Each graphics module has a 72-byte dependency expression identical across the three builds. Each expression requires four interfaces simultaneously. PEI and DXE use different GUID sets. A release-specific change in these expressions is excluded. Actual interface installation and module execution remain boot-dependent. [Section hashes](logs/c07-c09-graphics-dependencies.tsv) and [decoded expressions](logs/c07-graphics-depex-decoded.txt).

Searched the indexed extracted PE32/TE images in C07–C09 for the eight graphics dispatch interface GUIDs in EFI byte order. All eight were found, across 53 interface/module pairs and 39 distinct module GUIDs. Every matching executable hash multiset was identical across releases. This constrains differences in direct literal users. Presence alone cannot distinguish installation, lookup or notification, and the scan excludes indirect GUID construction and data supplied outside the executable. [Reference matrix](logs/c07-c09-graphics-interface-references.tsv).

Rehashed every indexed PE32 and TE executable in C07–C09 and grouped by GUID and name, preserving duplicate counts. Of 236 module groups, 6 have a differing hash set or presence. Embedded raw data and dependencies are outside this executable-only comparison. [Changed groups](logs/c07-c09-changed-uefi-executables.tsv).

Setup executable byte audit across C07–C09. All three are 191424 bytes. C07→C08 changes six bytes and C08→C09 fourteen. Every change falls in release/version strings or immediate operands populating year/month/day/hour/minute/second on the stack. The encoded dates match the adjacent release date strings (2021-08-05, 2021-08-25, 2022-02-14). No changed graphics default or branch instruction was found in the Setup PE32 section. Separate HII or NVRAM data is outside this comparison. [Byte context](logs/setup-c07-c09-version-fields.tsv).

Validated the Setup HII headers and hashed each declared package across C07–C09. The complete 0x46e8-byte form package and 0x1723c-byte English string package match, as do the adjacent dependency, UI and version section bodies. This rules out changed form-encoded defaults in this Setup package. Board NVRAM and defaults supplied externally remain separate. [Package hashes](logs/setup-c07-c09-hii-packages.tsv).

Both extracted StdDefaults bodies (NVAR store and external defaults) in each of C07, C08 and C09 are byte-identical across all six copies (1623 bytes each). This includes nested packaged Setup values and leaves runtime variable overrides unresolved. [Hashes](logs/c07-c09-standard-defaults.tsv).

Both StdDefaults copies match across C06–C0A. C03 uses a smaller 1539-byte container instead of 1623 bytes. Comparing extracted child bodies by name, length and SHA-256 with multiplicity preserves same-named Setup entries. See [release hashes](logs/public-4700s-defaults.tsv).

Decoded each release’s own Setup forms and verified the EC87D643 Setup store size matched the corresponding 371/405-byte default payload. All 128 uniquely matchable OneOf/Numeric/CheckBox entries (by prompt, opcode and width) had identical packaged values at their respective offsets. Duplicated prompts, unmatched options and unreferenced bytes remain unresolved. [Named defaults](logs/c03-c06-setup-named-defaults.tsv).

Within the main Setup varstore, counted decoded questions with explicit offsets by opcode and prompt, retaining duplicates. All named count increases in C06 concern Security Device Support or AMD fTPM; the unlabeled 8-bit Numeric count rises from four to ten, all in Save & Exit in both builds. Form placement alone does not identify their consumers. No newly named integrated graphics control surfaced. [Count changes](logs/c03-c06-setup-question-count-changes.tsv).

C06 Setup payload can be reduced byte-for-byte to C03 by removing its 34 bytes at offsets 0x08–0x29 inclusive. The four older unlabeled questions shift by exactly 34 bytes and all six additional unlabeled questions start inside this interval. No named question in the inspected forms starts at those six offsets. Their firmware consumers remain unknown. [Offsets](logs/setup-hidden-offset-aliases.tsv).

C06 IFR use trace resolves a role for all six additional unlabeled fields. Questions 0x11e/11f/120 occur in six equality tests gating three Trusted Computing navigation entries in Advanced. Questions 0x119/11a/11b occur in nineteen equality tests in Trusted Computing form 0x271a, including TPM/TCM status visibility and graying. These references establish a security-menu use for all six fields; separate native consumers and other bytes in the insertion remain unclassified. [Condition sites](logs/c06-hidden-setup-condition-uses.tsv).

The stock board C04 packaged main Setup default already matches C06 byte for byte (405 bytes). The 34-byte insertion therefore predates the public C06 update on this board. Its saved 405-byte Setup entry differs from its packaged default at 11 offsets, including 5 within the insertion. This is a snapshot of stored bytes; it does not identify which values were used at boot. [Hashes](logs/c04-board-setup-default-and-saved.tsv).

Decoded the physical C04 Setup executable. All three formerly unassigned differing bytes inside its 34-byte insertion (0x1c–0x1e) start unnamed questions referenced by equality conditions in Trusted Computing form 0x271b. Another byte (0xe) also has Trusted Computing references; 0x14 has Advanced-form references. Outside the insertion three named saved settings are SVM Mode and Boot Options #1 and #3. A question match identifies a menu consumer, without proving that it is the only consumer. [C04 question map](logs/c04-saved-setup-question-map.tsv) and [condition sites](logs/c04-saved-setup-conditions.tsv).

C03’s physically exercised preparation path calls helpers at 0x27eff and 0x27f02, loads argument 2 at 0x27f05 and calls 0x27cfc. This four-instruction setter loads a pointer, stores one byte at +2 and returns without reading hardware. Board C04 has the same control-flow shape at 0x27fcf through 0x27fd7 and the same setter form at 0x27dcc. Neither parent inserts the BC-specific synchronization sequence between these helpers and the state assignment. Physical confirmation extends to the preparation-register changes only; execution of the state store was not captured.

Direct setter caller audit on decoded C03 and board C04. Both listings have exactly four direct call8 sites, with immediate state arguments 3, 0, 1, 2 in address order. In C03 the preparation routine increments a word at state-structure offset 0x28 before reading the +2 state byte. If already 2, it calls 0x231c and returns at 0x27e59, skipping the state-1 store and preparation writes. Thus a repeated request may increment an entry counter while skipping hardware preparation. No archived live counter or state-byte measurement is inferred. See logs/xtensa/c03-smu046d-body.instructions.tsv addresses 0x27e2c–0x27e5d.

C03 command-9 submission at 0x1b488 skips the data and command stores when status bit 31 is clear. On submission it sets a pending byte. Completion at 0x1b4c0 returns 0xff immediately if pending is zero; otherwise it polls bit 31 without an explicit timeout, reads two result words and returns the low 16 status bits. At 0x27ef9 the preparation caller overwrites the scalar result and continues. Thus the four earlier register changes distinguish neither a completed command 9 nor a stall, and the later state setter does not require a checked success result from that transaction. No live status or pending-byte sample establishes which case occurred.

C03 primary decoded body literal 0x170a0 contains little-endian 0x01210600. Submission/completion helpers address controller-local status/command 0x01210718 and data 0x01210700/704. Literal 0x170a4 contains 0x7a8c, the pending-byte address. This is a separate transaction from BC SMU-local 0x0100b034. The original C03 four-register postboot JSONL and post-reprobe register list have no explicit match for these fields. Host accessibility, physical recipient, and observed completion remain unknown.

C03 command-9 usage scope. Each submission/completion helper has one decoded direct call8, both from preparation. A third routine at 0x1b444 reads 0x01210718, masks with literal 0x7fffffff and writes back, explicitly clearing bit 31. It has no recovered direct call8 or aligned literal equal to its entry in the decoded body. This establishes software can clear the bit in that routine, not who sets it or whether that routine executes. [Reference counts](logs/xtensa/c03-command9-helper-references.tsv).

C03 and BC P5 command-9 comparison: both preparation routines zero two stack words, pass the stack pointer and immediate 9 to 0x1b488, and call completion at 0x1b4c0. Their literal pools resolve to identical controller-local data and status addresses; the pending byte differs (C03 0x7a8c, BC 0x7adc). On the submitting branch both encode command 9 as 0x00090000. This excludes a different command number or register address at this step as a static difference. Runtime readiness and response remain unknown. [Resolved operands](logs/xtensa/command9-platform-addresses.tsv).

BC P5 pre-handshake call 0x2a265 uses selector 25 and word at internal address 0x1087c. Its callee 0x23a64 indexes 28-byte entries and reads byte 0xfa64, which is 7 in the archived image. It then uses a 72-byte stride into a second table and reads word at 0xf76c under that image value. After helper calls and unsigned float truncation, it forwards the low eight bits of the converted result with the original selector to 0x23890. Thus 0x19 is demonstrably a table index here. No clock unit, CU bitmap meaning, or live table value is established.

BC selector 25 adds a distinct readiness poll before the b034 handshake. In the archived P5 image the table word at 0xfa78 is 0x5f8fc. With literal mask 0xfffff and base 0x010ffe00, helper 0x235c8 has a conditional direct store to 0x0115f8fc. After it returns, 0x23941–0x23947 polls bit 16 at 0x0115f920 (selector word +0x24 under the same translation) without an explicit timeout. These resolved addresses assume the runtime table word retains its image value. Normal execution of this route must pass the poll before the parent calls 0x2a2f4. Register ownership, operating units and live values remain unverified.

All five 4700S primary listings and BC P5 contain three direct memw/load-at-0x200/bit-16-backedge loops. For the C03 helper at 0x22d40, applying selector 25 to the image table yields entry word 0x5f8fc and poll address 0x115f920 at 0x22df1. This is a hypothetical evaluation of a helper, not a call trace with selector 25 on 4700S. The bit-16 poll implementation itself is shared, unlike the later BC bit-0/bit-1 handshake for which no equivalent direct sequence was found. [Cross-build loop sites](logs/xtensa/bit16-poll-offset200.tsv).

C03 caller check, 2026-12-13. The saved instruction listing contains two direct calls to 0x22f14, at 0x1b0bc and 0x1b0c4. Their first arguments are 2 and 0 respectively. Neither supplies selector 25. Indirect calls and other paths remain unresolved.

Cross-build selector check. All six instruction listings have the same pair of direct calls at 0x1b0bc and 0x1b0c4 with immediate selectors 2 and 0. Only BC P5 has a third direct call to that same wrapper, at 0x2a265 with selector 25. This bounds direct call8 references in these listings. Indirect dispatch and calls to lower-level routines remain possible. [Call sites by build](logs/xtensa/selector-wrapper-direct-sites.tsv).

Mailbox audit cross-check. Removing the five-edge traversal cap from the Gemini C03 audit associates one more routine, 0x030a30, with four mailbox entries. Of the 62 literal-matched routines, 38 still lack a recovered mailbox path. Static reachability does not establish a GPU wake operation. [Unbounded traversal](logs/xtensa/c03-hw-mailbox-unbounded.txt).

C03 mailbox-reachable routine 0x030a30. The literal 0x01000000 at pool offset 0x17120 is loaded at 0x30a70 and ORed into the data at 0x30a73 when the mode byte equals 3. It represents bit 24 here. Each loop iteration constructs its address from the top 12 bits of the word at a2+4, the word at a3+0x20, and 0x20+4*index. The loop calls 0x29f8, clears bits 25–26 for mode 1 or sets them otherwise, sets bit 24 for mode 3, replaces the low byte, then calls 0x2a74. The sole literal that flagged this function as an RSMU reference is a data mask. The target range still depends on runtime inputs. No fixed GPU wake address is demonstrated by this hit.

C03 caller 0x2e275 is the sole decoded direct call8 to 0x30a30. The executed branch requires the low nibble of the word at a5 to equal 2 and the low nibble at a3+0x2c to equal zero. At 0x2e269–0x2e273 it extracts bits 6–19 from the former word, shifts them back by 6 and stores that 64-byte-aligned offset at a3+0x20. The remaining high address bits and loop indices come from other fields. This demonstrates structured input-dependent addressing. Neither a fixed graphics destination nor control of those fields from a host mailbox has been established.

C03 helper access width and window. The caller passes width selector 2 to both 0x29f8 and 0x2a74. The corresponding branches at 0x2a47 and 0x2ac3 mask the supplied address with 0xfffff, add 0x02bfff80 and apply displacement 0x80 for a 32-bit load/store. Thus the controller-local window is 0x02c00000 through 0x02cfffff. Both helpers first update the low halfword of the word at 0x03220038 using address bits extracted by SRC. This identifies a windowed word access, while the underlying target and address-space ownership require separate evidence.

C03 record provenance. On the call at 0x30f3c, the third argument to parser 0x2e15c is the result of 0x3010c. That helper starts at input pointer +0x14 and advances by the leading length byte of each skipped record, then calls 0x30064. The parser begins processing at resulting record +8. Its loop obtains subsequent entries via 0x300b0, which advances four bytes for type 2 and eight for types 1 and 3 before calling 0x30064. Thus this path walks a packed table. Its format alone does not identify a GPU target. A second direct parser caller is 0x2e3ea.

C03 packed-table base resolved offline. Routine 0x30018 passes 0x2000 to 0x24888. Equality selects the return literal 0x3e000. Store 0x30029 places that in 0x193f4, and 0x30030 stores base+0x1794 = 0x3f794 at 0x193f0. Initializer 0x301cc separately clears both globals. The archived interval [0x3e000,0x3f794) has 0 nonzero bytes. The base is therefore statically recoverable. Runtime contents and their producer remain separate questions.

C03 initialization at 0x31b53–0x31b81 passes mode 3, the packed-table base, immediate 1, a pointer to a four-byte 0xa5 pattern, and zero to 0x325a4. That callee dereferences the global at 0x193f0 and stores its second argument at context+4. With the pointer pair established by 0x30018 this saves 0x3e000 at 0x3f798. These explicit stores establish context metadata and a reference to the record buffer. They do not establish a record payload transfer. The two intervening callees 0x31454 and 0x34560 and other producers still warrant separate inspection.

C03 producer check. Both intervening routines are leaves. 0x31454 updates a single word at context+0x824 (0x3ffb8). The complete 0x34560 body writes at context+0x7fc through +0x81b (0x3ff90 through 0x3ffaf), including a sixteen-byte 0xff fill and three zero words. All stores are beyond the packed-record interval [0x3e000,0x3f794). These two calls can be excluded as direct record producers on this initialization path.

BC P5 control for the packed-record hypothesis. P5 initializer 0x34b78 requests 0x2000 from 0x2536c, yielding base 0x3e000, and splits off context at +0x1794 as in C03. Both archived intervals contain 6036 zero bytes. An empty initial buffer therefore cannot explain the platform difference by itself. Runtime record contents remain unmeasured. [Buffer comparison](logs/xtensa/packed-record-buffer-comparison.tsv).

BC P5 direct-call graph check. Assigning decoded call8 sites to the nearest preceding recovered function entry, traversal from 0x2a184 reaches 70 distinct entries including the root. Handshake 0x2a2f4 reachable: True. Packed parser 0x32cbc reachable: False. Type-2 helper 0x35590 reachable: False. Parser identification uses the matched field extraction and call at 0x32dc9–0x32dd5. Branches, indirect calls and earlier initialization are outside this test.

P5 handshake exit semantics. At 0x2a32d the only loop condition is bit 1 clear in the newly read status word. No precondition checks for bit 1 initially low and no edge detection occurs. An already-high bit satisfies the first poll. After the poll, 0x2a333 reads 0x12f38. If bit 0 is set, 0x2a33d stores the word masked with 0xfffffffe, otherwise the helper returns without that store. This is separate from the handshake status address. Static control flow cannot establish a fresh hardware acknowledgement or the meaning of the cleanup word.

P5 second user of handshake word. At 0x2e110 the routine writes selector 0xfff00009 at 0x100b01c and input bit 6 at 0x100b020, then ORs bit 2 into 0x100b034. It repeats with selector 0xfff0000a and input bits 0–5, and returns without polling. The two stores preserve the values read for bits 0 and 1 in the software expression. Hardware write semantics remain unknown. This is separate from the bit-0 request at 0x2a324 and does not demonstrate a handshake reset.

Literal resolution confirms C03 and P5 bit-2 transfers use identical effective controller addresses and selectors. In both listings the sole direct call8 to the transfer helper follows a comparison with a saved halfword at offset 0x14. C03 therefore contains explicit code addressing the same control word used by the P5 handshake. This does not establish execution, hardware response, or presence of the separate bit-0 request and bit-1 poll. [Resolved operands](logs/xtensa/bit2-transfer-operands.tsv).

Matched both bit-2 OR/store sequences and resolved literal selectors 0xfff00009 and 0xfff0000a with base 0x0100ae00 in all five archived 4700S primary SMU listings and BC P5. One matching routine per listing. [Six-build entry points](logs/xtensa/bit2-transfer-six-builds.tsv). Static presence does not establish runtime invocation.

C03 0x29710 and P5 0x2e208 implement the same change-triggered transfer. An enable byte gates the caller. It applies the same floating-point input to two lookups, each comparing against up to two float thresholds, compares the results with cached halfwords, and skips both transfers if both match. After acquiring the lock it checks each cached value again. Only the first mismatch invokes the bit-2 transfer. This is evidence for a table-selected settings update. Input units, runtime thresholds and invocation during cold boot remain unresolved.

Archived lookup values in C03 and P5 are identical. Thresholds are approximately 0.8 and 1.2 in both tables. All three first-table outputs equal 101, so changing only the input cannot select a different bit-2 transfer value under the archived defaults. The separate second-table outputs are 219, 365 and 511. Runtime overrides are unverified. P5 directly calls the settings routine at 0x2b153 and 0x2b189, whereas the C03 instruction listing has no exact call8 to 0x29710. This leaves indirect and other transfers unresolved. [Decoded tables](logs/xtensa/bit2-archived-lookups.tsv).

Across the six primary SMU bodies, the bit-2 helper has one decoded direct call8 each. Using the enclosing entry as the settings routine, no 4700S listing contains a direct call8 to that entry; P5 has two. No aligned little-endian 32-bit word equal to its own settings entry was found in any of the six bodies. This also covers a simple absolute pointer table but leaves relative, relocated and computed targets open. [Cross-build references](logs/xtensa/bit2-settings-references.tsv).

P5 0x2b13c brackets a quantized setting update. Its first conditional call to 0x2e208 compares input < cached float. The central 0x2bf1c receives unsigned truncation of approximately (1.55-input)*160+0.00001. On its update path it caches the selected code and recomputes the float as 1.55 + code*(-0.00625000). The second conditional call compares the refreshed float < input. Both comparisons use strict ordered less-than. The conversion corresponds to a 6.25 mV step if the units are volts; this supports a voltage-setting interpretation, without identifying a physical rail or measuring voltage.

P5 settings update lower helper. At 0x2be40 the SMU adds a word at context+0x28 to the requested code and subtracts a second context word at +0x50, taking the low byte. It stages that byte at stack+2, then masks the constructed word and sets bit 0. Literal at 0x171a4 resolves to 0x01159e00. Store 0x2be6c goes to 0x0115a030; 0x2be72 reads 0x0115a000 repeatedly while bit 31 is set. This establishes a distinct command/status pair from 0x0100b034; the board rail and runtime values remain unverified.

Public SMUIO 11.0.0 header comparison. In the block labelled 0x5a000 the header exposes SVI plane-0 telemetry at dword offset 4 and MCM configuration at 0x24. It supplies no symbol there for dword 0 or 0xc, the relative offsets corresponding to the P5 status and command pair if this block layout applies. The nearby telemetry name alone cannot identify the rail. [AMD register header in Linux](https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/amd/include/asic_reg/smuio/smuio_11_0_0_offset.h).

Cross-build SMUIO command/status comparison. A local scan for a literal base 0x01159e00, a store at +0x230 followed by a load at +0x200 and a bit-31 branch found three sites in each of the six primary SMU listings. In C03 the branches at 0x2826a, 0x28291 and 0x282d0 return to their respective read loops while bit 31 is set. The third helper has a direct caller at 0x28390. This distinguishes the shared low-level command mechanism from the previously observed difference in direct settings-wrapper calls. Physical rail and live execution remain unknown. [Per-build sites](logs/xtensa/smuio-command-poll-sites.tsv).

C03/P5 command payload difference. Both compute input + context field at +0x28 minus another at +0x50. C03 supplies zero in a11 before call8 0x1c940 at 0x282af. The helper is signed MAX followed by return, so C03 floors the signed result at zero before extracting its low byte. P5 0x2be40 stores the low byte directly at 0x2be5a. For an adjusted value of -1 the staged bytes would be 0x00 and 0xff respectively. This is a static test case. Neither a negative live input nor an effect on GPU startup has been observed.

All five 4700S builds use the signed zero clamp before staging the SMUIO command byte. BC P5 stages the adjusted byte directly. Both adjustment fields are zero in all six archived images. For an ordinary nonnegative input code with those field values the staged byte agrees, so this static difference requires different runtime conditions to affect the command. [Resolved fields by build](logs/xtensa/smuio-adjustment-fields.tsv).

C03 and P5 settings enable routines call a bitmap reader with index 12. True sets a local enable byte; false returns zero without updating the byte. A separate clear routine writes zero. This controls the settings path; no evidence here links bit 12 to a CU fuse or establishes the runtime bitmap. [Resolved image fields](logs/xtensa/settings-feature12.tsv).

Index 12 callback distinction. The archived C03 enable pointer at slot 12 targets 0x296e0 and P5 targets 0x2e1d8; each returns 1 immediately. Their disable slots target 0x1d2c8 and 0x1db18, also return-1 stubs. The separate routines that read bitmap bit 12 and set the local settings flag (C03 0x296f8, P5 0x2e1f0) have neither direct call8 references in the respective listings nor aligned absolute pointer matches in the primary bodies. Thus a bitmap transition via these slots alone does not execute the local flag setter. Runtime paths outside these slots remain unresolved.

Secondary-image control. Scanned all nine extracted 256 KiB SMU bodies for the 43 contiguous bytes from BC P5 primary offsets [0x2a305,0x2a330), spanning command-word construction, bit-0 store and bit-1 poll. One hit in the BC primary, none in the BC secondary or either available 4700S secondary. This excludes an exact copy in those images only. [Scan results](logs/xtensa/exact-handshake-body-scan.tsv).

Secondary scan correction. Exhaustive word inspection reproduces the earlier payload findings: both archived 4700S type-0x12 bodies and the BC P5 counterpart contain only two copies of their version word and a final 0x11223344. Every intervening byte is zero. No executable routine exists there to disassemble. The earlier exact-pattern check understated what the complete contents establish. [Verified contents](logs/xtensa/secondary-body-content.tsv).

Updated the opening of FINAL_REPORT.md with the cross-build distinction between bit-2 transfers and the BC startup handshake, plus the exhaustive secondary-body check. Verified the three evidence links.

Added boot-keyed evidence table in GPU_INITIALIZATION.md to distinguish successful host-side reads from candidate GFXHUB reads and the separate, unobserved SMU handshake.

Ring evidence by machine. The line naming gfx_v10_0 in the December 6 13fd headless retry precedes the memory mapping failure; the retry and native-discovery captures contain no successful ring-test message. The archived November 25 bazzite journal assigns VM invalidation engines to graphics and compute rings at the same PCI bus address on the separate BC-250. Those lines establish queue setup there; they do not record a completed test submission on 13fd. [4700S retry](logs/physical-comparison-dec08/cyan2-headless-retry-kernel-2026-12-06.txt) · [BC-250 journal](logs/amdgpu-journal.txt).

Added the December 4 automatic probe to the boot-specific evidence table. Its zero memory-size and ENOENT fallback precede the later nonzero reservation. The December 6 bounded header probe deliberately returned EINVAL after reading 64 bytes, so that exit is not an independent parser result.

Discovery dump tail structure. The 9136 bytes following the known 1104-byte BC object split into three exact periodic regions at file offsets 0x450, 0x1000 and 0x2000, ending at 0x2800. Each region has shortest period 256 bytes. This establishes repetition, while the origin of the patterns remains unresolved. None of these bytes extends the declared discovery table. [Measured periods and hashes](logs/physical-comparison-dec08/discovery-tail-periods.tsv).

Raw-image provenance check. Scanned the 20 files of at least 8 MiB in extracted/images. The 1100-byte table control matched 12 images. None contained the full first 256-byte pattern from any of the three trailing regions at the captured alignment within the pattern (image search allowed every byte offset). This excludes a contiguous unmodified copy of the complete dump in this set. Tail provenance and compressed representations remain unresolved. [Offsets in decimal; -1 means absent](logs/physical-comparison-dec08/discovery-tail-image-scan.tsv).

Extracted-component search covered 243 files of at least 256 bytes across modules, psp-uncompressed and atom-embedded. No full 256-byte tail pattern occurred. The five 1100-byte table hits were the same BC P5 HARDWARE_IP_CONFIG object at offset 256 under five ABL extraction directories. Those directory names alone cannot attribute a copy operation to any ABL stage. This scan covers these selected extraction trees only. [Component counts](logs/physical-comparison-dec08/discovery-extracted-component-scan.tsv).

Searched every .bin in the 20 archived UEFIExtract dump trees for the four-byte discovery signature and checked candidate bounds, checksum and the IPDS subtable at its declared offset. All 12 BC-250 trees yielded validated positives. None of the six 4700S or two 4800S trees contained even the outer signature. Counts include nested extraction representations. A runtime-generated table, a split representation, or a different format remains possible. [Tree-level results](logs/physical-comparison-dec08/uefi-discovery-header-scan.tsv).

Independent inner-marker scan. Every .bin in the 20 UEFI dump trees was searched for raw IPDS bytes without requiring an outer discovery header. Zero raw hits in the six 4700S and two 4800S trees. Each of the 12 BC trees returned two occurrences with plausible version and in-bounds size, consistent with the earlier nested extraction positives. Dropping the outer-header requirement therefore yielded no candidate on the 4700S. [Inner-marker results](logs/physical-comparison-dec08/uefi-standalone-ipds.tsv).

Physical-board archive check. Scanned five 16 MiB stock/recovery files for the exact standard discovery magic and inner IPDS marker. Also scanned 3033 extracted .bin files in the stock backup tree, with 0 outer and 0 inner occurrences. Whole-image counts and hashes are preserved in [board backup scan](logs/physical-comparison-dec08/board-backup-discovery-signatures.tsv). This tests stored byte sequences only.

Recovery APCB control comparison now includes board-stock.bin. At the two placement offsets both stock and read1 have 01, whereas AFTER, NOW1 and NOW2 have 00. At size offset 0xab1462 the three successive values are 00, 01 and 02. This isolates an already-modified prewrite baseline and confirms persistence of the combined experiment at these sites. It cannot separate the effects of size and placement because both changed at once. [Four-offset matrix](logs/physical-comparison-dec08/recovery-apcb-four-byte-matrix.tsv).

Full APCB comparison at SPI offset 0xab1000. All five archives declare 1160 bytes and sum to zero modulo 256. AFTER, NOW1 and NOW2 have identical complete blocks, with exactly four changed bytes against read1. Stock vs read1 has three differences in this block (checksum and bytes 0xab1460/0xab1462). This rules out a bad additive checksum for this archived block, while leaving its effect on memory placement and actual boot causality unresolved. [Complete block hashes and offsets](logs/physical-comparison-dec08/recovery-apcb-block.tsv).

Installed-kernel alignment check. The preferred interval [0x1000000,0x58ec000) begins inside the EFI photo's boot-services-data interval [0x1000000,0x1020000). The first 2 MiB-aligned candidate in the largest available low row is 0x1200000, leaving 46 MiB contiguous there against a 72.9219 MiB initialization footprint. This quantifies two obstacles for a low-only loader using the photographed map. The actual live-USB kernel and GRUB allocation-time map remain unmeasured.

Recorded local live-media provenance search and the missing artifacts needed to test the USB kernel footprint.

Error-string cross-check. The archived Fedora 44 patch 0242 passes distinct diagnostics for kernel parameters, command line, kernel image and initrd. Its kernel-image allocation takes lh->init_size and supplies “can't allocate kernel”, exactly the first diagnostic in both live USB photos. In this source the following initrd diagnostic is downstream of the kernel load failure. The matching text identifies a candidate call site without identifying the stick’s GRUB build.

Indexed the startup, discovery-map and boot-recovery evidence separately near the top of README.md. All six local evidence links resolve.

The 13fe read-only device-info snapshot reports 0x3f in each of four shader arrays. Enumerating subsets of its twelve reported WGPs shows that two or four CUs necessarily leave some arrays empty; eight is the first requested count permitting all four arrays to contribute. Sixteen CUs can occupy three or four arrays on this measured subset. These are geometry constraints, not evidence that four arrays are required or that 13fd shares the topology. [Enumeration](logs/physical-comparison-dec08/bc250-reference-wgp-subsets.tsv).

Empty-array diagnostic ambiguity in the archived gfx_v10_0_get_cu_info. The whole-array skip is limited to GC 10.3.0/3/6/7; the forced 10.1.3 profile visits every configured array. If reads of both inactive-WGP fields return all ones, every implemented WGP is counted inactive and the per-array result is zero. This output is indistinguishable within this calculation from a responding array whose implemented pairs are all disabled. The physical 13fd preflight stopped before this function. Independent evidence that the indexed registers respond is therefore required before interpreting a zero array as harvested. [Driver implementation](sources/gfx_v10_0.c).

Source-mask ambiguity on a responding reference device. One measured BC array has five possible WGP positions and effective active mask 0x07 (CU bitmap 0x3f). Nine distinct pairs of five-bit CC and USER inactive fields produce exactly that observation under the driver OR rule. Even on this functioning GPU the exported topology alone cannot identify the origin of the disabled pairs. The model enumerates field values, not verified hardware configurations. [Possible pairs](logs/physical-comparison-dec08/bc250-effective-mask-ambiguity.tsv).

Community BC-250 patch and effective-mask interpretation. The two retained copies of bc250-40cu-amdgpu.patch share SHA-256 950add8c0c15c5694def339c87e6a5d1d65d7ae8a03002519a25ac23bdb575ed. The added block changes the CC mask and two power/dispatch-related masks. The downstream enumeration still combines CC and USER fields. Modes 1 and 4 log “restored” after replacing the CC and SPI words; the block never saves or restores the RLC word it writes before that branch. A probe log therefore cannot establish a full rollback, an original fuse state, or successful shader execution. [Patch branch](sources/bc250-40cu-unlock/patch/bc250-40cu-amdgpu.patch).

2026-12-14 — Checked both BC-250 benchmark baselines against the archived community report. Recorded the aggregate result and its limits in PERFORMANCE_ANALYSIS.md. No hardware commands run.

2026-12-14 — Read the community Vulkan verifier and per-WGP health harness. Documented a discrete-GPU false-positive path and an unchecked isolation assumption in COMPUTE_MINIMUM.md. Neither script was executed.

2026-12-14 — Cross-checked the driver signature warning versus the fatal error against the timestamped physical headless-retry trace. See LINUX_DRIVER_ANALYSIS.md.

2026-12-14 — Traced the detected-block log format to amdgpu_device_ip_block_add in the matching upstream source. The GFX log is not a hardware response.

2026-12-14 — Corrected the report overview to include the owner measurement and distinguish its modified C04 boot from later C03 register captures.

2026-12-14 — Compared resolved Setup form titles across six archived releases. Corrected the C03 graphics form ID relative to the later releases.

2026-12-14 — Independently checked Gemini’s C03/P5 module counts with full hashes and counted repeated GUIDs. See FIRMWARE_COMPARISON.md.

2026-12-14 — Parsed the GFX PEI TE section headers and located the BC-only $INV marker within .text. Recorded exact sizes in FIRMWARE_COMPARISON.md.

2026-12-14 — Measured the cross-module extent of the BC P5 $INV-containing region by actual byte equality. Three independent PEI modules duplicate a 70,446-byte stretch of GFX PEI.

2026-12-14 — Disassembled the BC GFX PEI $INV hit and corrected the earlier embedded-data interpretation. The signature is written to a caller buffer at runtime.

2026-12-14 — Traced the BC GFX PEI serializer through its wrapper to a stored wrapper address. No direct hardware consumer identified.

2026-12-14 — Resolved the $INV size helper and success terminator. The 57,732-byte builder requests 5,637 bytes of output capacity.

2026-12-14 — Checked all control transfers in the BC GFX PEI $INV builder, ruling out a status-poll handshake inside its success path.

2026-12-14 — Resolved the indirect call to the BC GFX PEI $INV wrapper through both descriptor levels and recovered its selector 0xfffffffe.

2026-12-14 — Checked the settings-dispatch PPI GUID across six 4700S updates with BC P5 as a positive control; retained the per-image inventory.

2026-12-14 — Compared the complete graphics PEI executable across all five extracted BC-250 variants and saved the module hashes.

2026-12-14 — Isolated the changed executable bodies in both modified BC-250 BIOS pairs. All changed modules belong to setup or its interface.

2026-12-14 — Direct comparison of extracted PSP directory files: 3.00 chipsetmenu: 22 common entries; 22 equal; changed []; missing/added [] | 5.00 clv: 22 common entries; 21 equal; changed ['APCB~0x60']; missing/added []

2026-12-14 — Parsed stock P5 and CLV APCB group and type boundaries. The expanded CBSG records account for the entire 1812-byte increase in declared length.

2026-12-14 — Compared stock CBSG values before interpreting CLV additions. Two bytes distinguish the 4700S group from BC P5, both within record 0x000d.

2026-12-14 — Cross-checked the 512 MiB high-placement 4700S experiment note and working BC kernel excerpt against the stored P5 UMA request.

2026-12-14 — Verified RADV device identity, per-allocation limit and heap budget in the archived BC-250 Vulkan report.

2026-12-14 — Checked full-address literals and a plausible dword-offset collision in the archived GC header; no Linux register name verified for the PMFW handshake.

2026-12-14 — Checked both sides of the BC P5 handshake store. The code accepts an already-set acknowledgment bit; no transition or timeout is required by the instruction sequence.

2026-12-14 — Verified the execution order of the BC P5 handshake, timestamp update, credits and state marker against the caller listing.

2026-12-14 — Resolved the indirect read supplying the BC P5 credit fields against literal words from the extracted primary SMU body.

2026-12-14 — Checked exact entry-address literals and direct target references for the credit-input helper in all six primary bodies.

2026-12-14 — Verified the P5 serialized state byte directly and the early return path that bypasses the handshake on state 2.

### BC boot journal and first-entry state
Checked the archived 145-line logs/amdgpu-journal.txt against the Robin3/Robin5 version comparison in SMU_PSP_ANALYSIS.md. Lines 33–34 identify runtime SMU 88.6.0 and successful driver initialization. Lines 107–115 record graphics and compute ring setup, and line 121 records completed driver initialization. The capture starts at the Linux command line and contains no observation of the restore state byte or handshake when board power first came up. Use it as a working Robin3 driver reference only. The first-entry question requires earlier evidence.

Board-derived 046E state trace. The state-setter comparison now includes all four exact direct call8 sites to 0x27dcc in the board listing. At 0x27f1d the restore path reads the same context byte the setter updates. Equality with 2 returns at 0x27f29 before the command-9 submission at 0x27fc1. Thus even a restore invocation on this firmware does not by itself prove command 9 ran. There is no first-entry capture in this comparison.

Measurement provenance correction. The available same-boot summary enumerates four observed BAR5 changes at 0x5a320/32c/330/334. It does not report a live measurement of SMU-local 0x01d80814 or 0x01d80818. Both the bit-1 request and its possible status response therefore remain unverified on that run. The two original capture filenames were absent from the local ai-projects tree and an SSH attempt to the archived-drive host timed out before authentication. This bounds the claim to the visible summary; no new board measurements were made.

Decoded all three branches of P5 selector 25's byte encoder and checked both threshold literals in the primary image. The selected table numerator is also zero on disk. A runtime value or a trace of its producer is needed before interpreting a physical setting.

Located an explicit BC P5 call with index 7 that calculates the selector-25 numerator. Checked the conversion literal and record multiplier against the archived body and compared the last three writer instructions across six disassemblies. See SMU_PSP_ANALYSIS.md.

Confirmed the explicit index-7 update call in all five 4700S primary SMU listings. The caller preserves the argument through the two intervening instructions. The BC-specific selector-25 restore call remains the downstream difference in the direct call comparison.

Linked the board-derived 046E index-7 writer to its restore caller and compared the first instructions after return with P5. The 4700S branches under study reach the state-2 setter immediately after the shared helper returns; P5 proceeds to selector 25 and the handshake.

Resolved P5 entry-7 packed input back to the first of two hardware reads by matching the literal-derived destination to the updater's input address. Archived descriptor yields 0x0115f834. No live access performed.

Resolved record-7 source addresses independently from each of the five 4700S firmware bodies. The descriptor moves between builds but both target addresses match P5 throughout. See REGISTER_MAP.md.

Disambiguated the selector-25 hardware-derived field from the later P5 record index by resolving both destinations. The fields are adjacent but distinct, ruling out a direct assignment of that index by the shared refresh loop.

Compared a full stride of archived bytes starting at the selector-25 record-index field in all six primary bodies. No byte differs. This rules out a missing default index in that location as an explanation for the 4700S restore-path difference.

Verified the selector-25 argument setup immediately before the handshake in the public BC firmware matching the journal version. Its local operand address is 0x10864, 24 bytes below P5's 0x1087c.

Verified a separate eight-record refresh loop on both P5 and board 046E. It reaches record 7 and does not branch on the second sampled value. A populated record 7 would be ambiguous evidence of graphics restore.

Resolved two candidate restore markers in board 046E. Both exits use the same mask; only the intermediate call site distinguishes the long route. The inner helper call is conditional, limiting inference from missing records.

Searched C03 and board-derived 046E firmware for direct pointers to the restore statistics. Both have a context-base pointer and neither contains aligned pointers to the individual fields. No live telemetry access inferred.

Classified all four direct loads of the 046E context-base literal. Identified separate timing fields for the transition ending in state 0, adjacent to the restore statistics. No direct reply path was identified among these four sites.

Verified the 046E subtraction and unsigned maximum helpers and documented rollover and non-atomic sampling in EXPERIMENT_PLAN.md for interpreting archived captures.

Rechecked archive access. SSH to <TAILSCALE_IP>:22 timed out before authentication and lsblk showed only the BC system NVMe and zram. Updated FINAL_REPORT.md with the cross-build distinction between the C03 experiment and 046E restore trace.

Matched the combined C03 test to the C03 build's exact restore-to-record-refresh and state-setter calls. Confirmed the version difference no longer prevents this static comparison. The runtime branch remains unknown.

Recovered archive access through SSH ProxyCommand=tailscale nc. Read combined-c03-gate-run.jsonl directly on the mounted Toshiba drive. Verified the four preparation changes occur before the gate opens and the same log reports C03 version. No hardware operation repeated.

Preserved the 1529-byte combined C03 JSONL under logs/ssd-evidence and independently verified SHA-256 on the Toshiba and local copies: 08e9e188c85afb7e91d3ae99624d0cdc9fb137cedd821a39f210c18a23ad82eb. All four C03 disassembled bit operations reproduce the recorded prepared values from baseline.

Read-only archive search for the forward control/status pair. Searched 864 files under the Toshiba project's logs/live-bios tree with extensions md, txt, json, jsonl, csv, tsv or log. Case-insensitive searches for 1d80814 and 1d80818 and their decimal representations 30935060 and 30935064 returned one line, bc250-startup-host-smn-crosswalk.md:12. That row describes a BC firmware instruction range and a bit set. No match recorded a 4700S hardware read. This search excludes binary captures, alternate address spaces, split base/offset formatting and other directories.

Read-only Toshiba archive follow-up. Inventory of the 60 remaining files in logs/live-bios includes 16 .bin files: 12 PCI configuration captures, two CRAT files, one reference VFCT and one BC graphics configuration capture by filename. Neither control/status address occurs as a packed little-endian 32-bit literal in the 60 files. Two .trace files have Linux tracer headers and report 2562 and 5123 entries (c03-stock-discovery-rreg.trace and c03-stock-discovery-selectors.trace). These are host traces; the packed-byte check does not exclude text-form register indices, access through a selector window, or addressless values.

Decoded original Linux traces now preserved in logs/ssd-evidence. All 5123 events in c03-stock-discovery-selectors.trace parse as 13fd AMDGPU register events. The 2560 writes to selector register zero exactly enumerate 0x8fff0000 through 0x8fff27fc inclusive by four; all 2560 data-port reads (register 1) return 0xffffffff. Other events are one high-selector zero write to register 6 and initial reads at dword indices 0x16061 and 0xde3. The independent 2562-event read-only trace lacks selector writes entirely. The captured selector sequence therefore supplies no explicit reads of the two SMU-local restore addresses. No hardware commands were issued.

Matched the entire stock C03 selector span to the driver's VRAM addressing arithmetic. Distinguished it from the previously reconstructed 64-byte probe and recorded the actual 10 KiB coverage in LINUX_DRIVER_ANALYSIS.md.

Cross-checked both initial C03 trace reads against discovery source control flow. All ones satisfies the ready-bit poll and 0x100 selects VRAM. A signature failure then exits without retrying system memory.

Preserved c03-post-preparation-driver-probe.txt from the Toshiba archive. Its kernel record at uptime 1876.214141 explicitly reports an invalid IP discovery binary signature, followed by -22 and unbound status. This confirms the failure occurred on an archived post-preparation probe independently of source reconstruction. Its uptime differs from the selector trace at 41736 seconds, so the two are separate probe events.

Resolved the invalid discovery signature message to the driver's four-byte header check. Distinguished this observed format error from PSP authentication and from the actual header contents on a different trace.

Preserved the three boot-ID-tagged 512 MiB journal excerpts under logs/ssd-evidence. Checked the matching host interval against the differing probe outcomes and documented the address-space limitation.

Preserved the original 512 MiB experiment report and postboot memory-map snapshot. Its boot ID matches the 4700S in matched-512m-board-journals.txt. The snapshot reports MemTotal 15553944 kB and the report's before/after comparison records 258040 kB less than baseline. These two files establish the CPU-visible effect but contain no direct RCC_CONFIG_MEMSIZE reading for that boot. The 0x100 reading from the separate C03 trace must not be assigned to this experiment.

Queried the original kernel journal by 512 MiB boot ID 1c269fd4f503403cba74583804189f33 on the read-only Toshiba mount. At uptime 17.573516 the register MMIO base was 0xfd400000; at 17.573736 the reported register MMIO size was 524288 bytes, and at 17.573941 the discovery signature check failed. The 512 KiB MMIO size describes the register aperture, distinct from the host's 512 MiB memory reservation. The filtered boot journal contained no explicit RCC_CONFIG_MEMSIZE reading. The prior topology line explicitly says CPU node.

Checked the source of the 512 MiB boot's MMIO messages. The PCI resource is mapped before logging, and the message itself contains no target readback. This narrows the observed driver boundary to after host resource mapping and before valid IP discovery.

Checked the order of the forced-profile memory messages against amdgpu_bo_init. Its recorded aperture error precedes TTM initialization on the matching upstream path. The earlier GART size cannot serve as evidence of a working compute buffer.

Verified the forced-profile GART range against the upstream best-fit placement routine. Its print describes software address allocation, without a successful hardware translation or validation of the framebuffer base.

Verified the meaning of “256M used” in the forced-profile journal against the v6.19.10 print arguments. It is the driver's configured usable capacity, not a workload measurement.

Recovered three prior agent driver patches from the SSD. Matched the exact missing-ATOM warning to 0003 and verified that the 0004 memory-size guard cannot catch a valid-size/invalid-base combination.

Audited the original 0002 profile predicate. All seven version checks consume the supplied discovery profile. Distinguished the resulting PSP driver selection from independent hardware detection in the forced-profile journal.

Matched the exact December 6 headless retry module by hash to the contemporaneous runner, archived .ko, manifest and result report. Independently rehashed runner output and preserved kernel journal. No module loaded.

Preserved and hashed the exact preflight module, disassembled both gfxhub_v2_0 framebuffer getters offline, and saved disassembly/cyan2-preflight-fb-getters.txt. Fixed indices and returned address arithmetic match the prior source reconstruction.

Verified the runner-pinned headless discovery fixture by hash and parsed its exact GC entry. Both candidate framebuffer offsets now trace to the specific archived test binary and input file.

Retrieved the archived BC reference discovery file and compared all 1104 bytes with the hash-matched headless test fixture. The sole payload difference sets the DMU harvest field; the other two changed bytes are checksums. No graphics-core table edits distinguish the files.

Corrected the interpretation of the donor fixture's only payload edit. Upstream's per-IP harvest parser is gated by PCI ID for IPDS v2 and GC 10.1.3, excluding 13fd. The binary edit is real; its causal role in suppressing display is unproven.

Verified dc=0 in the hash-matched December 6 runner and cross-checked the loaded module's display support predicate. Headless software selection already had an independent control.

Resolved the framebuffer getter call relocations and checked the ordinary read helper's skip value and BAR bounds. Software skipping hardware returns zero on that path, inconsistent with the observed address arithmetic.

Checked controller-local candidate framebuffer literals in six bodies and followed a P5 hit into save/restore. Both inspected accesses add 0x31c. Avoid treating this base-pointer collision as a direct framebuffer-location access.

Extended the framebuffer-address search to legal direct word displacements and traced the only candidate base on board 046E. It is used by a nearby register sequence but never with the displacement needed for the framebuffer candidate.

Identified a BC P5 base-plus-displacement match for candidate 0x0110a5ac in paired context save/restore. Checked the five 4700S listings for direct users of the same base literal; only the common four-offset routine appeared.

Traced the P5 literal beyond its first use and found paired reads and writes at zero and four. All three candidate framebuffer addresses now have BC controller-side save/restore evidence.

Verified all four Robin3 framebuffer base literal loads against the extracted firmware, closing the relocated-literal ambiguity left by the instruction-span comparison. See REGISTER_MAP.md.

Counted all 2,562 amdgpu_device_rreg events in logs/ssd-evidence/c03-stock-discovery-rreg.trace by exact dword index. Index 1 accounts for 2,560 reads, and 0x16061 and 0xde3 each appear once. Direct indices 0x296b, 0x2980 and 0x2981 have zero events. The stock discovery capture cannot supply direct framebuffer readbacks; indirect transactions and the separate donor-discovery trial have different evidentiary scope.

Parsed the ordered 5,123-event selector trace from the SSD. After two initial reads every index-0 write advances from 0x8fff0000 to 0x8fff27fc in steps of four, with a single index-6 zero write after the first selection. Every corresponding index-1 read returns all ones. This accounts for every recorded indirect transaction in this capture as a single 10 KiB discovery-window read. No selector targeted the numerical candidate framebuffer addresses. Whether an undocumented alias exists remains unknown.

Cross-linked the UMA-size inference to prior physical access evidence. The SSD agent's status report (logs/physical-comparison-dec08/ssd-status-before-combined-c03-test.md, line 235) already documents a CPU-side 10 KiB sample at exactly 0x46fff0000, with 38 FF bytes, and later BAR0 data all FF on that same boot. The December 6 512 MiB report identifies a different boot ID and supplies no corresponding direct sample. Repeating the original CPU address scan would duplicate prior work. Same-boot timing and effective GPU-to-CPU mapping remain distinct uncertainties.

Traced the donor-run PSP reset message to the upstream pre-call print and found the load-type early return. The journal supplies no PSP acknowledgement through this message. Details in SMU_PSP_ANALYSIS.md.

Verified a null mode-1 reset callback through the archived Cyan2 module setter relocation and dispatcher disassembly. See SMU_PSP_ANALYSIS.md.

Verified the null reset slot directly at its ELF file offset. Reconciled readelf and objdump address conventions in SMU_PSP_ANALYSIS.md.

Identified all five populated Cyan2 PSP callbacks by ELF relocation and symbol. All implement PSP command queue management.

Traced the normal Linux PSP queue creation path past the documented GMC failure and recorded the ordering in GPU_INITIALIZATION.md.

Verified in the archived module that the reported aperture failure exits before GPU VM manager initialization despite the earlier printed VM geometry.

Reconciled the owner meter note with the C03 combined trial and corrected the scope of the framebuffer readback finding. Two of three candidate offsets were directly sampled in that trial.

Checked both upstream GFXHUB v2.1 references to FB_LOCATION_TOP. The printed endpoint and separately measured SMN upper bound cannot replace a direct graphics-side TOP read.

Deduplicated all 12 BC option ROMs and checked the three relevant command tables against the physical reference and kernel range.

Mapped the BC physical ROM differences across all 38 indexed ATOM commands and 16 populated data slots. All 23 non-header differences reside in four data tables.

Verified that the BC live ROM clears data-slot 15 header while retaining its pointer. Both copies have a zero-filled payload throughout the packaged extent.

Identified the four modified ATOM tables and decoded the BC posted flag and memory-module ID changes against the version-matched structure layout.

Decoded BC integrated-system v1.11 memory channel and clock fields. The live table reports 16 channels and retains the template GPU capability word.

Reproduced the working BC driver’s 1024-bit UNKNOWN report from live ATOM metadata and the upstream APU width calculation.

Corrected the kit-versus-package capacity wording in PERFORMANCE.md and quantified the fourfold bandwidth overestimate produced by using the BC driver width.

Enumerated shader-engine coverage and equal splits for candidate partial configurations from the BC hardware bitmap. Distinguished engine coverage from array coverage.

Traced the GC 10.1.3 CU enumeration loop and its caller. No per-array, per-engine or total minimum is enforced in that count.

Traced Mesa engine counting and rounded per-array estimates for sparse GFX10 topologies. An eight-CU aggregate can conceal empty arrays in the derived minimum.

Verified RADV publishes the rounded per-array estimate and the aggregate CU count through different Vulkan properties. Multiplication would undercount sparse configurations.

Verified RADV exposes both PCI coordinates and render-node identity and added a device-specific shader acceptance criterion to EXPERIMENT_PLAN.md.

Verified the default CPU/GPU comparison tolerance (23 ULP), exact integer requirement, buffer clearing and unbounded fence wait in the community verifier.

Counted 20 BAR5 samples under PCI command 3 and distinguished working CPU-side memory decode from device-initiated memory access.

Mapped all archived donor module pci_set_master relocations. The selected Navi10 IH bus-master call is downstream of the observed GMC failure.

Checked the GC version gate on translation-cache harvesting. The 10.1.3 donor profile does not select the 10.3.1/10.3.3 mask path.

Compared PS5 GMC patch hunks with 4700S probe ordering. The GFX1013 process-translation fallback acts downstream of the recorded aperture failure.

Verified scope of the PS5 64 KiB platform BIOS lookup and inventoried the pinned firmware tree. No corresponding option ROM is included there.

Decoded both BC VFCT entry headers, including the empty trailing record. Matched their PCI fields against the Linux BIOS selection predicate.

Verified both inner BC ROM identifiers against the VFCT record and distinguished the ATOM format check from hardware compatibility.

Scanned seven 4700S images and 7,743 extracted bodies for AMD PCIR identities with a successful 13fe reference control. No explicit AMD PCIR identity found.

Checked both 4800S firmware scopes for AMD PCI records and pointer-linked ATOM ROM headers with a Robin5 positive control.

Compared the two 4800S executable sets by content. Both contain the same 229 distinct PE32/TE payload hashes.

Verified byte identity of all 15 nonempty PSP-directory extraction outputs across the two 4800S captures, including SMU, UMC and APCB.

Located both exported 4800S soft-fuse records inside the raw PSP directories. Corrected their interpretation as directory metadata rather than a separate payload.

Verified the soft-fuse entry difference directly in 12 raw firmware images. Its absence fails to distinguish working BC graphics from the 4700S.

Reconciled the 19-versus-18 PSP record counts by type and checked all three BC-specific payloads across Robin1/3/5.

Reconciled the three BC type-0x20 source and capture artifacts with the actual prior 4700S donor fixture, including alignment padding.

Compared BC and 4800S type-0x24 bodies against the known BC handshake literals and checked 0x20/0x45 directory membership.

Verified byte-identical type-0x4f memory-controller firmware across six 4700S releases, board stock, and three BC releases using individual raw directory pointers.

Extended the three-word secondary SMU finding to all ten raw BIOS images, including the board-specific version and Robin1/3.

Compared all 50 ABL objects at wrapper and decompressed-stream levels. Board stock shares ABL0 with Robin1/3, and C0A shares ABL0 with Robin5.

Established exact public disassembly equivalents for the board backup: C06–C08 match every ABL stage; C03 differs at ABL4.

Compared the decompressed C03 and board-stock ABL4 bodies directly (87,968 and 87,984 bytes). Both contain the same framebuffer base and top log strings at decimal offsets 31800 and 31824 and the ChangeGfxMode response string at 71388. Of 7,168 aligned little-endian words in the first 0x7000 bytes, 6,370 match; 752 of the 798 differences are additions of 4 or 0x40000 from C03 to stock. The pattern warrants relocation-aware instruction comparison before interpreting individual differences. Matching messages do not prove execution. The archived physical framebuffer baseline already accounts for the observed reservation through later GFX PEI code.

Decoded Thumb BL encodings at halfword offsets below 0x7000 in decompressed C03 and stock ABL4. All 754 same-offset candidate calls with changed in-body destinations move forward eight bytes in stock. At 753 destinations the first 16 bytes match exactly. This supports code movement as the explanation for these call-site differences. The scan does not establish reachability or equality of whole functions. Caller and destination offsets are in logs/abl/c03-stock-abl4-thumb-call-comparison.tsv.
At the sole 16-byte mismatch (caller 0x2130), the nested BL moves with the routine and its displacement decreases eight bytes, preserving its absolute destination. The routine also loads a changed literal (0x6b890 to 0x6b8a0) beyond its return instruction. The literal's purpose is unresolved.

Resolved the exceptional ABL4 pointer using the early-generation code base 0x56100 and Capstone Thumb disassembly. C03 body length is 0x157a0 and board stock length is 0x157b0. In both, the literal equals code base + body length - 0x10. The final 16 bytes are identical: four Thumb-tagged addresses 0x58559, 0x58401, 0x58405, 0x58409. Each routine calls 0x5e774, stores the table pointer in its caller-provided structure and clears the following word. Thus the literal tracks the same table as it moves. The roles of its four entries are unassigned.

Decoded all four entries of the relocated ABL4 table in C03 and stock. In table order they read a byte, return zero, immediately return, and process a buffer one byte at a time. On one path the last callback emits 0x0d before 0x0a and calls a helper that references 0x3fd. This is characteristic of text output. The transport and live execution remain unverified. Listings for both images: disassembly/abl-full-relocated/c03-stock-abl4-output-callbacks.txt.

Compared ABL4 graphics-mode response text in C03, stock and BC P5. In each, a literal points to the preceding SwitchToStartupDfPstate format string (literal body offsets 0x8cd4, 0x8cdc, 0x960c respectively). ChangeGfxMode text starts 0x4c bytes later. No full absolute pointer to its start or forward Thumb ADR immediate targeting it was found. Derived pointers remain possible; this ABL4 string alone cannot place a request on the executed path. The earlier confirmed conditional message 0x0b trace belongs to ABL1.

Traced the ABL4 SwitchToStartupDfPstate literal into its caller on C03, stock and BC P5. All three load the string pointer into r2, leave r2 unchanged through the logging call, and immediately return. This particular caller does not derive the adjacent ChangeGfxMode string by adding 0x4c. See disassembly/abl-full-relocated/abl4-startup-df-log-call.txt. Other callers and the separate ABL1 request remain distinct questions.
Extended the direct Thumb SVC 0x28 census to ten complete ABL4 images. Every direct site sets message 7 or 0xd. Matrix in logs/abl/abl4-pspsmc-memory-requests.md.
Scanned the complete decompressed ABL2 and ABL3 bodies of six 4700S releases, three BC releases and board stock. None of the 20 stage bodies contains the aligned Thumb SVC 0x28 encoding. This excludes a direct Thumb instruction of that form in those bodies while leaving indirect services and other instruction modes unresolved. Per-image sizes and results in logs/abl/abl2-3-svc28-census.tsv.
Tested all four ABL service message numbers as a group against six SMU queue maps. Multiple BC queue matches defeat numeric identification of the PSP transport; details in logs/abl/svc28-smu-message.md.
Decoded the two BC slot 0xb candidates. Only queue 4 has the binary argument gate, and zero cannot select its 0x2a184 branch. ABL1-to-queue routing remains unknown.
Verified the BC two-mode slot against raw bytes. All five sampled 4700S SMUs retain gate 6 and have a null handler for raw table 5 message 0xb, while neighboring entries remain populated.
Cross-checked the BC binary selector against the archived Robin5 community map and traced the separately exposed Q3:0x1a/0x1b routines it selects. No semantic name for Q4:0xb in that map.
Compared the Q3:1a/1b and Q4:14 wrappers across all six SMU disassemblies. The board backup lacks both Q3 entries but retains Q4:14. Its routine at 0x27dd8 and BC 0x2a044 share the entry read at offset 0x3f0, call 0x2268, immediate state 3 and subsequent masked read at offset 0x208. This identifies a surviving related path without equating its full hardware effects. See logs/xtensa/alternate-gfx-command-wrappers.tsv.
Corrected zero-mode indirect reachability. BC Q4:14 can conditionally call 0x2a184 at its tail. Board-stock returns at the corresponding point. See logs/xtensa/q4-14-board-vs-bc.txt.
Identified BC function 0x1fc50 as a scoped writer of bits 0/1 of the tail flag at local 0x12f2d, independently of the Q4 selector. No boot-time execution inferred.
Resolved the BC indirect callback via the raw 0x17530 → 0x15220 → 0x1fc50 pointer chain and decoded its preceding event and readiness checks. See logs/abl/svc28-smu-message.md.

## Event callback comparison

The first callback after the readiness poll is an immediate return in all five sampled 4700S SMUs, including C03 and board stock. Each target begins with bytes 36 41 00 1d f0 (entry a1, 0x20 then retw.n). BC P5 instead dispatches to 0x1fc50, which sets two flag bits and calls 0x2a184. Among eight slots, only slot zero changes immediate-return classification. Slots 2, 3, 6 and 7 return immediately throughout. The dispatcher survives on the 4700S, but this callback cannot initiate the BC sequence as archived. Runtime pointer replacement, event origin and physical CU condition remain unresolved. [Resolved tables](logs/xtensa/event-ready-callbacks.tsv)

## Four event tables

Compared 32 callback positions per SMU in [the four-table matrix](logs/xtensa/event-four-tables.tsv). A minus denotes exact bytes 36 41 00 1d f0 at entry, a plus denotes any other prefix. Only slot zero of the two middle tables changes classification between P5 and every sampled 4700S build. P5 callback 0x1fc50 calls 0x2a184 and later calls 0x1fea0 with seven and the address 0x151b0. The next table's callback 0x1fc7c passes the same address and count to 0x1ff40. Both corresponding 4700S entries immediately return. In Robin1 and Robin3 (same SMU payload), the two table bases 0x15220 and 0x15240 point to 0x1fa70 and 0x1fa9c with direct calls to 0x29e44 and 0x1fd60. These paired differences reduce the likelihood of an isolated missing pointer. Matching prefixes elsewhere do not establish equal behavior.

## Shared seven-record data

BC P5 functions 0x1fea0 and 0x1ff40 traverse three-byte records. The first consumes flag bits in byte 2, calling 0x1c1dc with argument 1 when bit 0 is set. The second polls for zero and calls that helper with 0 for bit 0. Every record has bit 0 set. The exact sequence 0b0003 0c0003 290003 280001 100001 0f0003 230003 occurs once in each of the six SMU bodies. BC places it at 0x151b0 with one absolute pointer at 0x1751c loaded by both callbacks. Board stock, C03, C06, C07 and C0A retain it at 0x152c0 with no exact little-endian 32-bit pointer to its beginning in the body. Computed references remain possible. This narrows the difference to how the firmware uses shared data. These records have no established CU-mask interpretation.

## Second event path using six records

An exhaustive 21-byte window comparison found only one permutation of the seven distinct records in each image, the original order. A separate six-record list omits 0x0f and orders the identifiers 23 10 0b 0c 29 28 (hex). In P5 the call after event dispatch at 0x1f6d0 reaches 0x1fcac. Event bit 4 selects paired processing of this list across a register pulse. This is separate from slot zero in the callback arrays. All five 4700S builds retain the direct call but its target immediately returns. The board's slot one callbacks still call the two record helpers with count one. The evidence supports selective omission of multi-record processing on these paths. It does not identify the event's physical source. [Per-build call targets](logs/xtensa/event-six-record-path.tsv)

## Reachability of the second six-record caller

The P5 routine 0x2021c processes the six records only when the argument helper yields 2. Although its response pattern resembles a command, the archived P5 body has no exact 32-bit pointer to 0x2021c, no matching decoded branch or call, and no raw Xtensa direct call encoding targeting it. Its invocation is unresolved. The raw scan recovered the known calls to 0x1fea0 and 0x1ff40. An apparent additional call to 0x200f8 at 0x2b8db overlaps the instruction at 0x2b8d9 and is excluded. The direct call at 0x1c580 to 0x2a184 is instruction-aligned and follows a test of the state byte against 2. This supplies a separate path to investigate independently of 0x2021c.

## Surviving state-guarded route

All five 4700S builds retain a counterpart of P5's call at 0x1c580. Board stock branches around 0x1c440 when the state byte equals 2. Otherwise its target 0x27efc rechecks that byte and can pass 1 then 2 to 0x27dcc. C03's corresponding target is 0x27e2c, the same routine reached by the earlier Q3 command 0x1b experiment. The immediate loads for those two transitions are 0xaa bytes apart in all five 4700S listings and 0xf1 apart in P5. P5 calls 0x2a2f4 before the second transition. Stock proceeds to its second transition without that handshake. Thus the empty event callbacks coexist with an internal path to the shortened routine. State 2 alone cannot establish GPU readiness. [Call sites](logs/xtensa/state-guarded-calls.tsv)

## Event 7 registration

Board call 0x1b036 reaches 0x1b430, passing table 0x15000 to 0x35488. The iterator consumes eight-byte records until ID 0xff. At 0x354b4 it registers the function pointer by ID (store 0x354c4). Record 0x15038 has ID 7 and target 0xe8c in all six images. On board stock this wrapper passes the literal at 0xb80 (0x1c2d0) to dispatch helper 0x26b4, leading conditionally to 0x27efc. This places the shortened routine behind a registered event. Registration does not prove event delivery or identify a PSP mailbox. [Raw records](logs/xtensa/event7-registration.tsv)

## Event 7 delivery

All six archived listings have identical 33 decoded instructions in the dispatcher at 0x1e18 through 0x1e6f. While SMU-local 0x032003c0 reads zero, the loop uses the value at 0x032003c4 as the callback index. On board stock, index 7 selects 0xab20 + 7×4 = 0xab3c, matching the registration store. The bitmap at 0xad30 chooses whether helper 0x1cf8 runs before or after the indirect call at 0x1e57. Both branches invoke the callback. Separately, board registration requests bit 7 via 0x1d18. At 0x1c78 the output to 0x03200300 is the intersection of 0xaaf0 and 0xab00. Thus registration alone does not establish effective enablement. These addresses are firmware-local static deductions. No event arrival, source or live mask was measured. [Per-build addresses](logs/xtensa/event7-delivery.tsv)

## Secondary mask for event 7

The reset routine at 0x1cb8 sets bit 7 in the secondary mask. The two decoded direct calls to the bit-clear helper 0x1d74, at 0x1494 and 0x14ed, each immediately load argument zero, so both leave bit 7 intact. These sites agree in all six builds. The decoded immediate display width does not affect that low-byte conclusion. The reset call at 0x225d is conditional. Other mask sources and runtime delivery are unresolved. [Compared bytes and call sites](logs/xtensa/event7-mask.tsv)

## Secondary mask and queue occupancy

All six stored images start with four zero request words and four all-ones secondary mask words. In each image the address loaded through 0xd18 equals mask base + 0x230, the flag set by 0x1d74. The byte at literal(0xd1c) + 0x28 equals literal(0xd28) + 0xbc, the queue occupancy incremented at 0x2760–0x2765. Board code at 0x224b–0x225d resets the secondary mask when the flag is nonzero and occupancy is at most 14. This is consistent with temporary queue backpressure. Event 7's wrapper supplies 1 in a14 at 0xe98, bypassing the occupancy-above-14 rejection at 0x26c9. The 20-entry check remains separate. These stored defaults and code paths provide no evidence for a 4700S-specific event 7 block. Runtime delivery is unmeasured. [Image values](logs/xtensa/event7-initial-masks.tsv)

## Event 7 callback entry condition

All six callbacks first test bit 3 at SMU-local 0x032000e8. Board stock uses the set branch to call 0x2268 and the clear branch to try 0x22ec with up to three additional attempts after a busy result. Both paths return to the common block at 0x1c2ee assuming helper completion. A retry count reaching three can skip 0x1c390–0x1c3c6, but rejoins at 0x1c3c9 ahead of the state check at 0x1c431. Thus neither bit value directly excludes the shortened startup call. The optional poll at 0x1c316 could still stall execution. No hardware status was sampled. [Decoded entry addresses](logs/xtensa/event7-entry-bit.tsv)
Event 7 optional poll of local 0x0115a000 bit 31 is shared across six builds. All stored gate bytes are zero, which skips the poll if unchanged at runtime. See logs/xtensa/event7-poll.tsv.
Event 7 poll flag access check found seven candidate reads per build and no direct stores in six listings. Tracked literal base plus immediate offsets within straight-line code, clearing on control transfers. Computed addresses, aliases, bulk initialization and external writes remain unresolved. Results in logs/xtensa/event7-poll-access.tsv.

Event 7 uses the same SMU-local status bit (0x0115a000 bit 31) as the previously traced settings helpers, but the preceding store is to 0x0115a060 instead of 0x0115a030. All six listings contain nine direct call sites between the branch and the common continuation. This is a shared polling mechanism distinct from the BC graphics acknowledgment at 0x0100b034. The saved sources do not establish an official status-field name or rail assignment. [Call sites](logs/xtensa/event7-poll-followup.tsv)

## Event 7 follow-up calls

Compared nine direct targets after the optional status poll across six listings, counting decoded instructions to the next entry. All six give 17, 12, 22, 10, 19, 20, 102, 25 and 49 instructions respectively. After normalizing branch destinations to local offsets and ignoring direct call8 destinations, all 70 recorded differences involve literal loads. No additional immediate-return replacement was found here. Nested calls and data contents could still differ. [Spans](logs/xtensa/event7-helper-spans.tsv) and [resolved literal differences](logs/xtensa/event7-helper-deltas.tsv).

## Event 7 nested calls and stored data

The nine spans contain 15 direct call8 sites per image, including repeats. Each corresponding target span has the same instruction count across all six builds. At all 70 differing literal loads, 16 bytes starting at the referenced address match the BC image, including repeated and zero-filled windows. The first nested helper reads a word at offset 0x6c, beyond that window. Its stored value is zero across all six builds. These checks cover static data and direct targets only. [Nested targets](logs/xtensa/event7-nested.tsv) and [data windows](logs/xtensa/event7-windows.tsv).

## Deeper event 7 calls

Following decoded call8 edges from the 15 nested sites yielded 74 distinct entry addresses in each image. None matched its own state-guarded startup target or loaded the exact 0x0100b034 literal via l32r. This is a linear scan to the next entry with an 8192-byte cap per target. Even BC reaches its known startup target separately from this subtree. Seven indirect sites remain per image. Board stock uses a nullable callback at context +0x14, four indexed calls with displacement 0x1fc, and two indexed calls with displacement 0x74. Those last six use changing base registers and cannot be treated as just two fixed pointers. [Direct targets and indirect sites](logs/xtensa/event7-direct-closure.tsv)

## Indexed callback initialization

Two indirect sites at board 0x283e4 and 0x28439 use the array at context +0x74. The stored image contains zeros there. Code at 0x281ff–0x28205 populates three pointers in one branch, and 0x28220–0x2822f changes their order in another. The three board targets are 0x285d0, 0x28654 and 0x286e0. All six listings contain the first assignment pattern with valid function entries. This resolves candidate targets for the shared helper array. It does not show replacement of the three separate immediate-return event handlers or establish which branch ran. [Target matrix](logs/xtensa/event7-indexed-init.tsv)

## Event 7 indexed settings helpers

Board 0x285d0 computes 0x01350600 + (4 or 8 shifted left 20) + 0x1fc. The next two callbacks use base 0x01750600 plus stride 0x400000 and displacement 0x1fc. Both calculations yield local 0x017507fc and 0x01b507fc, conditional on nonzero halfwords at context offsets 0x50 and 0x52. All six builds share the high literals. The separate eight-entry loop uses runtime bases. Neither the hardware identity of the pair nor a link to the missing acknowledgment is established. [Literals](logs/xtensa/event7-callback-literals.tsv)

## Eight-entry loop identification

Correction to the earlier runtime-base description. All six stored contexts have the same eight base words at +0x30 and zero bytes at +0x28 through +0x2f. The indexed settings callback uses a parallel table with 0x3c4-byte stride. The handler community-labeled QueryCorePstate (Q0 message 0xc) uses precisely that stride and base in each image (P5 0xd098, board/C03/C06/C07 0xcf38, C0A 0xcf50). P5 at 0x22c9f rejects indices above seven, then reads byte 7 of the selected record. This strongly favors CPU core settings for the eight iterations. Actual runtime enable bytes and individual hardware field names remain unknown. [Stored bases and flags](logs/xtensa/event7-eight-bases.tsv) and [community labels](sources/amd_smu_reverse_engineering/tables/known_messages_smu_fw_robin_5.txt).

## Indexed dispatch resolved offline

All four remaining 046e sites share two runtime-installed callbacks. Both operate on the CPU P-state record array and neither implements a graphics acknowledgment. See SMU_PSP_ANALYSIS.md under Board 046e indexed callbacks. No hardware operations.

## Six-build callback comparison

Ran scripts/compare_core_callbacks.py twice with matching output in logs/xtensa/core-callbacks.tsv. Each routine matched exactly once per build after resolving literal loads and normalizing the core array address. P5 entries 0x21728 and 0x21760 perform the same operations as the board. Each target address also occurs as a little-endian word in its image. This rules out a difference in the two leaf bodies as the missing step. It does not establish identical dispatch conditions or live state. The earlier CPU interpretation remains an inference from shared records.

## Callback order decoded

Verified the two-way selection formula in all six builds with scripts/core_order.py. The input values can change order but neither branch installs any GPU startup routine. See logs/xtensa/core-order.txt. Offline only.

## P5 restore data dependency

Verified 63 unique hardware addresses paired by saved slot in both directions. All 63 saved words start as zeros in the archived body. See logs/xtensa/p5-snapshot.txt. This strengthens the distinction between resuming graphics and initial bring-up.

## Snapshot classified

Mapped 62/63 P5 words to candidate names. Seven have potential Linux writes, two are Linux framebuffer inputs. See LINUX_DRIVER_ANALYSIS.md and logs/xtensa/p5-snapshot-names.txt. No live access.

## ATOM and snapshot overlap

54/63 candidate matches in table 0x16. Four additional Linux setup words leave five contiguous GUS credit fields to trace. Verified against archived live VFCT. See GPU_INITIALIZATION.md.

## P5 credit groups distinguished

Full ROM scan yielded two likely jump overlaps and no confirmed GUS initializer. Verified the three GCEA field masks separately. See logs/xtensa/p5-credit-fields.txt.

## P5 selector interpretation corrected

Confirmed candidate GRBM_GFX_INDEX field and retained broadcast bits. Earlier 16-target language means software iterations only. See REGISTER_MAP.md and logs/xtensa/p5-selector.txt. No live operations.

## Separate 64-entry P5 loop

Mapped all three addresses and enable bits to GC CAC controls. Decoded working/default pairs, verified all 64 match on disk and compared the whole table across six images. See logs/xtensa/p5-cac-table.txt.

## P5 guard correction

CAC is downstream of state 2 and can be skipped. Its bit 13 and the following helper’s feature 6 are read from different sources. Host mask bit 13 cannot determine CAC execution without a demonstrated link. See logs/xtensa/p5-restore-gates.txt.

## Handshake neighborhood compared

74 direct operand sites in six listings. P5 +0x1d0 is gated by state 2 and +0x1d8 feeds a rate-like calculation. No new pre-handshake poll in this scan. Details in REGISTER_MAP.md.

## Raw settings reference audit

Scanned every byte alignment for direct calls, J and absolute pointers to six settings entries. Only the two P5 CALL8 sites matched. See logs/xtensa/settings-raw-refs.txt.

## MOVI.N corrections

Re-decoded short immediates using LLVM RI7. Corrected handshake cleanup, core masks and C03 formulas. Original TSVs preserved. P5 restore directly calls the code-setting helper without traversing the floating-point wrapper. See SMU_PSP_ANALYSIS.md.

## Initial cached code difference

Direct literal scan logs/xtensa/svi-window.txt shows +0x50 in all builds and +0x58 in P5 only relative to 0x0115a000. P5 0x2bbb0 reads the high byte and populates cached values at +0x24/25 and +0x20. Board 0x28149 populates the first group from +0x50 then proceeds to another field reader at 0x28172. Rail identity unresolved.

## Restore operand found

All six primary bodies source the restore input from the same field selector 0x4267, independent of the extra P5 readback. Verified the raw signed mask and shift helper. See logs/xtensa/restore-code-source.txt.

## Override versus ordinary restore

Two selector-1 success paths skip the corresponding update on each 4700S build. P5 has five direct calls to the override helper. Initial flags do not suppress ordinary restore. See logs/xtensa/restore-override.txt.

## Voltage dispatch verified

P5 setter shared by two interfaces. Graphics getter null across the five 4700S builds. The saved C03 preparation experiment did not issue either no-op command. See logs/xtensa/voltage-dispatch.txt.

## C03 voltage-update progress bound

Compared 43 candidate field stores across six builds. The saved four changes imply passage beyond the conditional voltage helper if the traced path produced them. Cannot distinguish a skipped update from a returned command using those samples alone. See SMU_PSP_ANALYSIS.md.

## Status interpretation corrected

BC-derived discovery gives SMUIO 11.0.8. The 10.0.2 status label is uncertain. C03 forces the measured change and all six builds show five read-modify-write pairs. See REGISTER_MAP.md.

## SMUIO low bits compared

Verified 30 static mask operands across six builds. The reverse and restore paths explicitly set and clear bit 1 respectively. Actual field names remain revision-dependent. See REGISTER_MAP.md.

## Poll evidence model

Decoded four loop predicates and verified extreme inputs against their exact branches. Both P5 positive readiness tests accept all ones, while both command waits repeat on that value. These are modeled inputs only. See FINAL_REPORT.md.

## Driver return path checked

Stock traces contain no additional GC response. Upstream skip returns zero before tracing. Verified analogous branch in SSD preflight object, saved disassembly/c03-comparator-rreg.txt.

## ATOM instruction and inline data split

Verified 189 instruction boundaries and decoded 16 UMC-to-GC/MMHUB mapping copies. 38 direct plus 16 data-driven destinations explain the 54 prior matches. See GPU_INITIALIZATION.md.

### Mapping check, 2026-12-14
scan_mapping_pairs.py found all 15 adjacent windows in the Robin5 ATOM ROM and zero across 1,090 board-stock image and extracted body entries. This checks contiguous encodings only. Equivalent code and physical GPU condition remain unresolved. Wider archive scan launched, see logs/xtensa/mapping-pairs-summary.txt for completion.

### Completed mapping scan and independent pair search
Across 2,909 distinct file hashes, 24 matching paths resolve to one BC graphics ROM hash (89ec00c3…489687d1, see logs/xtensa/mapping-pairs-manifest.tsv for full digest). scripts/scan_single_mapping.py then tested 256 independent 32-bit pair encodings across 1,570 distinct files including controls. All 12 embedded controls show all 16 entries. The 35 target paths match only relative MMHUB row zero, where a zero neighbors 0x167 or 0x59c. EsrtDxe for example contains 0x480, zero, 0x59c, zero, 0x53c. Treat these as ambiguous coincidences. No other row supports a reordered table. Separate run restricted to smu/body found zero across nine bodies. See logs/xtensa/single-{mapping,smu}.tsv. Even BC SMU lacks these literal pairs. This distinguishes ATOM data from SMU startup and cannot establish why GC reads fail.

### BC mapping order, 2026-12-14
scripts/atom16_order.py verifies ROM bytes against the BC VFCT and specializes the two sentinel loops using inline data on both outcomes at 0xa851. See logs/xtensa/atom16-order.txt. Assuming returning calls and normal ATOM semantics, the GCEA_SDP_CREDITS write at 0xa7e6 precedes 37 distinct constant writes through index/data, then 16 memory copies. All 16 use the lower index path at 0xa8af. The branch at 0xa851 skips six instructions on one path and neither loop. These mappings occur after attempted graphics writes, making them weak candidates for an initial wake trigger. No readback success, cold boot invocation or relative order against SMU execution established.

### BC ASIC_Init siblings and historical C03 gate
scripts/atom_init_siblings.py verifies tables 0x1a, 0x19, 0x18 and 0x3d against the BC VFCT via atom16_cfg.py. See logs/xtensa/atom-init-siblings.txt. Assuming zero register base and DWORD indices, the long path before table 0x16 reads 0x378c, subtracts one, shifts right 11 and writes index 6 (byte 0x18). If input is MiB both 256 and 512 yield zero. At PC 0xa57e it ORs 3 into the low byte of index 0xe1f (byte 0x387c). The December 13 C03 record reached precisely this value from zero while the four graphics reads stayed all ones. Address arithmetic alone cannot prove identical routing. No matching index 6 observation established. Table 0x19 only sets the port and returns. The short branch bypasses both. After 0x16, table 0x18 writes 0xf4000000 and zero to indices 0xf60 and 0xf62, then 0x3d immediately returns. No additional polling sequence in these four tables. No writes performed during analysis.

### ATOM 0x1a high index interpretation
[scripts/check_atom_index6.py](scripts/check_atom_index6.py) reconciles both NBIO 6.1 and 2.3 headers using Navi10 segment bases with the [C03 capture](logs/xtensa/index6.txt). Candidate byte offsets 0x18, 0x378c and 0x387c correspond to MM_INDEX_HI, CONFIG_MEMSIZE and BIF_FB_EN. The latter enables framebuffer reads and writes in the reference driver. For a positive integral MiB size S, (S-1)>>11 equals ((S<<20)-1)>>31, the driver's high index for the final framebuffer byte. This explains the arithmetic without requiring a graphics power operation. None of 2,562 recorded discovery reads or four gate snapshots measures index 6. The observed size predicts zero. The segment mapping remains comparative evidence, with no assertion of identical silicon or successful framebuffer transactions.

### C03 initialization marker and BC runtime metadata
scripts/check_atom_scratch.py supersedes the earlier unknown scratch observation. FirmwareInfo 3.1 at 0x957a has the same scratch base 0x4c in Robin5 and the BC VFCT. Two bytes differ, FIRMWARE_POSTED becomes set at +0x10 and mem_module_id changes from 255 to 0 at +0x24. Scratch 7 maps to index 0x53, byte 0x14c. Linux atomfirmware.h identifies bit 0x200 as ASIC_INIT_COMPLETE. BC ASIC_Init tests that bit and sets it after the long path. The short branch bypasses both. The archived C03 post-preparation driver probe reports zero there before discovery. Under this mapping the bit would not cause an early return. A clear marker cannot distinguish skipped initialization, a short path, a reset or failure. The BC posted flag is a different field. Separately c03-stock-discovery-selectors.trace shows one driver write of zero to index 6, consistent with the earlier prediction, without readback or evidence of BIOS execution.

### Discovery precedes the Linux POST decision
scripts/check_linux_post.py and logs/xtensa/linux-post.txt compare upstream 6.19.10 with c03-post-preparation-driver-probe.txt. Discovery fails with -22 before early initialization can return successfully. The reference path propagates this error before normal VBIOS loading and the later need_post decision. A clear scratch bit alone cannot cause Linux to run ASIC_Init here. The archived 0003 patch also explicitly describes skipping ATOM on its experimental no-VBIOS path. For a hypothetical GC10 legacy ATOM call using BC data, both the ROM and VFCT supply 20000 for both clock parameters. Attribute 0xe5 selects parameter zero's top byte as the test destination via atom_dst_to_src[4][3]. Mask 4 is clear, so this call would check scratch and take the long sequence if scratch were zero. This does not establish a real invocation, firmware boot parameters, or compatibility with 4700S.

### C03 memory hub response changes the interpretation of the table search
[scripts/check_c03_mmhub.py](scripts/check_c03_mmhub.py) joins the C03 pre-discovery sample to [all 16 destination pairs](logs/xtensa/c03-mmhub.txt) and checks each name against Linux MMHUB 2.0 offsets with the Navi10 base. Six memory hub entries are nonzero including row selectors 0x87654321 and 0xa9876543. Ten are zero. No corresponding GC destination appears in that sample. This rules out describing the whole BAR as unresponsive. Missing literal BC tables cannot establish missing memory configuration. The observations do not establish the writer, valid routing or CU operation. MMHUB offset/base/top are 0x460/0/0x46f. BC table 0x16 predicts base/top 0xf400/0xf40f for 256 MiB under the indexed model. The observed pair does not match that final state. In a separate headless run the driver had no ATOM context and reported 256 MiB at 0xffffff000000 before memory setup failed. The captures are separate and do not establish a shared register state.

### Correction to C03 memory configuration inference
[scripts/compare_mmhub_defaults.py](scripts/compare_mmhub_defaults.py) compares the 16 observed positions relative to 0x1a000 against two Linux MMEA0 layouts. [Results](logs/xtensa/mmhub-defaults.txt) show **16/16 including all six nonzero values match published MMHUB 2.3.0 defaults**, versus 11/16 for 2.0.0. The sequence includes both column selectors under the better matching layout. Treat earlier individual field names as provisional. BC sysfs logs/live-bc250-2026-11-27/ip-discovery-sysfs.tsv reports HW ID 34 version 2.0.3 with segment zero at 0x1a000. The 2.3.0 header uses segment one for this block, so this is a relative pattern comparison only. No inference of a 2.3.0 device or changed global base is warranted. These reads distinguish the memory block from uniform all-ones returns but give no independent proof of firmware programming. Reset defaults and software copying identical values remain indistinguishable. Separate framebuffer offset and top observations are outside this comparison.

### GC defaults versus memory hub defaults
[scripts/check_gc_defaults.py](scripts/check_gc_defaults.py) uses the archived BC GC 10.1.3 segment and Linux 10.1.0 definitions to identify GRBM_STATUS2/3 and GCMC_VM_FB_OFFSET/LOCATION_BASE. [All 16 reads](logs/xtensa/gc-defaults.txt) across four C03 gate snapshots are all ones. All four reference defaults are zero. Each result also sets bits outside documented fields, including the upper byte of both framebuffer fields. Using the same base with 10.3.0 still puts both status registers at the same offsets with zero defaults, while the framebuffer register offsets change. This supports an inaccessible graphics register path over ordinary default contents. Unspecified bits alone are inconclusive. The comparison cannot identify the 4700S revision, distinguish clock, power, reset or routing failures, or establish permanent fusing.

### Independent GFXOFF telemetry check
[scripts/check_cyan_gfxoff.py](scripts/check_cyan_gfxoff.py) traces the Linux 6.19.10 debugfs status request through GFX and DPM to SMU. MP1 11.0.8 selects Cyan Skillfish. Its table omits all three status, residency and entry-count callbacks. The SMU wrappers return -EINVAL when reached with missing callbacks. See [trace](logs/xtensa/cyan-gfxoff.txt). An unsupported query cannot classify the graphics power state. In the archived C03 trace the preparation code itself changes bit 1 at 0x5a320, so that transition remains insufficient. This source comparison makes no claim about downstream modifications or direct measurements. No live query performed.

### BC P5 clock producer
[scripts/p5_clock_writers.py](scripts/p5_clock_writers.py) resolves three writes to the GetGfxFrequency and metrics source 0x1087c. The linear scan misses the alternate branch at 0x2afc3, checked separately. At 0x2af32 helper 0x2aa20 receives 0x13400. All four visible return paths store to +0x40, including a direct +0x44 copy and a three-input maximum followed by thirteen minimum comparisons. Caller alias 0x13274+0x1cc resolves to that same 0x13440. At 0x2afb0 the saved float is copied when the control byte stays nonzero. The alternative 0x2afc3 stores a result from 0x23c40 using selector 7 and converted arguments, with archived coefficient 0.1 at 0xf770. A third store at 0x2b0e2 uses floating constant zero. This demonstrates that software can populate the reported frequency using selected limits or a computed value. Neither reporter by itself proves oscillation. The upstream inputs and actual execution are unverified. Addresses are BC P5 local, not 4700S host registers.

### Clock helper reuse and caller split
[scripts/clock_family.py](scripts/clock_family.py) compares linear entry-delimited instruction lists after replacing eight-digit hex operands. [Results](logs/xtensa/clock-family.txt) use ~ for heuristic mnemonic similarity only. All five 4700S builds share normalized conversion routines with P5. C06, C07 and C0A also match the P5 limit calculation. C03 and board 046E use shorter variants with the three and thirteen iteration loops. [Direct-call check](scripts/clock_dispatch_compare.py) finds one array-loop call in each 4700S listing, while P5 additionally passes 0x13400 at 0x2af32 in the GFX frequency producer. [Queue comparison](logs/xtensa/clock-dispatch.txt) shows Q3 slot 0x36 multiplies a float by 1000 in every build. Even on P5 this uses 0x13474, distinct from the known 0x1087c GFX source. The 4700S queue 0 has no 0x37 entry. A shared calculation does not establish a GPU clock getter. Indirect calls and other implementations remain possible.

### Voltage cache identification
The Q3 0x36 lookalike is consistent with the earlier CPU voltage label. P5 0x2bee4 stores a byte-derived float at context +0 using 1.55 minus code/160, inverse to the Cyan driver SVI2 conversion. Q3 0x36 scales that field by 1000, consistent with millivolts. [Six-build writer analysis](scripts/vid_cache_writers.py) verifies the same conversion at the separate candidate graphics field +0x20 in every build, alongside a code byte at +0x24. See [literal values](logs/xtensa/vid-cache.txt). C03 0x27e7a calls the function containing that store before preparation. P5 Q0 0x38 reads +0x24 and Q3 0x37 reads +0x20. A computed copy of the selected command is not independent rail telemetry. No evidence that this conversion measures GPU clock edges or confirms delivered voltage.

### Separate telemetry sampler, callback slot 13
[scripts/plane_samples.py](scripts/plane_samples.py) verifies the registration sequence and two iterations in [six builds](logs/xtensa/plane-samples.txt). P5 0x26398 stages words from SMU-local 0x115a010 and 0x115a00c in successive stack words. C03 0x25480 stages only the first word. The other four 4700S listings also have only the first explicit sample. C03 and P5 extract a low byte and bits 16–23, apply scaling and multiply the two quantities. This is consistent with SVI current, voltage and power processing. The second pass in the 4700S helper lacks a demonstrated fresh input. Neither callback registration nor the conversion establishes a physical rail identity, execution or a delivered voltage. The updater cache described above is separate.

### Identity of the omitted P5 telemetry input
[Offline verification](scripts/verify_plane_export.py) links the two P5 sampler outputs to Linux by matching all six local store/load addresses across distinct base literals. [Results](logs/xtensa/plane-export.txt) show SMU-local 0x115a010 feeds VDDCR_VDD and 0x115a00c feeds the fields Linux calls VDDCR_GFX. The second sample produces voltage, current and power at locals 0x10a08, 0x10a0c and 0x10a10. P5 export scales by 1000 and writes record offsets 0x54, 0x5c and 0x64. Linux exposes Power[1] as average_gfx_power. All five 4700S samplers omit precisely the second explicit input. This identifies the missing BC telemetry channel at the software interface. It does not prove a missing physical regulator, a disabled rail, runtime sampling or causation of the graphics startup failure.

### Second GPU sample consumer is conditional
[scripts/p5_plane_calibration.py](scripts/p5_plane_calibration.py) verifies P5 queue 1 slot 0x10 points to 0x2c44c, while the five 4700S entries are null. The branch at 0x2c46c and feature test at 0x2c492 precede the call to 0x2cac0. That routine has four candidate reads of 0x115a00c, with intervening early exits, and feeds 0x2c8dc. Cyan PMFW names bit 29 DFLL_BTC_CALIBRATION. Both previously reported requested low masks have this bit clear. This does not establish runtime policy. In the [linear entry-delimited call8 graph](logs/xtensa/plane-calibration.txt), the P5 restore entry reaches the handshake but neither this calibration nor the registered sampler. Conversely the queue handler reaches calibration without the handshake. This weakens a mandatory telemetry prerequisite hypothesis. Indirect calls, jumps and independently scheduled work remain unresolved.

### Initialization versus event delivery
[scripts/init_vs_event.py](scripts/init_vs_event.py) compares instruction reachability from the routine registering events at 0x1b024 and the event 7 callback in each of six SMU listings. It resolves callx4 at 0x2ce1 via pool 0xd68 to 0x2144 and treats 0x1b78 as nonreturning given the unconditional self-loop at 0x1ba8. [Results](logs/xtensa/init-vs-event.txt) show no direct route from registration to restore, while the callback reaches restore in every image and P5 additionally reaches 0x2a2f4. The remaining registration-side indirect call at 0x1ba5 terminates in that self-loop if it returns. This distinguishes installing callbacks from invoking them. It does not settle whether event 7 occurs during cold boot, whether other initialization roots exist or whether runtime conditions take the path.

### State reachability across dispatch entries
[scripts/state_entry_matrix.py](scripts/state_entry_matrix.py) compares the callback, initialization routine and decoded queue handlers. [Matrix](logs/xtensa/state-entry-matrix.txt) lists reachable immediate setter arguments in code address order. Second queue result forces the restore entry comparison to observe 2 on every visit, a counterfactual branch exclusion rather than dynamic state propagation. All six serialized state bytes are 2. Event 7 can reach setters 1 and 2, but cannot directly reach setters 3 or 0 in this graph. Forcing the skip removes both 1 and 2. Therefore that event alone has no demonstrated direct mechanism to leave initial state 2 through these setters. P5 save-side code can set 0 then conditionally call restore at 0x2a179, so initial 2 need not persist through a save. No equivalent direct return path from the five 4700S save-side queue handlers appeared. Indirect work, other writers and live state remain uncertain.

### C03 state-skip hypothesis tested against both directions
[Offline instruction replay](scripts/replay_plane_controls.py) verifies the four observed control-word transformations across all six SMU listings with the two observed inputs plus zero and all-ones controls. Assumes the intervening helper returns without changing these four words. [Result](logs/xtensa/plane-controls.txt) in BAR5 order 0x5a320, 0x5a32c, 0x5a330, 0x5a334 is baseline (2,8,14,15) and prepared (0,23,1,63), decimal. All twelve changed bits agree. Save maps prepared to baseline and preparation maps baseline to prepared. The final restored snapshot retains the prepared four words even after 0x387c returns to zero. A state-2 early return alone cannot explain this transition. Assuming the traced C03 routine caused it, the state check admitted preparation during this experiment. No proof of prior save execution, completion of later steps, or live internal state follows. The initial serialized byte is therefore a weak explanation for the failed C03 graphics reads.

### C03 deferred reply audit
See SMU_PSP_ANALYSIS.md and logs/xtensa/c03-dispatch.txt. Verified shared descriptor and conditional state write offline. Next trace pending-record consumption and whether the original logger waited for status clear.

### Original C03 logger located on Toshiba
Verified the zero-readback guard before issuing_once. See SMU_PSP_ANALYSIS.md for provenance. Updated scripts/check_c03_dispatch.py to verify both ordered exchanges and the capture digest. No archived code executed. Scheduler consumption remains open.

### Worker dispatch resolved
Confirmed queue ID selects the C03 preparation call. Changing the command argument alone cannot flip this check. Verified identical dispatch code spans across six images and different handler tables. See SMU_PSP_ANALYSIS.md and logs/xtensa/c03-dispatch.txt.

### BC reference version verified beyond sampled windows
Compared 457 instruction positions across five P3/P5 routines starting at independent Q3 descriptors. Same handshake, timestamp adjustment and credit call order. See logs/xtensa/robin-restore.txt.

### BC saved-state provenance
All 66 expected store sites recovered across the P5 listing. No additional simple literal-derived writers to the 111 saved words. See logs/xtensa/p5-context-sources.txt. Treat the BC sequence as restore evidence with cold-start sufficiency unresolved.

### Pre-worker startup decoded
Recovered the previously omitted caller at 0xdb1 and startup-like stub at 0x2b78 in Ghidra on C03 and P5. Startup zeroing does not clear the state byte. See SMU_PSP_ANALYSIS.md and logs/xtensa/smu-before-worker.txt for indirect branches left to resolve.

### Pre-worker branch expansion
Decoded all 147 jump slots on each platform and followed two candidate callback targets per build. 8048 additional addresses per build with no direct route to restore. See SMU_PSP_ANALYSIS.md. Next compare the unmatched 0x0115xxxx accesses by function.

### Startup register comparison corrected
Branch-aware scan recovered five sites. Both platforms update a probable temperature register. The unmatched P5 four-channel sequence calls helper 0x235c8. See SMU_PSP_ANALYSIS.md.

### P5 selector mapping
Confirmed all 27 addresses match across six SMUs. Four extra P5 startup requests target selector offsets 3–6 plus 0x1c and reset software cache bytes. C03 already shares the 0x4c000 operation on restore. See SMU_PSP_ANALYSIS.md.

### Relative clock layout checked
Traced selector +0x20 to bypass-like selection, +0x24 to completion polling and +0x1c to a separate field. Linux CLK 10.0.2 matches relative spacing but fails the absolute address test. See REGISTER_MAP.md.

### Calculated clock targets checked
Across six images, the 26 shared direct call formulas produce 253 distinct candidates per image and no alias for the four extra controls. Positive control recovered the four P5 fixed addresses. See logs/xtensa/clock-target-domain.txt.

### BC 88.6.0 control downgrades four-clock hypothesis
Targeted Ghidra disassembly found the older routine ends before the P5-only tail. Corrected raw direct-call coverage for all six prior listings. See scripts/robin3_clock_audit.py and FINAL_REPORT.md.

### Raw save/restore call audit
Checked seven raw bodies including expanded Robin3 Ghidra listing. No additional direct handshake caller. Distinct BC guard word starts at 8 in both files. See logs/xtensa/restore-raw-edges.txt and SMU_PSP_ANALYSIS.md.

### First graphics readback dependency
Added ATOM SWITCH decoding and replayed the BC table prefix. Before GCEA credit setup two GC bounds are read back and their difference is used for both hubs. With both reads all ones the modeled span collapses. See GPU_INITIALIZATION.md.

### SSD paired bounds located
Verified the paired JSON against the read-only SSD hash and closed SSH. Replayed both device rows in scripts/atom_fb_readback.py. Confirmed both GC bounds returned all ones in the archived 13fd sample. Next distinguish how the MM base became zero and whether these were host-programmed values. Journal access limited. No board changes.

### Early mapping replay
Installed Unicorn 2.1.4 in project .venv. Replayed 18 GFX PEI fragments with independent saved 4700S reservation inputs, gate on/off and size edge case. All passed. Observed 4700S values fit enabled early reservation. BC top requires a different or later mapping. See GPU_INITIALIZATION.md and logs/xtensa/pei-fb-replay.txt.

### PEI to ATOM routing chain
Executed the later GFX PEI arithmetic with synthetic inputs in 18 copies. Checked all eight BC routing copy operands and reference header indices. Five source values can depend on previous contents. See REGISTER_MAP.md. No live access.

### BC installed POST dispatch
Matched running module build ID and confirmed exact probe logging branch in disassembly. 32 retained successful BC boots with same GPU memory range and no POST marker. See LINUX_DRIVER_ANALYSIS.md. Read-only journal and file inspection only.

### GOP matcher isolated
Compared 20 board tables and emulated both distinct GOP ID helpers with positive controls. 2017 C03 GOP excludes 13fd and 13fe, 2021 BC GOP recognizes both. See GPU_INITIALIZATION.md. Next trace the matched branch to determine whether it dispatches ATOM initialization.

### BC GOP to ASIC_Init
Passed 18 ROM selection cases through pre-cleanup status. Verified P5 Start static path and emulated its 4d28 callee through ATOM command slot selection. Both parameters 0x4e20. See GPU_INITIALIZATION.md. Remaining step is native interpreter behavior for scratch clear/set. No hardware activity.

### Native command replay
Executed P5 GOP ATOM opcode handlers offline. All 11 scenarios passed. POST can flag completion even with all-ones graphics reads. Separate scratch 11 dependency requires checking archived data and writers. No hardware activity.

### ABL4 scratch handoff
Verified two BC ABL4 DWORD copies with eight offline Thumb replays across four distinct bodies. Candidate source of scratch 11 is 0x50200. All six 4700S versions lack these literal anchors. See SMU_PSP_ANALYSIS.md. Next inspect boot-mode guard and source semantics. No hardware changes.

### ABL4 path aligned
Verified S3 bypass and the BC-only 68-byte interval at the memory test in 12 BC copies and six 4700S versions. Added four simulated scratch 13 cases and traced two arbitration outputs. See SMU_PSP_ANALYSIS.md. No hardware activity.

### Scratch 12 source and consumer
Nine ABL1 table initializers replayed, four matching fields. P5 ABL4 averaging path verified for three simulated selector pairs. Native GOP arithmetic tested in four additional cases. See SMU_PSP_ANALYSIS.md. Physical equivalence of the two scratch address spaces remains an assumption.

### Matched post-training branch
Aligned all four distinct BC and four 4700S ABL4 bodies. Verified omission at channel-loop exit and searched the other stages for the same MOVW cluster. Checked the clock and GC offsets against the archived BC IP discovery record. See logs/xtensa/abl-mission.txt.

### Native register routing
Replayed Robin5 from 2916 through the command 0 return across four synthetic access windows. All prior assertions and new cases pass. See GPU_INITIALIZATION.md and logs/xtensa/gop-window.txt. No hardware activity.

### Driver return and discovery overlap
Four extended Robin5 simulations returned AL=1 regardless of injected hub read failures. No modeled VRAM write hit the captured Linux discovery interval. See logs/xtensa/gop-post.txt and GPU_INITIALIZATION.md.

### VRAM record origin
Traced the two records to Robin5 41d0 and verified exact relative ranges and masks across five modeled UMA sizes. All assertions passed in scripts/gop_native.py. See logs/xtensa/gop-size.txt.

### Reproduced live FirmwareInfo deltas offline
Eight profile simulations match both BC VFCT byte changes even while discarding simulated GFXHUB writes. Verified separate scratch and POSTED branch behavior. See logs/xtensa/gop-profiles.txt and GPU_INITIALIZATION.md.

### Native snapshot coverage
Verified 52/63 attempted writes on long initialization, zero on short, across eight runs. Matched exact two static-only candidates. See scripts/gop_targets.py and logs/xtensa/gop-targets.txt.

### Closed two conditional snapshot targets
Ten additional native replays validated the DF input branch and mirrored DRAM hole fields. Long path now accounts for all 54 static candidates when bit 0 is set. See logs/xtensa/gop-df.txt and gop-targets.txt.

### Nine remaining snapshot words
Verified four later Linux writers. Both candidate literal matches for the other five decode as jumps. See LINUX_DRIVER_ANALYSIS.md and updated gop_targets.py checks.

### GUS literal audit
Scanned nine SMU bodies. Cross-checked ten transfers against raw bytes and ruled out a spurious third reference in the decoded instruction stream. See logs/xtensa/gus-literals.txt.

### P5 link management branch
Mapped the SMU busy condition and the source of the GCEA credit repack to actual command 22 destinations. Checked field constants offline in scripts/p5_link_fields.py.

### 4800S control for BC link routine
Verified the 290-byte sibling in both archived 4800S images and the two BC wrappers. No direct caller of the wrappers surfaced. See logs/xtensa/link-wrapper-versions.txt.

### Separated 4800S pulse and handshake evidence
Checked eight unique primary SMUs against six internal addresses and the split handshake constant. Only both BC builds show the ordered handshake pattern. See logs/xtensa/link-sibling-access.txt.

### 4800S settings disassembly
Decoded the shared low 12-bit table and different high-field packing. Verified both threshold edges offline with scripts/prox_settings.py.

### Same-sample startup comparison
Compared 20 C03 observations against modeled PEI and P5 paths with unconstrained memory-controller inputs. First incompatible retained write is a698. See scripts/boot_residue.py and FINAL_REPORT.md.

### Probe chronology qualification
The C03 sample was a late manual bind about 31 minutes into boot. Verified the distinct donor module registration retry branch and instrumented log timing. See scripts/probe_order_audit.py.

### Earlier C03 failure timing
Validated both late trace intervals against the archived SSD chronology. Ready-to-size delay was one microsecond in each. SSH to the SSD host timed out, so the first failure time relies on the saved note.

### Compiled discovery wait comparison
All 24 simulated 6.19.10 and 7.3.6 cases passed assertions. Delay alone did not redirect the read. The alternate location required a populated scratch size and functional VRAM reads. See scripts/discovery_wait.py.

### ACPI encoding check
Expanded XCC search to packed AML hardware IDs across 20 firmware extractions and community BC tables. Corrected null-padding handling and validated PCIe controls in each group. See logs/aml-xcc.txt.

### ACPI ownership of power methods
Verified all six power method pairs belong to SATA and all GP17 VGA bodies match. Found a sibling APSP resource description difference. See logs/aml-gpu-scope.txt.

### PSPB trace
C03 vs Robin5 PspResource PE body offsets 0x2a0 through 0x1b12 differ only at 0x8ac and 0x9ac. DSDT call 0x486 to 0xf38 searches PSPB and replaces AML DWORD at 0xf86. Shared address patch logic, no GPU start identified there. See disassembly/psp-resource-c03.asm.

### Robin5 late memory query
Eight assertions sets passed in gop_native.py --tail. See GPU_INITIALIZATION.md. Late size read succeeds with simulated inaccessible GC. Next trace intervening calls and context +100 consumers.

### Direct calls after GOP post
Verified 15 dispatcher sites and nested ATOM tables in logs/xtensa/gop-late-paths.txt. No second command 0 or 22 on the traced paths. Next distinguish dynamic workspace register bases from fixed operands and classify indirect calls.

### Late indirect calls
Classified 59 call sites and isolated 22 computed register base moves. See GPU_INITIALIZATION.md and logs/xtensa/gop-indirect.txt. Prioritize table 77 and trace shared PCI helper callers.

### Table 77 computed bases
Verified nine of 22 dynamic base moves under zero incoming base. No direct overlap with the tested byte window. Continue with 13 moves in tables 4,23,35,46,56 and indirect 16061/16062.

### Mailbox command 21
Verified native FF high-byte guard with eight offline cases. Finished bounds for remaining 13 dynamic base writes. See GPU_INITIALIZATION.md. Next trace the command 77 branch into c533 to determine which configurations request this service.

### Mailbox caller traced
Six native tests passed. Transmitter INIT exits without mailbox. Action 15 in internal 77 conditionally requests service, linked to display paths. Corrected data operand classification and reran bounds. See GPU_INITIALIZATION.md.

### Nested ATOM coverage
Cross-table bounds and eight new native cases passed. Two synthetic enable cases returned timeout status e0. No direct overlap with tested GC range. See GPU_INITIALIZATION.md. Remaining issue is unsupported selectors vs actual ROM connector data.

### BC ROM connector validation
Eight native cases passed with real connector records and shared embedded/VFCT display table. No command 21 during either tested slice. Earlier command 13 uses four command 23 selectors, later b440 uses two. See GPU_INITIALIZATION.md. Next compare the early command 13 prologue and its four modeled display writes to saved BC register maps.

### DCN field cross-check
28/30 writes matched exact revision. Eight returning simulations and one controlled polling case verified. See GPU_INITIALIZATION.md. Next distinguish SMU credit state from DCN timeout controls using offline references.

### Credit isolation
16 fault combinations passed in gop_native.py --credits. The 30 DCN candidates are disjoint from SMU snapshot and credit words. No direct readback of either credit source. See GPU_INITIALIZATION.md.

### Scratch7 read controls
Nine tests passed. The returned bit, independently of PCI status in this model, determined whether command 22 ran. See logs/xtensa/gop-gate.txt. No new live evidence.

### Controller order
40 Supported() calls passed across two driver groups. NVIDIA ID alone did not occupy the first successful controller slot. 4700S rejection precedes the hypothetical scratch issue. See logs/xtensa/gop-full-binding.txt.

### Standalone GOP command comparison
Six emulated calls passed in scripts/gop_compare_commands.py. See GPU_INITIALIZATION.md. Treat interpreter compatibility separately from dispatch. Next trace native C03 command 0 caller conditions.

### Native caller test
Ten runs passed in scripts/gop_compare_commands.py including original six controls. Native C03 and P5 caller parameters and IO match through command 0 return. See GPU_INITIALIZATION.md and logs/xtensa/gop-compare-commands.txt. Next compare handling after command return including posted flag.

### Native POST comparison
18 emulations passed including eight through return. Both drivers reported success under simulated lost GC writes and all-ones reads. Four-event reorder isolated and verified. See GPU_INITIALIZATION.md. Next investigate the 0x8ffff800 selector and data dependency.

### VRAM table transfer
Eight new cases and 18 controls passed. See logs/xtensa/gop-vram-tables.txt and GPU_INITIALIZATION.md. The selector loads integratedsysteminfo and PowerPlay data after ASIC_Init. Producer remains unresolved.

### Vendor PCD correction
Read PCD_CORRECTION.md first. Corrected four decoders, checked 35 native lookups and all four distinct PEI databases. Next replay actual Set64 and trace destination arithmetic against the GOP end-of-VRAM selector.

### Native PCD handoff
16 C0A cases passed. See PCD_CORRECTION.md and logs/pcd-uma-handoff.txt. DXE uses 0x2690 interface. Check other Get8 consumers for differences between 1 and 3 before proposing any further experiment.

### Graphics policy identity
Corrected P5 policy to 0x82 default 1 from actual calls. 35 native lookups and 140 decision cases passed. Prior local overrides do not prove global policy. Next identify the 0x3797 object and +0x4e condition in C0A NBIO Base.

### PSP mode and policy reset
Resolved C0A 0x3797 to APOB group 1 type 2 instance zero. 20 PEI tests and 189 DXE branch tests passed. No saved mode in recovery images. See PCD_CORRECTION.md. Next link mode to ABL4 record payload and check surviving boot logs for independent mode evidence.

### ABL4 mode transfer
96 synthetic cases passed over eight distinct ABL4 bodies. No mode line in 12 selected logs. Corrected the DXE record distinction in SMU_PSP_ANALYSIS.md. Next examine the global value controlling the 7/9 skips and independent evidence of context persistence.

### ABL4 skip checks
112 offline cases passed in scripts/abl_apob_skip.py. The 7 and 9 skips are memory errors, independent of the mode 2 caller skip. Next trace the separate restore routine 0xf708 and the 0x9320 branch controlling its path.

### ABL4 restore routing
16 loop replays and eight C0A routing runs passed. Mode 2 selects restore for either capacity, unrelated to the mode 6 comparison. Next check which APOB copy remains visible to DXE on resume.

### DXE resume source
280 parser and selector cases passed. Five recovery directories agree on the APOB RAM destination. See logs/apob-dxe-source.txt. Next inspect whether the P5-only policy writer changes the effective runtime value of 0x82.

### Controller setup writer
Confirmed P5 AmdSetup+0x25d directly controls token 0x82. Auto leaves it unchanged. No effect from four independent neighboring UMA/CU fields on the setter trace. See PCD_CORRECTION.md. Next compare other P5 duplicates for ordering and alternative writers.

### P5 duplicate count corrected
scripts/p5_writer_copies.py resolves the relative call from each controller setter in executable bodies. Seven TE modules, all same token and identical Set8 wrapper except lookup call displacement. Volume container duplicated all seven hits. See logs/p5-writer-copies.txt. Dispatch order remains unresolved.

### P5 notification registration
scripts/p5_notify.py and logs/p5-notify.txt identify seven matching PEI callback descriptors but only CbsBasePei references its descriptor directly. Follow registration conditions next.

### Shared PEI signal confirmed
scripts/p5_notify_path.py traces the CBS entry and matching SoC installer on P5 and C03. See PCD_CORRECTION.md. Next compare the CpuSetAgesaPcd callbacks for competing writes and the PEI dependency sections for ordering.

### CBS dependency and CPU callback comparison
Verified the sole directly referenced P5 CBS install descriptor and matched PEI dependency expressions. No direct competing CPU Set8 found. See PCD_CORRECTION.md. Next resolve producers for the remaining GFX dependency GUIDs to establish whether SoC publication precedes GFX consumption.

### SoC ordering across seven images
Verified setup signal precedes graphics dependency publication on the traced path across six 4700S builds and P5. This extends the C0A result. Next trace whether the Base mode-6 reset necessarily precedes GFX via PCIe or memory HOB dependencies.

### Base to PCIe to graphics
Confirmed the two-stage dependency path in seven images. See GPU_INITIALIZATION.md. Next inspect Base notification callbacks registered between the mode test and publication for any policy changes.

### Base callback graphs
Traced 14 callback graphs in scripts/base_notify.py. Seven PCIe callbacks read policy and seven memory paths lack a direct token match. No second direct clear found. Next check whether other ESI inputs can set bit zero independently of controller policy before the three table calls.

### NBIO flag construction
All 18 extracted Base images passed scripts/base_flags.py. Nine other fields leave bit zero independent. Next check combined masks at the interpreter against existing decoded table records.

### Combined mask test
Native interpreter traces exclude mixed conditions on the nine disable rows in C03, C0A and P5. Documented two overlapping targets. Next reconcile 0x1013400c bit 25 with archived live observations and earlier Base branch experiments.

### Board archive cross-check
Confirmed the earlier physical test already covered suppression of all nine rows via the exact archived Base module. Do not repeat. Next compare other consumers of 0x1013400c bit 20 versus bit 25 in binary form.

### Bit 20 versus 25
Confirmed 4800S optional helper sets only bit 20 and all matching PSP extraction hits are nested BIOS copies. See REGISTER_MAP.md. Next compare other immediate operations in the PROX batch against shared table targets and archived register definitions.

### PROX batch
Compared twelve indexed calls with the Base interpreter records and PCIe pair. Only one opposed bit in the Base comparison. No basis for transplant. Next trace the provenance of the optional PROX boolean and whether a shared setup field selects it.

### PROX native selector correction
Six native lookups corrected the older 4800S decoder. CU reduction defaults to one behind a closed master gate. Historical reports flagged. Next compare the conditional CU helper's code patterns and mask constants against 4700S and BC PEI bodies independent of token number.

### PROX CU emulation
1062 synthetic invocations passed. Next classify the BC AmdCcxVhAriDxe partial match and trace the 4800S SMU DXE GFX active-count consumer separately from the reduction helper.

### PROX DXE active-count tests
206 count cases passed. BC CPU DXE partial match excluded. Next inspect variant KPS and PROX B0 count widths and whether any analogous count field is populated in Cyan SMU DXE.

### Variant count comparison
412 additional synthetic cases passed. No matching count field identified in the 18 Cyan SMU DXE files. Next verify variant selection gates to distinguish shipped code from actually eligible code.

### Variant eligibility
36 entry tests distinguish the early CPU checks. Next follow context lookup at 0x12a4 and identify whether disabled graphics can prevent the later count independently of driver eligibility.

### Context lookup
36 native synthetic table cases confirm the count prerequisite is a matching firmware descriptor. Next trace read helper 0x3bbc for failed-read handling before interpreting count outputs.

### DXE data validity
636 offline native read simulations completed. No all-ones rejection in PROX counts. Next compare the 4700S and BC indexed read helpers for shared transport semantics and whether the earlier SSD logs captured valid independent read controls.

### Cyan indexed transport
960 native helper cases passed. Physical C03 control activity confirmed separately. Next trace actual callers of this read helper for graphics offsets versus ordinary SMU traffic, without assuming test inputs occur in firmware.

### Indexed helper callers
Verified seven relative references and paired method pointers in 18 Cyan builds. Next identify interface GUID and consumers for the dynamic methods.

### DXE consumer path
Resolved SMU protocol GUID and two C03 CCX record handlers. Next determine the origin and addresses of records consumed at 0x7122 and 0x7198, including whether the same tables occur on P5.

### CCX record dispatch
Compared 54 stream digests across 18 builds. No top-level indexed records. Next inspect opcodes 3, 4, 5 for nested dispatch and check for alternate runtime list producers.

### CCX route follow-up
Offline scripts/ccx_route.py (logs/ccx-route.txt) tested eight selector inputs across 18 builds. Input 3 selects an empty list. The others select 40 records targeting 30 CPU MSRs. C03 handlers 0x6f1c, 0x6f74 and 0x6fec perform masked MSR operations directly or conditionally. No graphics dispatch found here. One literal pointer to the empty list does not exclude runtime changes.

### Conditional SMU DXE reads
144 offline branch replays passed in scripts/cyan_brand.py. Same CPU brand condition and read pair across builds. No observed GPU readiness decision. See REGISTER_MAP.md.

### Brand evidence
BC CPUID sampled read-only. Replayed measured BC and inferred 4700S inputs across 18 builds. Both skip the read pair. No direct preboot sample. See REGISTER_MAP.md.

### GUS defaults
Joined 39 saved GOP trace sections to P5 restore order. Five missing words look like saved credit state. No corresponding direct writes in the recorded traces. See GPU_INITIALIZATION.md and logs/xtensa/gus-defaults.txt.

### P5 indirect credit input
All 16 controlled selector patterns agree with Linux legacy Data Fabric packing. Local port spacing differs. Source identity and first boot timing remain unresolved. See SMU_PSP_ANALYSIS.md.

### Shared indirect reader
Matched 51 instructions and 21 table words in six primary SMUs. C03 uses the same sixteen IDs for other functions. Only P5 directly calls this reader with 1/d0. See SMU_PSP_ANALYSIS.md.

### Shared reader reachability correction
No 4700S direct entry found into the shared function 4 loops. P5 sole direct caller passes zero and bypasses them. See scripts/fabric_entry.py and SMU_PSP_ANALYSIS.md.

### Native x86 fabric comparison
612 synthetic tests of 36 real UEFI routines matched the selector format including a separate broadcast control. No actual device transactions. See REGISTER_MAP.md.

### Direct fabric callers
Screened 948 sites. No obvious 4700S request for function 1 offset d0. Twelve unresolved BC copies use a record-driven masked operation. See REGISTER_MAP.md.

### BC fabric record source
All 108 enable bytes zero across 12 fallback records and six NVAR payloads. Twelve positive controls intercepted before dispatch. See REGISTER_MAP.md and logs/fabric-defaults.txt.

### 4800S fabric control
Ghidra export and 64 modeled comparisons completed. The 4800S shares the reader through its data read but has no identified direct caller. See SMU_PSP_ANALYSIS.md.

### C03 response masks
Cross-checked 19 recorded samples. STATUS3 includes undocumented bits across both layouts. BC GOP favors the earlier framebuffer offsets. No preboot 4700S GC result established. See REGISTER_MAP.md.

### Independent GC offsets
C03 and C04 corroborate both local status offsets. All five retain a VM invalidation loop without identified direct callers. See REGISTER_MAP.md.

### Dual VM poll
Matched 45 normalized instructions and both backward branches in six builds. Zero samples would pass, all ones stall. No live tests. See REGISTER_MAP.md.

### ASIC_Init read sensitivity
38 isolated failed reads and 64 DF bit trials completed offline. GC framebuffer failures change both memory limits while command execution proceeds. See GPU_INITIALIZATION.md.

### First GC readback
Verified eight MMHUB to GC copies per interpreter with independent source perturbations. Early writes configure addressing and fault policy. No evidence that this interval tests GC readiness. See GPU_INITIALIZATION.md.

### ABL1 clock policy
Tested all packed product inputs in the shared 4700S block. Found 1800/2000 MHz limits or Auto. BC stores 2000 here. Next trace the field consumer. See SMU_PSP_ANALYSIS.md.

### ABL clock consumer
36 offline SMU DXE tests confirm graphics modes 0–2 receive the ABL clock policy. Hardware delivery still unresolved. See SMU_PSP_ANALYSIS.md.

Offline clock transfer audit in SMU_PSP_ANALYSIS.md. Q2 callback can return success without copying. Next trace consumers of C03 mode helper 0x1bc10.
Mode selection audit passed for five SMUs. Ten direct calls read +0x40 and the bulk loop begins at +0x48. See logs/xtensa/pp-receiver.txt. Next compare BC mode handling.
BC P5 four +0x44 reads vs zero matching in five 4700S bodies. Verified offline with scripts/pp_compare.py. Follow state consumers at 0x13200 next.
P5 runtime upper clamp traced to callback 0x27578 and alternate setter with 2230 ceiling. Both corresponding mailbox slots empty on five 4700S builds. No live commands.
Slot 0x12 callback comparison completed. Same arithmetic helper in six images, extra P5 context 0x117f0. Trace its setup at 0x276aa and 0x276e9 next.
Verified empty 44-byte second record in all five 4700S builds and P5 32-input maximum feeding it. Next identify source array at 0x2582d. See logs/xtensa/pp-slot.txt.
Thermal link identified. Both platforms collect the two banks. P5 groups 32 unique indices for feedback. See SMU_PSP_ANALYSIS.md. Next inspect producers of the runtime index lists and validity handling.
Thermal group audit verified disjoint 12 and 32 channel groups and modeled invalid inputs. Next trace global maximum +0x34c and any prior validity handling.
Table 3 global peak mapped by scripts/pp_peak.py across six builds. Next check export maps for individual channels or group maxima. No live access.
Mapped adjacent P5 group temperature and frequency exports. Direct maps contain no raw bank pointers. Investigate separate strided per-core copies next. scripts/pp_peak.py rerun.
Eight strided channels checked on six bodies. Matched second indexed consumer. Table 3 alignment uncertain. Next trace grouped output from C03 0x26f95.
Verified six grouped telemetry transfers (808-byte argument) and traced first ten C03 fields. Next inspect remainder of record for alternate graphics channels.
Mapped all 192 remaining positions in 808-byte record across six images. No direct thermal bank inputs to those rows. Next prioritize cold-start evidence over interpretation of runtime counters.
P5 restore timing audited. Existing frequency precedes handshake, conditional mode limit reload follows state 2. Next trace alternate feature initializer 0x2aec8 before assuming initial frequency source.
Separated P5 record 7 parameter 0.5 from reported frequency and traced table +0x44b. Next check whether 0x24410 / 0x2445c concern modulation rather than frequency.
Clock adjustment comparison verified five shared routines per 4700S. Next trace variable selector caller P5 0x237b4 and counterparts.
Variable wrapper direct caller audit complete. Five 4700S images retain selector 25 mapping to record 7 but lack P5 call pair. Next compare other consumers of selector 25 and actual record update conditions.
Verified 756 identical clock descriptor bytes and 57 normalized refresh instructions. Only P5 calls refresh directly, after state 2 on restore. Next check which refresh outputs already come from the earlier common updater.
Clock refresh audit resolved late source selection at row +24/+25. Earlier routine uses existing source choice. Next trace other writers to those bytes, including common initialization.
Clock initialization checked across six SMUs. Fixed and indexed setters examined do not set rows 25/26 source bytes. Next check bulk copies and other aliases. See SMU_PSP_ANALYSIS.md.
Verified indexed source writer and three callers per build, correcting distinction between programming and readback. Clock refresh tests passed on six images.
Clock alias scan passed six images with positive controls. No direct copy found. P5 extra stores are to rows 3–6. See logs/xtensa/clock-alias.txt.
Extended existing clock_four audit with read side, masks and 27-selector literal coverage. Six bodies pass. No direct selector 25 connection.
Corrected mask branch parsing in four walks. 640 more pre-worker addresses each in C03/P5, no early handshake path. State matrix unchanged. See SMU_PSP_ANALYSIS.md.
Expanded pre-worker literal analysis to 0x01000000–0x03ffffff and compared normalized store windows. Results in startup-wide.txt and startup-diff.txt. Next focus on helper-mediated transactions.
Controller helper early codes 3, 4, fe match. Three extra C03 0xff sites outside initial walk need classification. No live access.
Classified three extra C03 requests as branches ending in a terminal wait across all six dispatchers. Likely system sleep control. Exclude from GPU wake candidates.
Mapped all four host probe offsets to P5 accesses and nine symmetric context pairs. See REGISTER_MAP.md. Zero initial words cannot stand in for a known-good capture.
Joint MMHUB fit exposes 0x80 dword conflict with assuming 2.3.0 throughout. Archived MM responses consistent across two records but unlinked to combined test. See REGISTER_MAP.md.
Linux v6.12 MMHUB 2.0.3 falls back to 2.0.0 headers. Shift test found two perfect 2.3 default fits. Default matches cannot determine an exact register map.
VM geometry independently fits GC 10.1 and MMHUB 2.0 reference bases across 72 candidate engines. Replayed dual poll log byte-identically. Global relocation now lower priority.
Resolved donor static Cyan bases from 14 ELF references. GC/MMHUB first segments agree with VM fit. Higher slots differ from BC. No matching 512 MiB 4700S GC readback.
Post-command-9 helper matched 267 normalized instructions, 31 input fields and 16 fixed destinations across six bodies. Bit 8 wait accepts all ones. See restore-bitfields.txt.
Packed reader analysis found 41 extra candidate P5 fields and no other resolved use of the shared 141 bits. One P5 condition selects float corrections. Next trace later consumers.
Mapped all 41 extra fields to four reader functions. Corrected later, callback 0x2aec8 reaches the fixed modulation store. Existing pre-worker log reproduced.
Corrected 0x2af02 label in code and reports. Four coefficients mapped to downstream calculation. Q1 0x2c44c also reaches both reported clock writers.
Q1 conditional fixed 0.8 override traced through 0x13444 to limit 0x13440 before later calibration fields. No live execution.

### GPU clock defaults, offline
Reproduced logs/xtensa/dfll-defaults.txt with scripts/dfll_defaults.py. Both C03 and P5 default the DXE GfxClkDfll field (+0x3cc) to 1. P5's serialized zero at 0x7f28 could change on table import. Runtime value unknown. Both default low masks leave bit 29 clear. The P5 Q1 slot 0x10 handler is absent in all five examined 4700S builds. No demonstrated activation path.

### DFLL consumers
Reproduced scripts/dfll_reads.py output in logs/xtensa/dfll-reads.txt. C03 loads 1 at 0x1b540 and stores it at 0x1b56a to active +0x3cc (0x354 + 0x78). All five 4700S images have a store and no identified direct byte load there. BC P5 has a store and six candidate loads, including the verified Q1 gate at 0x2c463. Linear literal tracking can miss aliases, wider loads and computed addresses or misattribute branch joins. This weakens the case for changing the default. No evidence of actual runtime clock activity.

### BC P5 Q1 command outcome
scripts/q1_clock_override.py verified against logs/xtensa/q1-latch.txt. Q1 0x10 sets RAM word 0x1886c before reply. The +0x3cc branch can later send command 0x11 via 0x2c404 (command 0x113b2a4, response 0x113b01c, wait for 0/1/2, local 0xfe if latch absent). Nonzero result at 0x2c56c clears the latch via 0x2c5b9. Other clears at 0x2b0c7 and 0x2c6fb. The epilogue at 0x2c5c2 rereads +0x3cc across a jump missed by the linear scan, so at least seven P5 reads. It writes 1 to 0x13364 if both field and latch pass. No inference of hardware readiness from initial reply or persistent marker. Other P5 reads gate a float path, alternate selector 25/26 handling, a byte table and command 0x13. Next check consumers and reset of 0x13364. No live tests.

### DFLL forward branch check and P5 flag lifetime
Reproduced logs/xtensa/dfll-cfg.txt and q1-latch.txt using scripts/dfll_cfg.py and scripts/q1_clock_override.py. Forward branch tracking recovers the missed seventh P5 load and an adjacent +0x3cd read at 0x2c49a. No loads of +0x3cc, +0x3cd or +0x44b found in five 4700S images including overlapping halfword/word accesses. Unbounded loop traversal generated spurious addresses by incrementing pointers beyond real loop bounds, so this pass excludes backward edges. Computed and indirect accesses remain unresolved.
P5 0x13364 has eight candidate reads, one set and two clear sites. 0x2b0ee clears alongside latch reset, 0x2b134 clears after selector refresh calls, 0x2b32c gates a command 0x14 with argument 2 via 0x2c814. Marker also influences the 0x2afb0 float store. This is software state used for clock management. No demonstrated direct trigger of the restore handshake or proof of physical CU health.

### BC P5 SMU and graphics RLC communication
Reproduced logs/xtensa/rlc-interface.txt via scripts/rlc_interface.py. Applying 0x1128000 + 4 × GC register index from sources/gc_10_1_0_offset.h gives a consistent mailbox layout. SMU_RLC_RESPONSE 0x113b01c, RLC_SMU_COMMAND 0x113b2a4, ARGUMENT_1/2/3 0x113b2ac/2b0/394 (same 0x113b prefix), RLC_SMU_MESSAGE 0x113b1d8, SAFE_MODE 0x113b024. SMU-side addresses only.
Raw direct-call decoding across P5 agrees with disassembly. Ten calls target 0x2c404, none target the two-argument variant 0x2c3ac and neither has an exact 32-bit pointer. Indirect or computed references unresolved. Calibration sends command 0x18 with 415 then 585, takes bits 0–9 and 16–25 of MESSAGE into 0x13398/9c then 0x1339a/9e and clears MESSAGE each time. Units unknown. The forward pointer scan found no corresponding direct accesses to these ten named interface registers in five 4700S primary images. This identifies a dependency on graphics-side cooperation for BC calibration, without establishing the first cold-start step or physical state of 4700S. No hardware access.

### Calibration fallback and limits of the startup hypothesis
scripts/q1_clock_override.py and scripts/dfll_coeff_refs.py, logs/xtensa/q1-latch.txt and dfll-coeff-refs.txt. P5 0x2c8dc skips fitting when converted plane samples +0x1e4 and +0x1e0 are equal. Otherwise two RLC reply differences divided by that sample difference supply slopes. It sets 0x13395 on reaching 0x2ca8d and sets 0x13394 only if both slopes are positive. Neither is the earlier Q1 latch.
Functions 0x2cc50 and 0x2cca4 first return a shared nonzero override if present (Q3 0x65/66 set/clear it, both null across five 4700S images). Otherwise they use slope*x+intercept with 0x13394 set or 1024*x/1.8 without it, truncate and subtract the word at 0x133f8 only if smaller than the result. Both feed command 0x13 argument preparation in 0x2c630. These fallbacks reduce the evidence for mandatory calibration. The command still depends on the RLC interface. No proof of cold startup, units or hardware execution.

### Which handshake can Linux skip?
scripts/rlc_boot_order.py reproduces logs/xtensa/rlc-boot-order.txt. Archived BC journal lines 6/12/33/34/107 show 13FE, PSP 11.0.8, SMU 88.6.0 and later GFX ring assignment. Robin3 matches this reported version, with no byte identity claim for running firmware. Its 0x2c0c4 sender has the same command/response bases, 33-byte transfer sequence and ten raw CALL8 sites as P5 at 0x2c404. First MESSAGE extraction also matches.
Linux 7.3.5 and 7.3.6 GFX10 non-VF non-autoload flow prepares GC registers before RLC resume and CP resume. RLC start conditionally suppresses RLC-initiated GFXOFF messaging via RLC_PG_CNTL bit 23 when PP_GFXOFF_MASK is absent. This is separate from SMU-initiated RLC calibration and from 0x0100b034 in the BC restore code. The archived 6.19.10 PSP source clears autoload_supported for 11.0.8. Source versions differ and the journal does not prove which branch or feature mask ran. Suppressing GFXOFF still requires working GC reads and writes, so this path cannot explain how to obtain first register access. No hardware changes.

### First graphics access along direct SMU paths
scripts/first_gc_access.py reproduces logs/xtensa/first-gc-access.txt. Matched direct calls and returns, treating fatal 0x1b78 as terminal and resolving 0x2ce1 via 0xd68. Stop each branch at the first literal-derived load/store in [0x1128000,0x1150000). Across P5 restore 0x2a184 and Q3.1b wrapper 0x2a958 the sole first candidate is 0x2a9f3 writing RLC_GTS_OFFSET_LSB (0x113ede4), followed by high word 0x2a9f9. Both roots have paths that skip access, no unresolved direct edges before the boundary. The event root has additional unresolved edges. The earlier handshake is outside this GC window. No direct in-window read validating the graphics response before the timestamp write was identified. The five 4700S preparation routines have no such first candidate. Their five recognized GC accesses per image include semaphore and RM control operations, disconnected from ordinary direct mailbox paths. This analysis excludes computed addresses, other apertures, caller-supplied pointers, asynchronous events and unlisted instructions. It cannot establish cold boot ordering or that a store took effect.

### Paired bit change at SMU-local 0x0115abf0
Verified scripts/restore_sideband.py against logs/xtensa/restore-sideband.txt. BC P5 0x2a137 passes (1,1) after requesting state 0, and 0x2a289 passes (1,0) after the bit-1 wait at 0x0100b034 and before the timestamp store. Helper 0x1f678 ORs 2 or ANDs 0xfffffffd respectively (only bit 1 cleared). Robin3 helper 0x1f498 matches, with calls at 0x29df7 and 0x29f49. In all five 4700S images raw CALL8 and decoded lists agree on the set call only for bit 1. Bits 3 and 4 retain both directions. No exact helper pointers. Important caveat — all builds also have two whole-word stores with apparent sources 1 and 0 (C03 0x2b8ff and 0x2bbba). Either could clear bit 1 on normal storage. Source assignments are linear candidates. Register function, actual hardware semantics, path timing and runtime state unknown. A restoration difference alone cannot establish a cold-boot requirement. No live access.

### Whole-word stores are separate from graphics restore
Rechecked scripts/restore_sideband.py and scripts/first_gc_access.py against logs/xtensa/{restore-sideband,first-gc-access}.txt. With only the two whole-word writes to 0x0115abf0 as stopping points, no direct restore graph reaches either, across six images. The matched-call walk found no unresolved edges on those roots under its fatal-path and callback assumptions. C03 callbacks 0x2b694 and 0x2b93c point to separate routines at 0x2b740 and 0x2b958. Their respective writes of 1 and 0 mirror to byte 3 of context 0x8ac8. The second callback requires both bytes 0 and 3. In all six images the callback pointers occur at context +0x3c and -0x208. On all five 4700S images the two nearby byte-0 writers appear in feature callback slot 22 (CPUOFF in sources/linux-v6.18-smu/smu_v11_8_pmfw.h). P5 has return-1 stubs there and no aligned pointers to those two writer counterparts. This supports a separate CPU power transition explanation. Asynchronous tasks could still affect the same word. Neither the register name nor the function of bit 1 is established.

### Neighbor bits do not certify a state change
Reproduced scripts/restore_sideband.py and logs/xtensa/restore-sideband.txt on all six SMU images. Q2 slots 0x14, 0x15, 0x21 select paired routines. P5 0x2d270/2bc request state 3, 0x2d308/35c request 0. Status comes from bits 9–8 of 0x02180108 or 0x02580108 respectively. Already matching status skips the helper. Otherwise P5 poll 0x2d3b0 starts its counter at zero, increments after sampling and retries while count <= 5, up to six samples. Zero result takes an extra store path (+0x150 from each block base) then rejoins the same bit update as a match, subject to return from intervening routines. Both outcomes can reach the same Q2 reply. Thus bits 3/4 of 0x0115abf0 cannot alone prove the requested state was achieved. Bit 1 uses the same helper but its BC restore caller has a separate unbounded level wait. Do not extrapolate a retry limit to that path. No verified Cyan name for this register or evidence that changing bit 1 alone starts graphics. Offline only.

### Reverse-transition mask correction and handshake reset
scripts/reverse_transition.py reproduces logs/xtensa/reverse-transition.txt. Checked the raw asymmetric MOVI.N layout against the local Ghidra XtensaMain.sinc and XtensaInstructions.sinc and all six decoded listings. P5 0x1f699 loads -1, so XOR with 2 gives 0xfffffffd. The earlier upper-bit claim was incorrect. Also 0x1138 returns -1 on unready entry, distinct from a normal low-16-bit response of 255. The narrow immediate rule does not apply to ordinary MOVI.
P5 has three literal-derived stores to 0x0100b034, using OR 1 once and OR 4 twice. Five 4700S images each show only the OR 4 pair. No explicit acknowledgment clear found here. Reverse transitions do clear bits on separate 0x01d80c14 and 0x01d80814 controls. Hardware reset, read/write side effects and other agents remain unknown. A high bit 1 on first read cannot establish a fresh response.

### Restoration context versus initial power-on
scripts/p5_snapshot_defaults.py maps 62 of 63 paired words using both GC10.1 segments and the archived 6.19.10 headers. 41 reference defaults equal zero, 21 differ from the all-zero serialized slots, one unresolved. These include GCEA and GUS link credits and DRAM address decoding. Generic defaults are comparison values only. Neither live targets nor valid replacement data can be inferred from them.
Expanded scripts/first_gc_access.py to include named segment-0 registers. On P5 the first identified direct GC access within restore remains the timestamp store. The broader event 7 graph also admits a GCEA_DRAM_WR_LAZY read at 0x2e55c. Removing the state-2 skip edge at 0x1c571 in the in-memory graph eliminates this path before restore. The downstream call at 0x1c5e3 is gated by feature 5 (FCLK_DPM in the Cyan header) and a nonzero byte. At 0x1e574 the helper can adjust request accumulation threshold and timeout fields, preserving other bits via 0xfffc0fff and 0xf80fffff. This looks like tuning when state 2 is already assumed. No demonstration of first access from a powered-down state. Indirect edges remain unresolved. Outputs in logs/xtensa/p5-snapshot-defaults.txt and first-gc-access.txt.

### Sensitivity to preexisting GPU values
Ran .venv/bin/python scripts/gop_seed_snapshot.py with an optional initial register map in gop_compare_commands.py. Rechecked gop_first_gc.py. See logs/xtensa/gop-seed-snapshot.txt. Same embedded ATOM image, synthetic responsive PCI model, two UEFI interpreters (C03 and Robin5), short and extended execution windows. All 299 initial operations and the filtered 63-position traces match between platforms per seed. Extended 2445-operation traces differ outside the set starting at index 299. Of 52 positions written, eight read the initial value first. Six final writes differ with the 62 header defaults versus zero, eight with all 63 initialized to ones. The access order is stable. Of 21 nonzero reference defaults only 0xa61c (GCMC_VM_MX_L1_TLB_CNTL) was untouched. The seeded ones accept subsequent writes, unlike a permanently unresponsive bus. This shows some address decoder and arbitration values depend on earlier state. It cannot prove the hardware accepts writes or that these defaults apply to Cyan.

### Archived module versus 11 omitted GOP positions
Reproduced logs/xtensa/donor-snapshot-gap.txt using .venv/bin/python scripts/donor_snapshot_gap.py. Compared C03 native synthetic replay with disassembly/cyan-donor-aperture.asm in the saved module (SHA-256 b2a45a000618edd4151488d9f5673e8280e5374bc5b9e286de41bc65eac5e260). The normal non-VF path adds GC dword indices 0x1724/23/22 for AGP base/bottom/top. It then reads 0x1727 and writes (old & 0xffffc7df) | 0x1859. Output at byte 0xa61c depends on preserved bits 0xffffc786. Header default 0x501 yields 0x1d59. Zero gives 0x1859. Hypothetical all ones gives 0xffffdfdf. No 0xa61c readback inferred. This occurs after the earlier framebuffer-location dependency. The other seven omissions (two address normalization words, five GUS credit words) have zero GC10.1 reference defaults and no matching immediate in this aperture slice. Other code paths and actual silicon values remain open. No module loaded.

### DF selector versus advertised GPU memory size
Ran .venv/bin/python scripts/gop_df_size.py > logs/xtensa/gop-df-size.txt. All 15 paired Robin5 and C03 native simulations agree in the initial window. For 32, 256, 512, 1024 and 2048 MiB the sequence stays fixed within each DF case. Selector 0x100111 returning zero skips both address normalization pairs (299 operations). One and all ones both produce four writes (305 operations including indirect selectors), copying even an invalid-looking all-ones first value. The second selector stays zero. Size changes six mapping destinations plus the size read. The model varies only advertised size, so actual firmware changes to DF during memory setup remain outside this test. Seeing these writes alone would not demonstrate valid DF data or a responsive graphics core.

### Explicit PCI protocol failures in native GOP replay
Run .venv/bin/python scripts/gop_device_error.py (logs/xtensa/gop-device-error.txt). The optional fail_io callback returns EFI_DEVICE_ERROR without populating read buffers or committing writes at modeled byte addresses 0xa000 through 0xafff. C03 and Robin5 each reach the same checkpoint with flag and AL both 1 and identical operation order relative to their own controls (2445 attempts), even with all 12 reads and 46 writes in that range failed. Five subsequent or attempted write values differ from control including 0x6a188 outside the range. Successful all-ones reads with discarded writes instead change 12 attempted values. This checkpoint cannot certify graphics access. Other ranges, the synthetic framebuffer and control services remain responsive. This does not establish how real PCI errors are delivered or whether this path ran on the 4700S.

### Framebuffer copy under PCI errors
Reproduced logs/xtensa/gop-fb-errors.txt with .venv/bin/python scripts/gop_fb_errors.py. Twelve runs across C03 and Robin5, synthetic 256 MiB window, BC VFCT-derived test payload. All 0xa000–0xafff transactions fail with EFI_DEVICE_ERROR. Failing the first framebuffer read keeps the embedded table pair. If only the initial probe succeeds, the copy attempts all 512 words and repeats the header across 2048 bytes (1535 bytes differ from input). If 17 reads succeed including the probe, 496 subsequent failures still yield an exact match because the last successful word and remaining source are zero. Verified last-word repetition at all tested cutoffs with untouched error buffers. Writes excluding index port zero match the successful framebuffer control through the checkpoint. A matching table therefore cannot establish a full memory transfer. This tests a software model and does not diagnose physical RAM or establish that a failed read really leaves the buffer intact.

### Isolating archived all-ones addresses in both native interpreters
Ran .venv/bin/python scripts/gop_archive_overlap.py (logs/xtensa/gop-archive-overlap.txt). Pooled two distinct C03 captures for a sensitivity test at 256 MiB with MMHUB offset 0x460. Across 14 native runs the two GRBM status addresses never appear, and the offset at 0xa5ac is write-only in this window. Only the readbacks at events 59 and 60 matter among these five. Both stuck high give attempted values 0x460 instead of 0x46f at 0xa5d8 and 0x6a188. Base alone produces 0xf870 and top alone 0xffff105f. No order or flag change. Equal failed values cancel in the difference calculation and conceal a larger error than either isolated failure. This does not establish that the real 4700S executed these writes or that 0x6a188 retained them.

### Scope of the two failed-readback limits
Run .venv/bin/python scripts/local_memory_limits.py (logs/xtensa/local-memory-limits.txt). The GC10.1 and MMHUB2 maps using BC segment bases place VM_LOCAL_HBM_ADDRESS_END at 0xa5d8 and 0x6a188, both 20-bit fields. Separate FB_LOCATION_TOP words are at 0xa604 and 0x6a1b4. Four archived Linux source files contain no symbolic END reference and 100 gfxhub_v2, mmhub_v2 and gmc_v10 functions in the archived module contain no matching explicit hexadecimal byte or dword operand, relative or absolute. Indirect tables and calculated addresses remain possible. Linux v6.12 gmc_v10_0.c lines 675–727 instead queries framebuffer location, offset and size. The paired archive has MMHUB FB_LOCATION_TOP but lacks the local END measurement. The simulation shows a potential GPU-side range issue only. It does not show a changed UEFI CPU memory map or explain GRUB's failure before Linux loads.

### Counterfactual placement with loader allocations removed
scripts/efi_low_fit.py extracts the archived Fedora kernel, verifies the SSD hash and checks eight low free intervals against the photo total (23,540 pages). See logs/efi-low-fit.txt. Even granting the whole span from 0x04001000 up to 0x05a01000 as free, covering the loader allocations, leaves the best 2 MiB aligned window at 46 MiB, short by 28,229,632 bytes. Extending that span through the major Boot Services Data allocation to 0x09e02000 would allow a fit. This last case illustrates sensitivity only. Boot Services Data is in use and must not be reclaimed manually. The actual GRUB map may differ. This supports low RAM fragmentation during the earlier GRUB failure and cannot explain the later no-video state.

### Stored boot order during recovery
scripts/efi_boot_history.py resolves NVAR global GUID slot 6, follows relative links for valid named boot records and checks EFI device path endings. See logs/efi-boot-history.txt. Both read1.bin and AFTER.ROM list 4,1,0,3 with Fedora 4 and 1 active. Both NOW captures list 4,0,1,3 with only ADATA partition 1 active. Fedora 1 and 3 and Windows 0 have clear load-option active bits. No active BootNext found in this encoding. This can affect automatic OS selection after POST, especially with removable media or the SSD disconnected. It does not show which option ran, establish the state after the final flash, or explain loss of firmware video. If setup is accessible with the SSD attached, check whether Fedora is listed and try the one-time boot menu before any firmware intervention.

### Recovery boot path identities
Extended scripts/efi_boot_history.py and regenerated logs/efi-boot-history.txt. The two active Fedora options in read1 and AFTER share GPT partition 823e7726-8727-4f60-9e39-7f710ade8bcd (1,228,800 sectors). Boot0004 targeted SHIM.EFI and Boot0001 targeted SHIMX64.EFI under EFI/FEDORA. In both NOW images Boot0001 preserves its original path byte for byte after a 24-byte vendor path and terminator also seen on Windows. Boot0003 preserves a different partition and was inactive even before recovery. The active Boot0004 now contains MBR signature 0x1b12ffeb and starts at sector 2048, consistent with the photographed recovery stick. If firmware video returns, the first partition to check for EFI/FEDORA/SHIMX64.EFI is the 1,228,800-sector GPT target. No independent current SSD partition inventory or proof of loader presence. The archive alone cannot determine why the firmware changed these entries.

### Console and Setup changes in the recovery captures
Extracted board-stock.bin.dump module 46 Setup PE32 with tools/ifrextractor-target/release/ifrextractor into disassembly/board-stock-setup.bin.0.0.en-US.uefi.ifr.txt. scripts/efi_console_history.py checks the Setup GUID and follows linked NVAR updates. See logs/efi-console-history.txt. The 62-byte ConOut record at 0x8386 matches across read1, AFTER and both NOW files. Of 405 effective Setup bytes only offsets 0x16d, 0x16f and 0x175 changed between AFTER and NOW. Board IFR labels them Boot Option #1, #2 and #5. The earlier raw 1,660 changed bytes attributed to Setup include historical copies. No changed video selection in these records. This does not verify actual PCI video initialization or the state after the last flash.

### Independent NVRAM evidence for the low memory placement
scripts/efi_memory_history.py decodes two adjacent linked variable chains (logs/efi-memory-history.txt). read1 and AFTER have identical four-record histories. NOW1 and NOW2 append a fifth pair at 0xd557 and 0xd571. Interpreting NBMemoryLength as two 64-bit byte counts gives low 2031 → 207 MiB and high 13824 → 14323 MiB. The low count fell by 1824 MiB while high grew by 499 MiB. These counts do not measure free pages. Adding 1 MiB to the low length matches the observed 208 MiB boundary. The high count equals 0x37f300 EFI pages exactly.

Interpreting the 40-byte AmiMemInfo payload as two 32-bit and four 64-bit little-endian fields gives a final pair history consistent with 256 MiB high, 512 MiB high, 256 MiB high, then 512 MiB low at 0x51000000. The last record also contains 0x72000000 and 0x0e000000, matching the model's separate 224 MiB fragment, plus 4 GiB and the exact high length. The earlier 512 MiB high case still had 2031 MiB low. This comparison implicates placement more strongly than size alone. Layout semantics inferred from numbers, no proof the 224 MiB was usable or that the GPU ever accessed the reservation. These are stored histories, not current chip measurements.

### Which direction memory information flows
scripts/efi_memory_users.py confirms the same two GUIDs in stock MemDetect, stock NbDxe and all four NVAR snapshots. In disassembly/stock-nbdxe.asm the NBMemoryLength code copies the name at 0xa53 and walks resource descriptors at 0xaf5. It adds lengths for type-zero resources starting at or above 1 MiB, accumulating a separate low subtotal for starts below 4 GiB. At 0xb27 it subtracts low from total to form high. Runtime services +0x48 and +0x58 compare and update the variable. AmiMemInfo uses those services at the sequences around 0x880 and 0x967.

In disassembly/stock-memdetect.asm (IA32 TE file base 0x09e130b0), the GetBootMode comparison at 0x09e13300 skips the 40-byte AmiMemInfo read unless mode is 0x11 (S3 resume, PiBootMode.h in SOURCES.md). That resume path calls 0x09e135f1, which attempts to use NBMemoryLength after a separate resume-data check. Ordinary startup branches to 0x09e1336f. These records corroborate the resource layout and have a resume role. No evidence here that clearing them would change cold-start allocation or repair video. Stock static trace, no measurement of the failing board's boot mode.

### Independent check of descriptor order via NbDxe
scripts/nbdxe_meminfo.py emulates stock x64 NbDxe from RVA 0x896 or 0x98a to 0x95b before variable writes. See logs/nbdxe-meminfo.txt. The 40-byte record retains the last type-1 range below 4 GiB, the last type-1 range starting at or above 4 GiB and the last type-2 range. The modeled 16 MiB gap uses a synthetic ignored type 4. In all 240 permutations and initial conditions (empty or preceding saved record), the NOW payload matches exactly when the 224 MiB fragment follows the 1296 MiB main region, 60 of 120 orders per condition. Reversing those two changes the first pair to zero and 0x51000000. This independently favors the ordering that produced the short low descriptor in the earlier MemDetect model if the phases shared ordering. The stored 224 MiB is a fragment length, not total available RAM. No proof of the complete descriptor list, actual gap type or GPU use.

### Cross-phase test of the same memory handoff
Ran scripts/pei_dxe_order.py and verified logs/pei-dxe-order.txt. Stock MemDetect is byte-identical at 0xe130b0 in read1, AFTER and both NOW captures. MemDetect 0x09e136b5 and NbDxe 0x846 compare the same GUID 1bce3d14-a5fe-4a0b-9a8d-69ca5d9838d3. In Unicorn, the IA32 loop from 0x09e13380 to the call at 0x09e13444 and x64 DXE update loop agree on the low length and GPU reservation for all 120 modeled orders. Only the 60 orders selecting 224 MiB at 1824 MiB reproduce the NOW payload. The early loop at 0x09e133de keeps length alone. A later fragment can therefore supply a size without its base. This explains the 208 MiB upper boundary after the separate 16 MiB deduction. High-memory publication was stubbed in emulation. This assumes unchanged descriptors between phases and cannot establish the exact list or prove that a board currently reaches either stage.

### MemDetect across the archived families
scripts/memdetect_family.py checks TE headers and relocation targets and subtracts the image base only from declared HIGHLOW references, zeroing the base header in memory. All 19 copies from the board backup, six public 4700S images and twelve BC-family archive entries normalize to the same full 4832-byte module (SHA-256 fc13fbccf8e3622d21f05c64a0f35663f5b9bf6a3b75ccbf5c111feb9b1f40a6). Two 4800S copies differ as whole modules but contain the identical 125-byte loop at TE offset 0x31f versus 0x317. See logs/memdetect-family.txt. Archive entries include duplicate code. The BC firmware supplies no alternate split-memory selection algorithm in this module. The input ranges, their order and the actual boot path still matter. No image was modified on disk.

### Native producer to both consumers
scripts/hob_family.py normalizes relocations. The seven 4700S and twelve BC archive copies of AmdMemoryHobInfoPeim differ after normalization only at TE 0x58–59 (.data virtual size 0x3fc versus 0x400). The two 4800S copies form another group. See logs/hob-family.txt and disassembly/stock-memory-hob.asm.

scripts/hob_producer.py starts after the external provider call at 0x09e4681d (interface +0x44) and runs the stock loop from 0x09e4683b to 0x09e46fcb with debug printing stubbed. Synthetic reservations in MiB are [1296,1808), [1808,1824), [2048,4096) with end of memory 18419. Input types 0 through 3 produce output types 2 through 5. The loop inserts ordinary RAM gaps in address order for these sorted inputs. Feeding its six generated rows into both earlier emulators reproduces the exact NOW AmiMemInfo payload and 224 MiB selection for all nine nonzero gap/hole type pairs. See logs/hob-producer.txt. The model now generates the relevant order without manually ordering output rows. This does not identify the actual upstream provider inputs or prove the GPU used the reservation. Next trace the interface located via GUID at 0x09e47bc4.

### Reservation input boundary
scripts/apob_memory_provider.py and disassembly/stock-memam4.asm identify AmdMemAm4Pei as the provider. At 0x09e2765b and 0x09e27677 it binds GUID e54e6e84-020b-4081-8156-37e9c62c1ed6 and interface slot +0x44. Handler 0x09e274ee requests APOB (9,9), then returns the 64-bit end at record +0x30, count +0x38 and copied descriptors at +0x40. Emulation stubs lookup and allocation. Two forward and reversed synthetic lists retained their order. The provider, HOB builder and DXE loop together reproduce all 40 bytes of three historical AmiMemInfo records with sorted synthetic reservations for high 256, high 512 and low 512 MiB. MemDetect selects 2048, 2048 and 224 MiB respectively. See logs/apob-memory-provider.txt. The inputs were constructed from the expected ranges, so these matches validate the data flow without identifying unique actual inputs. The provider copies placement. Its origin lies upstream of the APOB lookup.

### ABL3 to ABL4 memory record
scripts/abl_reservation_copy.py and logs/abl/reservation-copy.txt trace C0A. ABL3 0x6f98 requests handle 0xa03a. Embedded strings 0x7340–0x73e4 identify AMD_MEM_MAP_HANDLE, TopOfSystemMemory, NumberOfHoles and MMIO. At 0x6fe6 it stores top and count. When the flag at stack +0x244 bit 0 is set, 0x700c–0x7038 forms a type 1 MMIO hole using the top byte for a 16 MiB unit base, ending at 4 GiB. Thus earlier synthetic type 2 for the 2–4 GiB gap should be replaced by type 1 for this branch. ABL4 0x796a separately looks up A03A and 0x799a tests type 1.

ABL4 0x47a requests the same handle. Unicorn replay from 0x494 through the call boundary 0x4ee with a synthetic instance-zero helper confirms (9,9,0,0x130) and byte-preserving payload copies to stack +0x30 for three synthetic inputs. The first descriptor at payload +0x10 lines up with record +0x40 on the PEI side. This identifies the map handoff, not the writer that inserts UMA. No actual APOB payload sampled.
Rechecked scripts/apob_memory_provider.py with MMIO type 1 and synthetic gap type 2. All three archived payloads still matched.

### Located the GPU address calculation in ABL3
scripts/abl3_map_trace.py generates disassembly/abl3-map.txt. C0A 0x7148 sets the map entry type to zero. The call at 0x7172 passes top, low ceiling, reserved length, requested size and two output pointers into 0xd248. Stores at 0x717a and 0x7188 write size and returned base. The routine tests configuration byte +0xf and uses the alignment helper at 0x7f5c with field +0x10. With a nonzero reserved length and high placement selected, the candidate before alignment is top minus reserved length minus 16 MiB minus size. The observed low branch uses low ceiling minus 16 MiB minus size. An additional output gives the companion boundary.

scripts/abl3_uma_placement.py replays ARM code with logging stubbed. All 19 archived ABL3 entries including duplicates (C03 0xd0bc, C0A 0xd248, Robin5 0xdfa0) pass three comparisons to NOW1.ROM. Synthetic inputs in MiB are top 18419, low ceiling 1824, reserved 227 and alignment field 0xffffff. Low 512 gives 1296, high 512 gives 17664, high 256 gives 17920. Changing alignment to zero moves low 512 to 1024 and high 512 to 17408. See logs/abl/uma-placement.txt. Inputs are inferred from recorded boundaries, not captured caller values. The equivalent results do not imply shared defaults or a working GPU. Next trace how the caller obtains the low ceiling and alignment.

### Correction to low ceiling and alignment assumptions
scripts/abl3_map_trace.py and scripts/abl3_uma_placement.py, logs/abl/uma-placement.txt. The earlier inferred 1824 MiB ceiling and 0xffffff alignment can reproduce the outputs but have weaker support. C0A ABL3 0x5144 queries 0x715 for +0xf, 0x51d0 queries 0x716 for +0x10, and 0x524c sets the default low boundary to 0x8000 in 64 KiB units before an optional 0x302 override. 0x5cb6–0x5d1c enforces 256 MiB granularity, inconsistent with a direct 1824 MiB setting there. Both APCB copies in all five saved images have 0xfff100 at 0xab1229 and 0xab12d5. The preceding 0x715 bytes switch from 1 to 0 between read1 and AFTER.

For 512 MiB low placement, 2048 minus 16 minus 512 gives 1520 MiB (0x5f000000). The native mask clears 0x0e000000, yielding 0x51000000. Masking the companion 0x7f000000 yields 0x71000000. ABL3 0x7214 assigns the 16 MiB MP3 entry type 3. Thus the 224 MiB fragment follows alignment. The default ceiling and actual mask reproduce all three address pairs on all 19 archived entries. High inputs remain inferred. No runtime configuration capture or GPU access established.

### Native ordering and correction of the 227 MiB assumption
Run .venv/bin/python scripts/abl3_native_order.py. Logs in logs/abl/native-order.txt. The earlier 18419 MiB top and 227 MiB reserved input were fitting assumptions. The C0A ABL3 instructions at 0x6fce–0x6fe6 generate a 256 MiB aligned top. With a synthetic last map limit 0x47000 and two map rows they produce 18432 MiB. Constants 128, 64 and 16 at 0x6442–0x6474 accumulated by 0x6950 in 64 KiB units give 13 MiB. The native count loop gives four entries. With the earlier default ceiling and board alignment, executing 0x7002 through 0x77a0 including native swaps produces UMA, MP3, MMIO, final 13 MiB reservation for low placement. High placement produces MMIO, UMA, MP3, final reservation.

Feeding the four rows directly into HOB construction then NbDxe reproduces the 40 saved bytes for each of the three configurations. Dropping the fourth fails all three controls. In high placement the 227 MiB is ordinary type-1 space between MP3 and the top reservation. NbDxe retains only the last high pair in AmiMemInfo, so that variable alone cannot establish Linux availability. This is discontinuous ARM block replay with synthetic map fields, skipped hardware programming, mocked logging and allocation, and emulated x86 consumers. It does not show real GPU access.

### Why the 227 MiB high fragment disappears
scripts/pei_high_instances.py joins the native ABL3 output and HOB builder to the real IA32 MemDetect publisher and CpuPei consumer with mocked allocation, PPI and resource creation services. Logs in logs/pei-high-instances.txt. CpuPei matches all four recovery snapshots. MemDetect publishes two high ranges for high 256 and high 512. Stock CpuPei 0x09e0ed32–0x09e0ed6a requests only instance zero and calls 0x09e0fa66 once on success. High 512 creates the 4096–17664 MiB range matching the archived 4700S E820 excerpt. Reversing the supplied rows causes only the 227 MiB range to be published instead. Low 512 has just one high instance. This reproduces the earlier agent's reported omission with upstream-generated descriptors and a reverse-order control. The journal excerpt is partial and cannot exclude later recovery of the fragment by another path. This issue concerns system RAM reporting and does not establish a GPU activation mechanism.

### Does removing the GPU entry recover CPU memory?
scripts/pei_shared_map.py passes full synthetic native ABL3-derived rows through the graphics PEI descriptor loop, then MemDetect and NbDxe with the same modified rows. See final 138 lines of logs/pei-shared-map.txt. Across 23 archived code samples, three maps and both simulated gate values, the low length and first 24 AmiMemInfo bytes never change with the gate. The unmodified 4700S modules use PCD token 0x4b and BC-family modules use 0x82. With the token returning zero they clear the GPU entry base and length in place. The four modified recovery copies retain it for either value. With the low 512 MiB map all cases still select 224 MiB because clearing the GPU entry does not merge ordinary RAM descriptors. Therefore restoring only the graphics PEI branch would not fix this modeled failure with unchanged ABL placement. The saved GPU pair is consistent with the modified branch and does not establish which token value was returned or whether the core ran. External calls stubbed. Assumes consumers share this list, no intervening reconstruction.

### Cross-family defaults and archived handoff replay
scripts/pcd_family_policy.py checks initialized database length against the raw section and reads the operand at each of four consumer signatures. logs/pcd-family-policy.txt shows all six 4700S images default to zero (0x4b), all twelve BC images including derivatives to one (0x82). These are archive counts, not independent boards. The two 4800S images fail the same module/signature search and remain unclassified. Defaults may change at runtime.

scripts/pcd_uma_handoff.py and logs/pcd-archive-handoff.txt cover 16 baseline cases and 20 archive replays. The stock 288-byte window matches C0A. Each of four modified copies differs only at relative byte 82. With the same C0A PCD services and policy zero, stock skips Set64 and DXE reads zero. All four modified windows successfully publish token 0x4c at 0x46ffff800 for high 256 or 0x70fff800 for low 512, exactly matching stock with policy one. Both layouts were supplied to each window as controls. This rules out a missing handoff in this isolated path under the supplied conditions. The edit can mimic one consumer while leaving the shared flag zero. No actual boot, other consumers, or GPU activity is inferred.

### Archived Base and PCIe policy replay
scripts/pcd_archive_pair.py, logs/pcd-archive-pair.txt. The five recovery images yielded 30 paired runs through C0A PcdPeim Get8 with synthetic shared values 0 and 1 and three incoming ESI patterns. External table and PCIe calls were intercepted before execution. The archived Base edit removes SETE CL at text +0x992 (TE +0xa32). It prevents adding bit 0 to all three table arguments, though it cannot clear an existing one. Independent execution of Base text +0x8ba through +0x945 on each image produced 512 distinct masks over every Boolean combination of nine input bytes, none setting bit 0. This assumes BL zero as established in the prologue and intervening calls preserving ESI. Seed 1 was a stress control.

With policy zero all four edited copies therefore model the policy-one Base and GFX decisions while PCIe still skips both calls. Policy one requests masks at 0x1012349c and 0x101234d0 in all copies. Related Linux maps suggest PCIe capability controls. No evidence that either starts shaders, that the shared byte stayed zero live, or that hardware accepted any request. This narrows the difference between local edits and the shared policy without assigning a cause to the black screen.

### PCIe policy through native read-modify-write
scripts/pcie_policy_effect.py runs the actual caller after Get8 and its RMW helper from each of 18 extracted 4700S and BC-family PCIe TE images, mocking hardware read/write boundaries. logs/pcie-policy-effect.txt covers 1,224 runs (zero and one policy, each with zero, all ones and each one-hot starting word). With zero there is no write, including no clear. With one the two outputs equal old OR 4 at 0x1012349c and old OR 0x20000 at 0x101234d0. Thus a pre-set pair gives identical final values under both policies assuming ordinary storage semantics. The reviewed Base masks 0x80000000 and 0xb8043e00/0x100 are disjoint from these bits. No observed ACS capability record in logs/pci.txt or the local SSD snapshot text establishes actual initial or final values. Mapping remains conditional on NBIO compatibility. The earlier 2,560 cases concern Base flag construction only. PCIe calls were separately checked in 30 paired runs.

### Command 5 input with native getters
scripts/dxe_feature_submission.py and logs/dxe-feature-submission.txt. Across 18 images the SMU DXE callback executes from the first feature token load to the command 5 call boundary with each image's native PcdDxe Get32/Get8/GetBool, initialized PEI and DXE databases and zero tails. Simulated mode 0, clock 1750, zero comparison registers, mocked PCD locator, TPL, platform and diagnostic services. In all 36 default-word cases the first two arguments are zero whether the controller byte is zero or one. This supersedes the earlier Robin5 0x01010101 raw-window inference. In 36 sensitivity controls with first word seeded to 0x460, policy zero produces 0x420 and policy one retains 0x460. The controller byte cannot create a missing feature request on this path. This comparison stops before submission and excludes earlier runtime database writers. The working BC shares these zero defaults, so they cannot alone explain the 4700S failure.

### BC-250 firmware names its own feature bit 6
scripts/dxe_feature_sites.py scans 569 distinct x64 PE32 hash/token-pair combinations across 18 images. logs/dxe-feature-sites.txt records 36 immediate ECX/EDX candidates followed by a call or jump within 56 bytes. The indirect calls are getter-shaped (+0x18). No direct Set32 identified. Raw byte matching can misidentify unrelated constants and misses computed tokens, table-driven setters and other argument encodings.

BC CbsSetupDxe reads 0x152 and 0x106 at 0x4eb1 and 0x4ec0. scripts/cbs_feature_labels.py executes the following switch on Robin5 with action 2, input byte 15 and intercepted string copies. logs/cbs-feature-labels.txt shows 33 questions times 65 inputs. First 32 depend individually on first-word bits 0–31. Question 0x7046 labels bit 6 FEATURE_GFX_DPM_MASK. Bit 12 is FEATURE_KEY_RM_MASK and 29 is FEATURE_DFLL_BTC_CALIBRATION_MASK. All twelve BC copies share switch bytes. This is BC help text only. It does not show runtime enablement or establish 4700S names.

Question 0x7060 never changes. MOV ESI,EAX at 0x4eb9 zero-extends the low word. The dispatch overwrites the second getter result and 0x58b8 tests RSI against 1 shifted left 32. Hence that help string cannot report a set high-word bit here. The actual command sender loads both words separately.

### From Robin5 setup controls to serialized records
scripts/cbs_feature_records.py and logs/cbs-feature-records.txt link the 33 question IDs 0x7040–0x7060 in IFR store 0x5000 to offsets 0x69e–0x6be and record keys 0x132c–0x134c. In particular GFX DPM 0x7046 uses 0x6a4 and key 0x1332. Its options encode 0, 1 and 15 with 15 the default. Seven TE copies of the serializer each reproduced the entire sequence with three distinct tagged input buffers and zeroed destination. This confirms value transport within the builder only. It does not show a downstream consumer ever receives it.

Individually varying each byte through 0, 1 and 15 in the real Robin5 GFX PEI setup callback leaves all 51 captured PCD requests unchanged in 99 tests. This contrasts with the controller selector at 0x25d. The separate SMU PEI and CbsBase paths still warrant checking. p5_setup_pcd.py now guards standalone tests for reuse and passed again. All execution isolated in Unicorn.

### Robin5 full CBS dispatcher test
scripts/cbs_inv_dispatch.py and logs/cbs-inv-dispatch.txt execute the CbsBasePei nested selector loops from TE +0x20a to +0x332 using simulated caller locals, including the fallback setup buffer. The wildcard table at +0x13c30 selects wrapper +0x3530 for request 0xfffffffe. This path calls the full serializer at +0x3560. For both synthetic chip tuples (0x840f00,0) and (0,0), a zero-capacity query reports 5637 bytes and leaves output untouched. At that capacity setup values 0,1,15 at 0x6a4 change only output byte 4188 (0x105c), key 0x1332. Control request 0xb0000001 calls a different wrapper for 0x840f00 and none for zero. No live caller established. The notify routine at +0x340 instead directly calls +0x11730 with a setup buffer. Copies of the serializer in SMU PEI do not demonstrate consumption of the serialized setting. Next distinction is whether the notify routine or SMU setup callback ever reads the field directly.

### Direct CBS notify input coverage
scripts/cbs_notify_reads.py and logs/cbs-notify-reads.txt execute seven Robin5 TE copies from the setup buffer LEA through the two downstream calls, intercepting setter helpers and optional action dispatch. Only CbsBasePei has a literal pointer to its own notify descriptor (TE +0x13d50). SMU PEI contains a copy with no such literal reference. This supports one registration and does not exclude indirect dispatch.

With fallback data each tail reads 130 distinct setup bytes and requests 51 setters. Setting GFX DPM byte 0x6a4 to one gives the same requests. Controller byte 0x25d set to one adds token 0x82 value one. Enabling all six synthetic action records yields six intercepted events and 418 distinct setup bytes read. No tested tail reads any byte in 0x69e–0x6be, including the GFX DPM question. The second call at CbsBasePei +0x462 packs optional records beginning at +0x789, separate from the direct PCD setter at +0x454. Results concern setup reads within these tails only. They leave the serialized INV path and other consumers open.

### Fabric lookup joined to actual CBS provider
scripts/fabric_cbs_bridge.py runs Robin5 Fabric TE +0x1ba4 including both size and fill requests through its real -2 wrapper and indirect call. Mocked PPI lookup checks the GUID and returns the CbsBasePei descriptor's own interface. Chip and variable input, allocation and cache presence are simulated. See logs/fabric-cbs-bridge.txt.

The two observed direct lookup callers (+0x1d25 and +0x1dfc) request 0x10ff and 0x1104. The native parser stops on entries 256 and 261, returning 3 both times under fallback. Neither search reaches GFX DPM at entry 819. A synthetic query for 0x1332 on the cached buffer returns the original 0, 1 or 15 even after changing the simulated source. A missing-key control scans 1122 entries and returns status 1. This establishes that the parser can retrieve the field, while the two observed calls do not. No claim about additional indirect consumers or runtime cache lifetime.

### Two NVTB readers across the archive
scripts/inv_readers.py and logs/inv-readers.txt scan MZ/VZ section bodies in six 4700S and twelve BC images. The literal NVTB appears in Fabric PEI and CCX DXE. Both direct callers per recognized reader use the same four keys across this set. Robin5 Fabric labels 0x10ff SyncFlood and 0x1104 FreezeModuleQueuesOnError. At TE +0x1d9a the first clears bit 19 then inserts 0x80000 only for option zero (function selector 5, offset 0x104). At +0x1e3c the second ORs 8 into caller storage for zero. CCX DXE +0x5ca5 and +0x5cf1 feed 0x1000 and 0x1001 into CPU MSR bit selections C0011029 bit 14 and C0011023 bit 45. These latter instructions were disassembled only.

In 36 isolated 4700S replays with the cache lookup returning failure, both readers return status 1 without altering output for their two ordinary keys and synthetic 0x1332. This rules out a local rebuild on that branch. Cache contents on a real boot remain unknown. No direct GFX DPM query among these four sites. Scanning is limited to literal signatures and prologue-filtered relative transfers and cannot exclude dynamically selected calls.

### BC DXE fallback dispatch versus PEI
scripts/ccx_cbs_dispatch.py and logs/ccx-cbs-dispatch.txt join all twelve BC CCX DXE cache-miss paths to CbsBaseDxe. The provider installation call at 0xe57 supplies GUID 0ecad4a0-75e9-46d7-a3a6-81fe173f2eca and interface 0x73b8 with method 0xc40. In Unicorn with static tables, mocked lookup, zero-filled successful setup data, CPU signature 0x840f00 and intercepted callback bodies, cache misses for 0x1000, 0x1001 and synthetic 0x1332 request 0xfffffffe. No matching handler runs. The provider returns zero but the size stays zero and the CCX reader returns one. This narrows the prior rebuild claim to the demonstrated Fabric PEI path.

Directly testing the GFX table hook selector 0xb000000d against the same provider likewise returns zero without dispatch. Controls 0xb0000002 and 0xd0000002 select 0x5180 and 0x5190. These 72 cases exclude neither changes to the runtime tables nor a different provider or an earlier local hook. No hardware access.

### CBS DXE controls through the PCD boundary
Extended scripts/ccx_cbs_dispatch.py to execute both actual callback bodies and intercept the Get32 and Set32 protocol methods. logs/ccx-cbs-controls.txt covers 12 BC images. The 0xb0000002 callback at 0x5180 only saves its arguments and returns. Selector 0xd0000002 at 0x5190 requests a read followed by a same-value write for 0xe0, then repeats for 0x12a, verified with distinct sentinels. Both storage slots (PEI +0x548 and DXE +0x8c) are separate from SMU command 5 sources (DXE +0x2f8 and +0x2dc) on every image. No direct update to the feature words observed. Same-value writes could trigger callbacks inside real PCD services, which were mocked. Earlier logs/ccx-cbs-dispatch.txt captures the prior version stopping at callback entry.

### Native same-value callback controls
scripts/pcd_same_value.py and logs/pcd-same-value.txt exercise real PcdDxe registration (+0xd8) and Set32 (+0x88) with mocked allocation and TPL services. Across 12 BC images and two tokens each, 24 synthetic callback registrations succeeded. All 96 write tests matched. Both unchanged and changed 32-bit values produce one call with the token and four-byte payload when registered and none on an empty list. Command 5 sources remained zero with the inert callback. Thus a same-value request can trigger code. A real subscriber is still required to explain any GPU effect. No live registration inferred.

### Scan for actual DXE PCD registration clients
scripts/pcd_subscriber_sites.py and logs/pcd-subscriber-sites.txt verify both protocol installation pairs using RIP-relative operands and scan executable sections of GUID-bearing MZ images across 18 archives. 140 unique image/protocol pairs. Registration RVA 0x78c is shared by native slot 0xd8 and PI slot 0x70. The 54 native call/jump candidates are confined to AmdCpmInitDxe/Smm. Their argument construction resembles indexed access, e.g. Robin5 DXE 0x1e68–0x1e94 computes base plus shifted index plus 0xbc for RCX. This differs from a null GUID and immediate token registration. Four PI call candidates occur in the EE4E5898 container executable. In the 0xa6ba variant both sites load global 0x20578 initialized at 0x5aa from [rbx+0x60], consistent with boot services. No direct registration identified for the CBS tokens. Offset matches alone do not identify a protocol. The scan does not resolve every loaded method pointer, alternate encodings, indirect interfaces or runtime-generated subscribers. Deprioritize this lead pending an actual registration.

### Correction to command 5 initialization
The zero words in logs/dxe-feature-submission.txt describe the uninitialized test case only. The earlier immediate ECX/EDX search missed register-carried Set32 tokens already identified in the static notes. scripts/dxe_feature_runtime.py now runs each actual SMU DXE writer fragment through native PcdDxe Set32, then the command callback through native getters using that same database. All 108 cases passed across 18 archives. logs/dxe-feature-runtime.txt records writer RVA, mask, default, simulated policy, boot mode, memory clock and two outgoing words.

At simulated mode 0 and 1750 MHz all six 4700S images produce 0x5d602c3d and 5 for either controller setting. Twelve BC copies produce 0xdd602c7d and 1 when enabled and 0xdd602c3d and 1 when disabled. Thus controller policy can remove bit 6 on BC but cannot supply that absent bit on the 4700S path. Mode 6 or 1600 MHz also removes bit 5 on both. Both normal masks request bit 13. The initial SMU state byte of 2 and possible bypass of the BC restore sequence remain unresolved on live cold boot.

Assumes both fragments execute in this order without intervening overrides. External protocol location, logging, TPL and platform helper mocked, callback lists empty. Stops at command 5 submission boundary. No claim about SMU acceptance or GPU functionality.

### Bit 31 selection source
scripts/dldo_selection.py resolves the early call at 0x1b02a across six SMU bodies. logs/xtensa/dldo-selection.txt shows identical normalized 55-instruction loops with matching relative branches, source 0x0115a870 and eight serialized bases. Two groups of four extract low bits 0–7 individually to context +0x28 through +0x2f, their inverses to +0x1c through +0x23 and the count of ones to +0x1a. The serialized zero bytes can therefore change early.

P5 feature 31 enable at 0x210ec uses exactly those +0x28 flags. A selected entry receives 0x0fffffff at local 0xf1fc plus 104 times index. With byte 0x8b1c zero a second store uses indexed base plus 0x1010. Initial bases are 0x01400000–0x01460000 and 0x01800000–0x01860000 spaced by 0x20000. The same selection builder exists in five 4700S bodies. This shared data source does not establish equivalent callback behavior or identify any GPU CU count. No register accessed and no runtime bit values inferred.

### Eight-entry DLDO selection matches CPU topology
Extended scripts/dldo_selection.py to compare the resolved source with MASK_REG in the archived bc250-8core-unlock.sh and Bc250CoreUnlockDxe.c. Both identify 0x0115a870 as CPU core presence. A software model of the two groups of four gives 3+3 for the documented 0x77 and 4+4 for 0xff. logs/cpu.txt independently reports eight cores and 16 threads on the reference system, without measuring the mask itself. This is strong evidence for CPU selection, no evidence of eight GPU CUs. Neither archived tool was executed.
### Correction to feature transition direction
scripts/feature_direction.py and logs/xtensa/feature-direction.txt supersede older enable/disable labels, including the archived callback comparison TSV headings. Across six primary SMU listings the first table (+0x10) handles setting a bit and the second (+0x110) handles clearing it. The old names were reversed. The first path requires +0 set and +8 clear and on success ORs the bit into +8. The second requires the reverse and masks the bit out of +8. A separate readback routine reads +8 in each build. This applies to every feature index.

BC P5 bit 6 set callback 0x2aec8 checks the result of 0x2e4c4 and returns zero for 7. Otherwise it installs 0x2b094 at slot 0x16 (address 0xc758) on the shown path. Clear callback 0x2af14 replaces that slot with 0x1b220. The five 4700S images still use identical constant-success stubs in both directions. BC bit 31's eight-entry loop 0x210ec is on clear. C0A bit 34's setup and slot registration is on set at 0x2ad6c with target 0x2ad3c. The reset of two records at 0x2ae1c is on clear. No evidence that callback registration alone establishes shader access.


### Feature status serialization
scripts/feature_direction.py extended and rerun into logs/xtensa/feature-status.txt. All six images serialize the two active words little-endian at offsets 0x14..0x1b relative to the pointer held at 0x15058. In the board listing 0x1d334 calls the callback, success reaches the OR/store at 0x1d34d/350 and the copy begins at 0x1d3d7 on loop completion. All five 4700S bit 6 set handlers return one immediately. If a bit 6 transition reaches this dispatcher and completes, the status can therefore reflect success without graphics setup. Default 4700S DXE requests omit bit 6. No live observation or proof of host visibility.

### Graphics DPM status and the archived test
Extended scripts/feature_direction.py and regenerated logs/xtensa/feature-status.txt. Six archived SMUs serialize a pointer of 0x03010f00 at 0x15058. If unchanged, the copy covers 0x03010f14 through 0x03010f1b inclusive. A distinct route reads the same low word directly from context +8 and stores it via helper 0x1014 into the queue argument (Q3 pointer 0x03010a88). Raw queue slots 3 and 4 share the table with message 0x35 and gate field 6 in all six builds. BC P5 also lists the getter under Q0 message 0x3d. Gate acceptance unknown. On C03 the getter begins at 0x1d4a4.

The combined-c03-gate-run.jsonl issuing markers show Q0 0x02 and Q3 0x1b only. No literal 0x35 or 3010f14/3010f18 or candidate translated 58f14/58f18 in searched SSD evidence JSONL, trace or txt files. Translation extrapolates the mailbox delta and remains unverified. No live commands issued. Neither status path measures actual GC readiness. A captured flag alone would be insufficient evidence even if set.

### Correction to command descriptor interpretation
The legacy JSON gate word belongs to the preceding descriptor. Its handler field for valid in-range IDs remains aligned. Use scripts/dispatch_descriptors.py and logs/xtensa/dispatch-descriptors.txt for all six primary bodies. The dispatcher's unsigned upper bound at 0xed6 excludes the last ID previously printed and includes index zero. It reads handler at base+8*ID, worker byte at +4, required mask at +5 bits 0..6 and direct flag at +5 bit 7. Of 2917 raw slots including aliases, 1891 have nonzero targets. The previous word disagrees with the real tail in 459 of those. Required masks are zero for 1751 and two for 140.

Q3 0x35 across all six images and C03 Q3 0x1b both have worker byte 6 and required mask zero. The test at 0xf24 therefore requires no state bits for those commands. The worker stores the low nibble at record +11. C03 Q3 0x27 provides a control with required mask two and worker byte one. The corrected feature-status.txt replaces the prior gate label. This establishes only the dispatcher check. No live query, hardware readiness or successful recovery is inferred.

### Q2 feature reply correction
scripts/q2_changes.py and logs/xtensa/q2-changes.txt compare 468 bytes spanning reconciliation and both command wrappers across all six primary bodies. All match C0A after checking relocated calls and literals. Q2 argument, response and command pointers 03010998, 03010564, 03010528 correspond to the stock DXE indices with a common difference of 0xb00000. Q0 command 5 differences do not describe this BIOS request.

C0A command 5 zeroes two stack words at 1d577/579, ORs requests into desired state, passes the stack pointer at 1d59c and copies the two words back at 1d5a8..1d5b1. Reconciliation saves that pointer at 1d43b. Set success writes active at 1d4b8 and clear success at 1d518. BOTH paths OR a one into the caller's result at 1d4bc/bf. Failure instead uses a private retry bitmap at stack+8. Command 6 follows the same reporting rule. Both wrappers reply status 1 on normal completion.

Thus the post-call buffer records successful transitions during reconciliation, potentially including outstanding requests. A repeated enable can return zero while remaining active. A successful disable can return one while inactive. For future archived boot traces compare pre-call requests, returned changes and active readback separately. None proves working graphics. Single-bit examples are illustrative, no live submission.

### Downstream users of active GFX DPM
scripts/feature_consumers.py scans the stripped bodies bytewise for all four immediate Xtensa CALL variants targeting the indexed feature getter, aligned pointers to it and selected L32R aliases. All 99 call candidates match decoded CALL8 instructions immediately preceded by MOVI.N a10. P5 has 24 including five queries of bit 6 (2b0f9, 2b313, 2b415, 2b515, 2c531). Each branches on zero. Every 4700S has 15, with zero bit 6 queries. No aligned reader pointers. No matching out-of-region literal loads on 4700S for the selected addresses. A P5 unconfirmed byte match at 1779a lacks a decoded instruction.

Cross-check with dispatch-descriptors.txt. Two P5 callers at 2b415 and 2b515 belong to Q0 0x0e (also Q3/4 0x1c) and Q0 0x18. Their zero branches pass 0xff to the response writer at 0xfa8 via 2b450 and 2b557. Those queue entries have null handlers on every examined 4700S. Changing only bit 6 would leave both handlers absent. This scan cannot rule out indirect calls, computed aliases, other flag representations or separate hardware paths.

### Why a low WGP cap cannot serve as the first wake operation
Extended scripts/rlc_interface.py, output logs/xtensa/rlc-power.txt. BC P5 Q0 0x18 accepts an unsigned argument up to 18 after the feature check. Helper 0x2b564 skips matching cached values (0x13363) and requires local 0x1886c equal to one for a change. On the update path it requests RLC safe mode, polling 0x0113b024 for exactly 2 at 0x2b590..596 with no local timeout. Persistent all-ones reads would stall before any WGP change. It then sets bit 3 at 0x0113b10c and replaces the low byte at 0x0113b150 before releasing safe mode and caching the value. The local gc_10_1_0_offset.h and gc_10_1_0_sh_mask.h identify STATIC_PER_WGP_PG_ENABLE and MAX_POWERED_UP_WGP under the existing GC mapping. Command success compares the cached byte. It does not test shader execution.

Q1 0x10 sets that latch and acknowledges at 0x2c45d before a conditional call at 0x2c484 using a byte at 0x7b9d + 100 times the guard word. This arm can reach the helper separately from Q0. The static bytes at indices 0 through 8 are zero and runtime values remain unknown. Six direct calls in P5. No equivalent register hits in five 4700S listings with this literal-derived scan. A cap of 1, 2, 4 or 8 WGP would be a count limit only. It cannot identify good pairs or isolate particular defective pairs. No evidence that this path can restore inaccessible graphics registers. No hardware commands issued.

### Correction to predicted WGP stall
scripts/rlc_capture_coverage.py and logs/rlc-capture-coverage.txt compare two checksum-valid BC GC discovery profiles with five C03 SSD evidence files. Both profiles select dword bases 0x1260 and 0xa000. Using the GC 10.1 header's per-register base index, the 19 matching direct observations are all ones at five base-0 offsets (GRBM_STATUS2/3 and three GCMC framebuffer registers). None of 2444 distinct named base-1 offsets matched. This includes candidate BAR5 byte 0x3b024 for RLC_SMU_SAFE_MODE. No evidence here of the value an SMU would read there. A stall requires a changed cap, an active latch and a poll that never yields 2. Its occurrence on this board is unknown.

Coverage counts trace dword indices converted to bytes and explicit BAR offsets. Indirect data-port accesses do not establish coverage of their downstream addresses. The BC profile may differ from actual 4700S addressing. Separate base indices do not establish separate power domains. Prioritize existing evidence of base-1 activity if more captures surface. Avoid treating this as a recommendation for live probes.

### State 3 and the two archived GRBM reads
scripts/transition_status.py and logs/xtensa/transition-status.txt trace the handler selected by raw slot 5 message 0x14 in each primary image. After setting state byte 3, C03 and board 046E read GRBM_STATUS2, isolate EA_LINK_BUSY (bit 20 per gc_10_1_0_sh_mask.h), then read GRBM_STATUS3 only when bit 20 is clear. Both branches converge. In C03 the second result in a11 is overwritten at 0x27d69. Even an all-ones first result would just skip the second read here. This test does not require evidence of a responsive graphics core. BC P5 retains the test and calls 0x2a68c after convergence. C06, C07 and C0A go directly from the state setter to the 0x1d80c14 sequence. This comparison concerns the state 3 path only, not a demonstration of cold boot or successful restoration.

Corrected scripts/first_gc_access.py to use raw slot numbers and actual upper bounds. logs/xtensa/first-gc-raw.txt supersedes logical queue labels in first-gc-access.txt. C03 also routes raw 3 and 4 message 0x1a to the same wrapper. No such route at those slots on the other four 4700S bodies. The old 4700S RLC semaphore path still lacks a demonstrated boot caller. Boot alone is insufficient to establish RLC communication.

### Paired virtual memory invalidation waits
scripts/vm_ack_paths.py and logs/xtensa/vm-ack-paths.txt locate 126 bytes of the P5 routine at 0x20078, permitting L32R relocation and checking resolved values. All five 4700S and both BC primaries match with identical literals. Under the reference GC and MMHUB mappings these are sequential engine-0 invalidations. GCVM_REQ/ACK are at 0x110a28c/0x110a2d4 then MMVM_REQ/ACK at 0x1169b8c/0x1169bd4. Both loops branch BACK on equality of the low halfword with 0xffff. A persistent all-ones value at the first ACK would prevent reaching the second request. Any other low halfword including zero exits that loop. This is a weak test of communication even if executed. Neither ACK was among the five archived GC observations.

Raw direct CALL variants, J and exact pointer scans to the entry found no references in five 4700S bodies. BC 0586 and 0587 have calls at 0x20065 and 0x20245 within the previously studied argument-2 link wrappers whose own runtime invocation remains unresolved. Separate 4800S Ghidra decode via scripts/trace_prox_vm.sh in logs/xtensa/prox4800-vm.instructions.tsv finds a related routine immediately before its link helper at 0x27ddc with polling addresses 0x110a408 and 0x116a608. Same halfword comparisons, different register layout, no direct entry reference found. The comparison cannot establish equivalent hardware or runtime execution. Successful CPU boot therefore supplies no verified result of these two waits.

### Common boundaries around the missing link routine
scripts/vm_predecessor.py and logs/xtensa/vm-predecessor.txt. Both BC primaries and all five 4700S primaries share the wait immediately before VM invalidation. In P5 at 0x2004c the routine sets bit 0 at 0x01103004 and polls 0x0110300c. Status bits 6..8 nonzero leave the loop immediately. Otherwise bit 0 must be set to leave. All ones would pass this particular test. Raw direct calls to the wait at 0x20242 and 0x20062 in BC immediately precede the VM calls. No corresponding direct references or absolute pointers to the wait in the five 4700S builds.

The next shared boundary is raw Q2 message 0x16 followed 48 bytes later by 0x20. Within each build the two handlers select the same pair of targets, by index or bit selection respectively. Between aligned VM end and the first handler both BC builds have 0x16c bytes (364) containing the link routine and wrapper. All five 4700S builds have 0x14 bytes (20), a return-one function then a routine replying one via 0xfa8. In C03 these are 0x1f80c and 0x1f814. No exact pointers to those entries were found. This is evidence of a consistent structural omission in that region. It does not establish a deliberate edit, invocation of either stub, or that the unlinked BC wrapper is needed for startup. The missing region here is distinct from the separate 0x0100b034 restore handshake.

### Link and restore credit sources
scripts/credit_replay.py and logs/xtensa/credit-replay.txt replay the P5 straight-line operations at 201a6..20215, 2a6c4..2a6ea and 2a37b..2a432. Single-bit perturbations on four 32-bit inputs give 128 comparisons. Both paths preserve the top two bits of 01109dd8. The link path varies 20 bits (003f7f7f) and fixes the probe response count at 16. Restore takes all 23 lower bits from the saved fields and bits 23..29 from a separate fabric result. The latter also supplies fields in two other credit registers.

All 48 saved field words in the archived image initially contain zero. If still zero at restore, no fabric result can produce the nonzero low fields of the link example from Robin5 ATOM immediate 3f3f3f4f. With saved low bits 003f3f3f and fabric bits 22..16 equal to 16 the two examples agree on 083f3f3f for zero reserved bits. The fabric value is synthetic. Single-instance arithmetic assumes stable reads and ordinary register storage. No live values, selector behavior, cold execution order or required startup constants are established. Replaying a restore without its saved context cannot be assumed to reproduce link configuration.

### A counter dependency after initial graphics setup
scripts/gop_clock_poll.py and scripts/gop_clock_boundary.py use the optional clock model in gop_compare_commands.py. See logs/xtensa/gop-clock-poll.txt and gop-clock-boundary.txt. Both native interpreters use the same supplied BC ATOM ROM and mocked PCI I/O. Under the archived BC segment mapping, byte offset 0x3b108 corresponds to RLC_GPU_CLOCK_32 (base 1). The first sample occurred under command 6. Subsequent samples occurred under command 78. A static zero, all ones or one increase before command 78 hit the imposed 32-sample limit in both interpreters for gate 0 and 1. Delayed movement and wrap with continued increments completed. With zero first and second samples, a third value of 4999 required another poll and 5000 completed in all four cases. This is a modeled count boundary, not a measured frequency or proof of indefinite hangs.

Earlier successful post replays supplied a moving counter. The earlier 52-of-63 snapshot overlap concerns attempted writes during the shorter initialization sequence. Those writes alone do not ensure completion of the longer sequence. The available C03 captures did not measure this base-1 clock. No evidence that this BC ROM ran on the physical 4700S or that a clock read proves working shader cores.

### Scope correction for the 5000-count poll
scripts/gop_aux_delay.py and logs/xtensa/gop-aux-delay.txt. Command 78 is processauxchanneltransaction in the archived Linux atomfirmware-v6.12.h. Under the BC discovery profile all three DCN reference maps identify the six preceding writes as DisplayPort AUX0 and AUX1 PHY controls. The 50 microsecond delay at ATOM 0xd064 follows them. Varying just that operand in temporary interpreter memory to 1, 25, 50 and 100 produced paired outcomes for both interpreters. With two prior zero samples, 100 times the operand completed while one fewer count caused another poll. This identifies the timing request, not the physical clock frequency.

With the original BC ROM, both native interpreters completed the earlier ASIC_Init window with either zero or all ones at 0x3b108. Each read that address once and attempted 52 distinct snapshot destinations before reaching any command 78. The 5000-count observation belongs to subsequent display initialization. It supplies no evidence that GPU compute startup requires this specific delay. It may still matter to a system executing the full GOP path. All results are mock PCI I/O, no ROM file changed.

### Linux scope of the AUX timing dependency
scripts/linux_aux_scope.py, logs/xtensa/linux-aux-scope.txt and disassembly/linux-aux-delay.asm. The 127 opcode definitions used for decoding match across the saved v6.12 and 6.19.10 sources. Following both conditional paths and static CALLTABLE edges from BC ATOM command 0 yields 233 instruction starts across tables 0, 6, 22, 24, 25, 26 and 61. No delay opcode and no command 78. The decoder verifies these table bytes against the BC VFCT. This excludes the specific AUX wait from this command tree only.

Independently, archived SSD preflight module opcode 0x51 resolves via .rodata relocation 0xc530 to atom_op_delay at 0x45b00 with argument zero. Its normal non-debug path transfers the byte count to __udelay via relocation at 0x45b3f. Thus even a separate Linux invocation of this delay would use a CPU timing helper. No conclusion about other register polling. The recorded C03 discovery failure precedes Linux posting, and the saved module is a separate artifact. Neither evidence demonstrates the physical execution of BC ATOM code on 4700S.

### 2026-12-14 07:51 EET — Two independent framebuffer addresses

Replayed selected compiled donor driver paths offline with scripts/donor_wc_replay.py and archived paired readings. All four assertions groups passed (logs/xtensa/donor-wc-replay.txt). With APU branch assumptions and recorded 13fd inputs, size is 256 MiB but all-ones reads at 0xa5ac and 0xa600 give CPU write-combining request base 0xffffffff000000 and GPU base 0xffffff000000. The latter range crosses the 48-bit boundary. Substituting either 13fe value alone in emulation leaves the other address unchanged. This explains how a reasonable size can coexist with a failed mapping. The replay stops before Linux handles the request. Separate captures cannot prove exact failure-time inputs or establish that either replacement is valid on hardware.

### Dec 14 — Compiled BAR selection replay

Extended scripts/donor_wc_replay.py with two deterministic APU cases. Combined the journal BAR0 range with separately captured 13fd reads. Toggling the simulated passthrough test at 0x11c2db retained CPU base 0xb0000000 instead of 0xffffffff000000. Both produced placement argument 0xffffff000000 at 0x11c370 and VM offset 0xffffffff000000 stored at 0x11c3c3. Selected instruction fragments only, zero XGMI displacement, external calls skipped, no Linux mapping or actual memory access tested. Repeated output matched logs/xtensa/donor-wc-replay.txt. Keeping BAR0 alone leaves two invalid GPU-side inputs. This confirms the earlier source prediction in compiled code.

### Dec 14 — Framebuffer span and GART replay
scripts/donor_placement.py replays two more compiled functions (disassembly/donor-placement.asm, logs/xtensa/donor-placement.txt). Simulated 4 GiB VRAM limit, no visible limit, 48-bit mask, single node and 1 GiB GART. 13fd GC inputs print 256 MiB used despite ending at 0x100000effffff. At 0x9ec10c the available space above that range wraps in unsigned subtraction from the 2^47 ceiling, verified in R13. GART still lands at zero as in the 13fe control. Thus plausible placement output cannot validate the inputs. No causal link to the observed WC failure established.
Under MMHUB2.0 naming, 13fd BASE to TOP spans 18176 MiB, while OFFSET through TOP covers 256 MiB. On 13fe BASE to TOP matches 512 MiB. Using 13fd MM BASE zero with reported size instead gives GPU addresses 0 through 0xfffffff and changes simulated GART placement, with no evidence that translation works. MMHUB version ambiguity remains (scripts/mmhub_layout_fit.py). No hardware run.

### Dec 14 — Correction on address spaces
Different BASE and OFFSET are expected. The anomalous comparison is the MMHUB2.0 interpretation of BASE through TOP versus reported size. The compiled amdgpu_gmc_vram_mc2pa at 0x8d629 adds VM offset and subtracts VRAM start. scripts/donor_translation.py replays that helper and GFXHUB2.1 scratch page argument preparation, skipping external writes (disassembly/donor-translation.asm and logs/xtensa/donor-translation.txt). Twelve synthetic page cases passed. BC 13fe translates MC 0xf400000000 to physical 0x450000000. Assuming 13fd MM values as inputs, MC zero maps to 0x460000000. Both end on page 0x46ffff000. This arithmetic cancels any self-consistent MC base, so it cannot validate base zero, TOP, physical routing or GPU health. Actual captured 13fd GC inputs instead give first page 0xffffffff000000. No live scratch allocation was observed.

### Dec 14 — Conditional page directory failure after CPU mapping
scripts/donor_pde.py, disassembly/donor-pde.asm and logs/xtensa/donor-pde.txt. Matching 6.19.10 gmc_v10_0_get_vm_pde checks address width and 64-byte alignment after VRAM translation unless SYSTEM or PDE_PTE skips translation (check still applies). Replayed 56 cases with archived donor code, stopping before either further processing or UD2 at 0x11c62e. All five aligned VRAM samples with 13fd GC inputs reached the BUG_ON boundary, including the first page. All five 13fe controls passed. Changing only MC base with matching page displacement leaves the 13fd failure intact. Hypothetically using 13fd MM offset passes this single guard because MC base cancels. No proof of valid GPU placement or functioning memory. A CPU mapping workaround could thus leave a potential kernel crash if this later VRAM path ran. The archived driver stopped earlier. No evidence that this caused the board's boot failure. No live driver changes.

### Dec 14 — GART startup reaches the PDE guard in simulation
scripts/donor_gart_route.py links selected compiled fragments from GFXHUB 2.1 and MMHUB 2.0 to amdgpu_gmc_pd_addr, modern ASIC branch, amdgpu_gmc_get_pde_for_bo, amdgpu_ttm_tt_pde_flags and GMC10 slot +0x28 (verified ELF relocation). Both hubs use the same GART object at device +0x31e0. Resource type 2 yields flags 1 or 5, so both require VRAM translation at level -1. With a simulated BO one page into VRAM, all four 13fd paths stopped at the BUG_ON boundary and all four 13fe paths passed. Logs in logs/xtensa/donor-gart-route.txt and disassembly/donor-gart-route.asm. Assumes the chosen hub versions, modern branch and successful earlier allocation. These are separate replay cases. A failure at the first hub could prevent reaching the second. No hardware evidence of either executing on 4700S. This places a potential failure during GART setup before shader dispatch.

### Dec 14 — Correction to donor hub version
scripts/donor_hub_selection.py checks both archived donor binary checksums, parses GC 10.1.3 and MMHUB 2.0.3, and executes the compiled selector with relocated table references. Both select GFXHUB 2.0 and MMHUB 2.0. Synthetic GC 10.3.4 and MMHUB 2.4.1 select 2.1 and 2.3 respectively. See disassembly/donor-hub-selection.asm and logs/xtensa/donor-hub-selection.txt. Replaced the earlier GFXHUB 2.1 comparison in donor_translation.py and donor_gart_route.py with the selected 2.0 instructions. All 12 translation rows matched exactly. All eight GART cases matched after accounting for the new entry PC 0x118f05. This establishes driver routing under the donor profile only. Actual 4700S block versions remain unverified.

### Dec 14 — Command processor versus shader evidence
scripts/donor_ring_test.py replays donor gfx_v10_0_ring_test_ring under Unicorn with all calls intercepted, BC GC segment 1 base 0xa000 and four simulated polls. The scratch check uses dword 0xc040 (byte 0x30100), outside the five archived GC words measured on 4700S. All ones, zero and unchanged initial marker each timed out (-110). A last-poll completion passed. A constant final marker also passed on poll one because the driver never verifies the priming write by reading it back. This is a limitation of a single observed marker, with no evidence of such a stale value on either board. See logs/xtensa/donor-ring-test.txt and disassembly/donor-ring-test.asm.
Separate compiled gfx_v10_0_ring_test_ib (disassembly/donor-ring-ib.asm) builds WRITE_DATA at 0x1aec7c, schedules the buffer, waits on a fence and compares a memory writeback at 0x1aed2c. Neither test dispatches a compute shader. A future useful result would distinguish command completion, independently verified memory writeback and a shader computing a checked result. No driver loaded or physical register accessed.

### Dec 14 — Compiled CU count ambiguity
scripts/donor_wgp.py executes the archived donor's ordinary read path, WGP expansion and count loops with synthetic returned values. See disassembly/donor-wgp.asm and logs/xtensa/donor-wgp.txt. Among 1024 pairs of five-bit inactive masks per ten-CU array, 243 yield zero and one yields ten. These are combinatorial counts, not probabilities. Constant zero readings across four arrays could appear as 40 CUs. Either word stuck at all ones produces zero on its array. Nine pairs reproduce BC bitmap 0x3f. The five studied captures have no direct measurements of either candidate word (scripts/rlc_capture_coverage.py, logs/xtensa/donor-wgp-coverage.txt). No 4700S CU count or fuse status established. Even a future apparent full count needs independent evidence of responsive registers and shader execution.

### Dec 14 — Legacy CU summary loses information
scripts/donor_mask_summary.py with logs/xtensa/donor-mask-summary.txt and disassembly/donor-wgp.asm. amdgpu_gfx_parse_disable_cu in sources/amdgpu_gfx.c zeroes the array by default. In compiled ordinary get_cu_info, a zero slot bypasses the mask write. All 31 nonzero five-bit fixtures reached the USER write call boundary without invoking it. This says nothing about earlier firmware or driver writes.
Compiled packed AO contributions use 8-bit spacing for up to 10 bits per array. Three adjacent pairs overlap and the final pair falls beyond bit 31. Enumerating all 32^4 pair topologies gives 65536 legacy masks, every one ambiguous. Zero can represent zero or two CUs. The BC legacy 0x3f3f3f3f is consistent with 24 through 32 in steps of two, but archived full array masks and count establish 24 reported. This concerns the field already labeled legacy_invalid in the capture. Use full per-array masks plus independent shader evidence. Mathematical possibilities do not imply physically achievable layouts.

### Dec 14 — Headless compute acceptance tool
Run .venv/bin/python scripts/check_compute_fixture.py from the project root for software-only validation. It builds scripts/verify_compute.c, compiles two small shaders using system shaderc and restricts Vulkan to Lavapipe. logs/xtensa/compute-fixture.txt records no submission for missing 0000:01:00.0 (exit 2), 1024 correct outputs (0) and all 1024 wrong with deliberately altered arithmetic (3). Repeated successfully. No physical GPU submission. The 3 second fence wait and 15 second process alarm cannot guarantee recovery from kernel hangs.
Future hardware phase only after stable driver initialization and separate authorization. The verifier takes a full PCI BDF and the generated tools/vk-test/check.spv. It requires 1002:13fd, matching Vulkan PCI and DRM properties, sysfs parent and render node, and exactly one match. No fallback to a discrete card. A different ID requires reassessment. Hardware selection remains untested. A successful dispatch checks a 4 KiB coherent buffer and integer arithmetic only. It cannot certify every WGP, GDDR6 residency or inference stability.

### Dec 14 — Command processor scratch and queue references
scripts/smu_cp_scope.py checks 703 candidate addresses per primary SMU using the factored scripts/smu_literal_paths.py. Existing rlc_interface.py results reproduced unchanged. logs/xtensa/smu-cp-scope.txt shows no direct resolved SCRATCH_REG0 or shader array mask access even in BC P5. Thus absence of this Linux test marker in 4700S SMU does not distinguish it. The scan covers literal pointers, bounded displacement and forward flow, excluding dynamic indexing and alternate maps.
One P5-only CP candidate is a store of 1 at PC 0x20112 to 0x110c8b4 (GC10.1 segment zero + 4 times 0x1fcd, CP_HQD_HQ_CONTROL1). Header names only a full-width CONTROL field. The store precedes the delay and GRBM_STATUS2 checks within 0x200f8. Its known caller 0x2021c remains unlinked to a confirmed entry point. No evidence that this write is necessary for startup or sufficient for execution.

### Dec 14 — P5 link reply timing
scripts/p5_link_reply.py replays 32 synthetic selector/status combinations through decoded 0x2021c and 0x200f8, with external calls assumed to return and no modeled side effects (logs/xtensa/p5-link-reply.txt). Selector 2 takes the tested path. The earlier EA_LINK_BUSY and conditional EA_BUSY observations change intermediate writes. Only EA_LINK_BUSY at 0x20182 controls the later reply, clear gives 1 and set gives 0xff. Both paths pulse 0x100b008 and update credits after sampling the deciding bit, then call 0x1ff40, 0x2004c and 0x20078. Thus this result cannot verify that those later operations worked. Selectors 0,1,3 reply 1 without performing the sequence. No confirmed entry route or physical execution.

### Dec 14 — Reply selection versus delivery
scripts/p5_reply_waits.py and logs/xtensa/p5-reply-waits.txt. In P5 selector 2 after the reply value is chosen, 0x1ff40 processes six IDs. Two zero waits per ID precede the status and invalidation helpers. Record three includes 0x0100b7bc and 0x0100b78c on the same 4 KiB page as the earlier handshake. These are different offsets with unknown semantics. A persistent nonzero value in any of 12 modeled polls prevents reply delivery through this path. After all twelve clear, 0x0110300c must have a bit in mask 0x1c1, then both VM acknowledgments must differ from 0xffff in their low halves. Persistent all ones would stall first at 0x010237bc. Persistent zero would stall at 0x0110300c. Both reply values are conditional on passing these waits. This model assumes other calls return and the waits are entered. No physical readings or confirmed cold startup caller.

### Dec 14 — Which page the surviving event callback polls
scripts/event_poll_scope.py and logs/xtensa/event-poll-scope.txt resolve slot one of both middle tables in each primary SMU. All six point the respective helpers at the single record 12 00 03 with count one. The second helper polls 0x010127bc then 0x0101278c for zero. This page is outside both multi-record lists. Each 4700S has just that one decoded call8 to its polling helper. BC P5 has four including the six and seven record paths covering page 0x0b. Raw call8 scans found no additional candidates and no literal function pointers. Shared code therefore does not imply shared page selection. Static initial record bytes only. Runtime table changes, indirect calls and unrelated accesses remain possible.

### Dec 14 — Event lists correspond to groups of IP blocks
scripts/event_ip_pages.py reads three P5 record lists and validates the binary and IP table checksums and underlying base words for both BC profiles and Steam Deck F7A0133. See logs/xtensa/event-ip-pages.txt. Testing the candidate relation IPDS dword base = 0x02400000 + record ID * 0x400, all eight IDs match BC segments. Seven-record order is 0b GC/SDMA0/SDMA1 shared, 0c UVD, 29 HDP, 28 OSSSYS, 10 DIO, 0f DMU, 23 ATHUB. The six-record path omits DMU but keeps DIO. The retained single ID 12 maps to DAZ on BC, with placeholder version 127.127.63. Steam Deck independently matches six pages, lacking DIO and DAZ entries at these bases. The archived headless donor changes the DMU harvest flag but retains the base. Page associations suggest graphics and supporting blocks are managed together, with the retained single callback associated with display audio on this reference map. This does not identify a register function, prove 4700S equivalence, or show all these blocks are required for compute.

### Dec 14 — Shared event operations and address distinction
scripts/event_fields.py and logs/xtensa/event-fields.txt compare six leaf helpers across P5 and five 4700S primary images by matching instruction bytes except relocated literal loads, comparing resolved values for the latter. The decoded fields were replayed with three input words and two page IDs. For the P5 GC-associated record 0b 00 03 the paired helpers clear then set bit 0 of 0x0100b004, clear then set the low pair to 1 at 0x0100b008 and set then clear the field at bits 6:5 there. These addresses overlap two stores after the separate P5 handshake. A fourth operation changes bits 3:2 of a value read at 0x0100b008 but writes the result at 0x0110b008. Both phases use this distinct destination. No evidence that it aliases the source. These six helpers do not implement the request or acknowledgment. The 4700S single record actually supplies 0x12, producing 0x01012004 and 0x01012008 with separate destination 0x01112008. Its 0b replay is hypothetical. Exact reset, power and clock semantics remain unknown.

### Dec 14 — Direct caller audit and record placement
scripts/event_leaf_callers.py, logs/xtensa/event-leaf-callers.txt. Across all six primary bodies the six leaf routines receive eight decoded direct calls per image, exclusively inside the two list walkers. No extra raw Xtensa direct call candidates (call0/4/8/12) or exact absolute little-endian function pointers to the walkers or leaves. Both walkers have four callers each on P5 and one each on each 4700S. P5 loads the start of each of the three record lists twice. All five 4700S bodies have two decoded literal references to the single record and none to any byte of either multi-record list. The 64 adjacent code pointers begin at 0x15200 on P5 after all three lists. On all five 4700S builds they start at 0x151c0 after the single record and end immediately before the seven and six lists at 0x152c0 and 0x152e0. This placement is consistent with retained unused data. Changing just the single record count would enter pointer data. No conclusion about computed references or runtime changes.

### Dec 14 — 4800S counterexample to using callback presence as proof
scripts/trace_prox_events.sh produces the Ghidra listing logs/xtensa/prox4800-events.instructions.tsv. scripts/prox_event_state.py and logs/xtensa/prox-event-state.txt verify slot zero callbacks 0x27a08 and 0x27a18 process three records 0b,10,0f with flag 1. Slot one uses 12 with flag 1. A separate bit-4 path at 0x27a48 references seven records including 0b and repeated 29. BC page labels cannot be assumed on 4800S. In slot zero the call at 0x27a0b reaches 0x280b4. Its on-disk state byte 0x10688 starts at 2. States 1 and 2 skip the transition body but return to list processing. Two other guards return constant zero. The longer path calls the state setter with 1 and then 2 if intervening calls return. This shows why even active list references cannot establish cold initialization or working graphics. Older BC 0.58.6.0 independently has two raw literal-load candidates for each of the same three list starts as P5. No physical tests.

### Dec 14 — 4800S paired state transitions
scripts/trace_prox_states.sh and scripts/prox_state_edges.py produce logs/xtensa/prox4800-states.instructions.tsv and prox-state-edges.txt. Four raw direct calls to the byte setter. Assuming helpers return, 0x27f8c skips states 0/3 and otherwise writes 3 then 0. Its only identified call8 originates at wrapper 0x281e4. Routine 0x280b4 skips states 1/2 and otherwise writes 1 then 2. Callers include wrapper 0x281d4, the three-record callback and 0x22b8a after the predicate at 0x28230. Adjacent entries at 0x7110 and 0x7118 reference the wrappers. Both send 1 on normal return, including skipped transitions. No order of invocation before the callback is established. The initial 2 does not force permanent inactivity. Conversely it cannot establish a responsive graphics engine. The separate seven-record handler at 0x27a48 lacks an identified raw call8, so its execution remains uncertain.

### Dec 14 — State serialization
scripts/state_serialization.py and logs/xtensa/state-serialization.txt compare both transition functions in seven SMUs. Log shows instruction order including alternative exits, not a single execution. Both directions use the same outer 0x180000 mask per build. The acquisition helper checks for overlap in shared storage, claims free bits or records a pending mask at task +0x30 on contention. The paired release clears bits. This is consistent with mutual exclusion, so observing an intermediate state at entry on a competing path cannot be assumed. No runtime scheduler behavior was measured. Unlike 4800S, P5 and all five 4700S images also use a separate 0x20000 mask between state 1 and state 2. That inner mask is released before the P5 handshake. It does not discriminate between builds with and without the later graphics steps.

### Dec 14 — Command 9 result consumption
scripts/command9_consumers.py verified contiguous caller listings in five 4700S builds and BC P5. See logs/xtensa/command9-consumers.txt. Every caller overwrites a10 immediately after completion returns. The only explicit stack references after entry through the first return are two initial stores and the two arguments to submission and completion. Neither returned data word is directly loaded by the caller. P5 therefore proceeds toward its extra graphics sequence without directly branching on the command result. This leaves indirect hardware effects and a possible stall inside completion unresolved. State 2 cannot certify command success.

### Dec 14 — Evidence needed for a fresh acknowledgement
scripts/ack_history.py checks Robin3 0x29fdb and Robin5 0x2a31b against the decoded request sequence. Both OR 1 into the original 0x0100b034 value and send the entire word back. Neither requires bit 0 to start clear or bit 1 to change. In logs/xtensa/ack-history.txt synthetic reads of 3 before and after the write pass immediately, even though neither bit changes. A later read of 2 also passes with bit 0 clear. Actual hardware write semantics remain unknown. For future archived traces preserve the original read, outgoing word and ordered samples. A low to high transition of bit 1 would strengthen evidence of a fresh response, though causality still needs corroboration. No 4700S sample of this register is inferred from host BAR reads.

### Dec 14 — Four additional page-indexed helpers
Extended scripts/event_fields.py and scripts/event_leaf_callers.py across six builds. Logs in logs/xtensa/event-page11.txt and event-ten.txt. With synthetic page 11 and argument 1 the two additional variable-bit helpers address 0x0100b0e0 (P5 0x1c0ec and 0x1c1ac). No direct calls or absolute entry pointers found. The remaining pair access 0x0110b180, one sourcing data from 0x0100b180. All three P5 call sites for this pair lie behind record flag bit 2. That flag is clear in all archived one-, six- and seven-record examples. None of these ten modeled leaves clears 0x0100b034. Scope limited to the ten nearby page-shift functions and static records. Other agents and runtime record changes remain unresolved.

### Dec 14 — 4800S list routing differs from BC
scripts/prox_flags.py and logs/xtensa/prox-flags.txt compare seven corresponding helper pairs using resolved literals. Four match exactly. For ID 11 the 4800S helper 0x1b7f0 reads and writes 0x0100b008, whereas P5 0x1c1dc reads there and writes 0x0110b008. The three-record 4800S list has flags 1, skipping the bit-1-controlled set at 0x27d39. The separate seven-record list uses flags 3 and repeats ID 0x29. No list sets bit 2. That seven-record handler brackets the second walker with pulses at 0x0221f004 and 0x01f3800c. Invocation remains unverified. Shared page IDs do not imply interchangeable register destinations or successful GPU startup.

### Dec 14 — Conditional alternate destination mapping
scripts/event_destination_names.py and logs/xtensa/event-destination-names.txt use two checksum-valid BC discovery profiles, five partial Linux offset headers (some neighboring revisions) and the assumed linear SMU window at 0x01100000. Neither 0x0110b008 nor 0x01112008 has a match. Of eight flag-1 candidates only ID 0x28 overlaps a named register, 0x01128008 = mmDB_DEPTH_VIEW. ID 0x28 is OSSSYS by source page. This cross-block coincidence cautions against assigning destination semantics from source page identity. The apparent shader and ring overlaps at 0x0110b180 and 0x0110c180 belong to flag 4, absent in these lists. No evidence that the hardware decodes these stores as graphics context writes or that these overlaps enable compute.

### Dec 14 — Robin3 transfer and additional short-stride routine
scripts/event_stride.py reproduces logs/xtensa/event-stride.txt. Robin3 at 0x1c0cc agrees with Robin5 and all five 4700S primary builds on the hypothetical ID 11 transfer from 0x0100b008 to 0x0110b008. The earlier ten-helper search selected shifts by 12. A further call after the bit-2 branch shifts by 7 (128 bytes per ID). It clears the low two bits at 0x01100700 for ID 11 and 0x01100a80 for ID 18 on these seven builds. The 4800S uses addresses lower by 0x100000. This operation therefore targets a different word from the 4096-byte stride helper in the same branch. The reviewed records leave bit 2 clear. No live access or evidence of an activation route.

### Dec 14 — Three per-page masks
scripts/event_restore_masks.py and logs/xtensa/event-restore-masks.txt. Across BC P5 and five 4700S images the first walker calls 0x17ec and 0x1818 before checking record flags. For ID 11 these clear low halves at 0x0100b1e4, e8 and ec then store 0xffff at 0x0100b220. The second walker ORs three computed masks into the first three words via 0x1698. P5 0x1be98 looks up each bit via 0x116c against 67 records of 20 bytes indexed by 0x1be18. None of the eight observed (page,0) pairs matches any archived descriptor in any build. Even page 15 requires second key 62. Thus the predicted OR operands are all zero if keys remain unchanged. The OR still issues a write and independent changes remain possible. This also happens on the working platform's public firmware family, so missing descriptor matches do not explain the platform difference. ID 11 is hypothetical on the 4700S. No hardware tested.

### Dec 14 — Graphics-specific internal command 8
scripts/event_command8.py and logs/xtensa/event-command8.txt. P5 0x1fed1 and C03 0x1f5e5 call 0x1b4f8 only for ID 11 with bit 2 of SMU-local 0x032000e8 clear. The P5 six-record path supplies ID 11 as record three. For that record the internal command 8 data pair is (11,1). Commands 7 and 6 bracket record processing under separate samples of the same guard. All use 0x10d0 and the same status address and lock as command 9. The wrapper retries on minus one and completion can wait indefinitely. All five 4700S builds retain this branch but each sole decoded direct caller of the first walker passes one record with ID 18, so it skips command 8. This is a distinction between retained code and selected data. The receiver's action is unknown. This internal command is not established as a host mailbox operation or a replacement for the separate handshake.

### Dec 14 — Command 8 timing limits the lead
scripts/event_command_order.py and logs/xtensa/event-command-order.txt. Robin3 and Robin5 slot zero first call restore. If state is already 2 the routine returns early. On full transition the handshake poll and state-2 setter precede return. Only then can this callback's first record (0b0003) reach command 8 with guard bit 2 clear. Both reconstructed direct call8 closures from restore have 70 entries and exclude the walker and command-8 wrapper. Nearest-entry attribution excludes indirect control flow. This discounts command 8 as the trigger of that same restore. Other invocations, including P5 six-record paths, are not globally ordered by this result. The 4800S callback also calls restore first and can select command 8 for 0b0001, with a different guard address. No evidence of live command receipt.

### Dec 14 — Independent command 8 eligibility
scripts/event_bank2.py and logs/xtensa/event-bank2.txt. Reconstructed bank 2 dispatch via 0x13d0 using archived zero-based descriptor indices 44 and 45. Both enabled entries use keys (108,62) and bits 2 and 5 respectively. Their argument words 0x363e and 0x2363e select 0 and 1. In P5 selector 1 skips the four callback tables but the same sampled status at 0x01f38040 still goes to 0x1fcac. With status bit 4 set this can reach the six-record list independently of restore in that invocation. Selector 0 with bits 0 and 4 set can reach both lists in seven then six order if polls and calls return. Command 8 remains conditional on its separate guard. All five 4700S builds retain both descriptors but the second helper returns immediately. The other P5 route at 0x2021c still has no verified caller. Synthetic cases establish no global chronology, live status or effect.

### Dec 14 — Initialization of event descriptors 44 and 45
scripts/event_bank_init.py and logs/xtensa/event-bank-init.txt. Entry call at 0xe0c to 0x11bc appears in the P5 and C03 entry listings and has identical bytes in all six builds. The initialization loop includes both rows. Their predicted writes set up 0x0106c1f8 with 0x03b30008 and 0x0106c204 with zero, then OR bits 2 and 5 respectively into 0x0106c1ec. Together with rows 42 and 43 this gives an OR mask of 0x36. The later 0xffff store goes to distinct 0x0106c218. The known direct 0x173c clear paths use page 4, list pages excluding 108, or a generic helper without a recovered direct caller. Runtime masking remains unresolved. Bank 2 reads 0x03030008, which differs from the programmed word in its high bits. No physical alias or event delivery inferred. Thus initialization of these descriptors does not distinguish the platforms, while their downstream callbacks do.

### Dec 14 — Combined bank 2 dispatch
scripts/event_mixed.py models 15 nonempty subsets of mask 0x36 per build with separate samples for status and source key (108,62). At 0x1450 the lowest bit selects a worker, while the whole 16-bit mask is queued. Assuming normal dispatch at 0x13d0 this processes the remaining bits in ascending order. Mask 6 therefore selects worker 2 and rows 42 then 44, while mask 4 selects worker 7 and row 44. No simultaneous delivery measured. scripts/trace_bank_peer.sh and logs/xtensa/peer-*.instructions.tsv resolve rows 42/43 on P5 and C03. Their first helper returns immediately. The second uses a distinct eight-slot table for selector zero, with nonstub callbacks only at 4 and 5, and addresses 0x01f38140 through 0x01f3815c. See logs/xtensa/event-mixed.txt. No proof of a GPU effect from these two callbacks.

### Dec 14 — Peer callback destinations
scripts/event_peer_targets.py and logs/xtensa/event-peer-targets.txt trace both callback slots across six firmware bodies. Slot 4 reads 0x01f38150 and selects the 0x02580108 status block. Slot 5 reads 0x01f38154 and selects 0x02180108. Low pair 1 or 2 returns directly, while 0 or 3 reaches the previously traced paired state routines. Conditional updates to 0x0115abf0 affect bits 4 and 3 respectively. Neither selects the bit-1 operation seen on P5 graphics restore. This narrows the mixed-event hypothesis to possible indirect effects. The block functions and runtime delivery remain unverified.

### Dec 14 — Callback lifetime
scripts/event_reset_slots.py and logs/xtensa/event-reset-slots.txt. Both event dispatchers include calls through a helper to 0x1b204, filling 40 slots on P5 and 38 on the five 4700S builds with immediate-return routine 0x1b220. This includes 0xc758 used by the P5 feature-6 callback. Both P5 six-record paths also call the reset after the first walker returns. Persistent installation across these events cannot be assumed. Later re-registration and runtime event timing remain unknown.

### Dec 14 — Slot registration across resets
scripts/event_install.py and logs/xtensa/event-install.txt scan all byte offsets for CALL8 to 0x1b1e4. All 265 matches coincide with decoded calls and have local immediate slot and literal handler candidates. P5 has 50 sites versus 43 per 4700S build. P5 registers slot 0x16 at 0x2aef1 and 0x2b129, slot 0xb at 0x26eed and 0x2b121. No such registrations appear in the five 4700S scans. P5 restore 0x2b0f4 tests active bit 6 before reinstalling both. Reset 0x1dd10 also zeros the active word at 0xccb8 read by 0x1dd34. Consequently the restore branch requires the feature to become active again following a reset that cleared it. This is a local data dependency, without a verified live ordering. Operand recovery uses nearby straight-line assignments and excludes indirect or inline stores. Slot IDs may differ across builds.

### Dec 14 — Test for relocated callbacks
scripts/event_slot_match.py and logs/xtensa/event-slot-match.txt compare 41 distinct registered slot/target pairs on P5 against 37 in each 4700S build. After normalizing address operands 19 to 21 pairs per build match at their original slot and none at another slot. The closest short candidate to slot 0x16 is itself an exact normalized match to P5 slot 0x17, sharing lock and release structure. Separate whole-body searches allowing any CALL8 bytes and relocated literal loads recovered P5 0x25f2c and 0x2b094 at their expected addresses and neither pattern in any of the five 4700S builds. This argues against simple relocation. Recompiled equivalents and alternative implementations remain possible.

### Dec 14 — 4700S-specific slot 0x10
scripts/slot16_feedback.py and logs/xtensa/slot16-feedback.txt tie the extra registration to feature 34 on all five 4700S builds. Decimal slot 16 differs from P5 slot 0x16 (decimal 22). Two 44-byte filter records initially sample the same local float. C03 0x25852 stores a sum there. The conditional outputs use eight SSXU stores with stride 0x3c4, matching CPU record spacing. With archived selectors and standard indexed update, C03 first destinations are 0xd3ac and 0xd3b0. These are local data addresses. The stride alone cannot establish ownership. No direct graphics wake operation in this handler. Runtime input pointers and enable state remain unverified.

### Dec 14 — Internal command receiver search
scripts/event_receiver.py and logs/xtensa/event-receiver.txt screen 140 distinct file contents under extracted/psp for four exact little-endian addresses. Only seven primary SMU payloads contain the 0x01210600 literal. Six distinct secondary wrappers contain zero-filled interiors between their first eight body bytes and final word. In six primary listings the forward literal-based scan finds 24 accesses per build and four writes to 0x01210718. Three issue commands, one clears bit 31. The nonwaiting helper at 0x1070 has one decoded direct caller per build passing 0xfe and first word 0x5b27c. No identified receiver sets completion in these paths. Different address mappings, compressed or opaque content, computed accesses and hardware remain outside the screen. No attribution of command 8 to PSP or another controller is justified.

### Dec 14 — Internal 0xFE path
scripts/fe_clock_targets.py and logs/xtensa/fe-clock-targets.txt compare two BC builds and five 4700S builds. Both platforms clear 0x0115f974 during restore. P5 rejoins the state-2 skip path and passes one to 0x1c668. After submitting 0xFE the helper writes one at 0x1c69c and reads back at 0x1c6a5 without checking equality. Robin3 has the same extra target. All five 4700S helpers share the other six write targets. Forward literal tracking found no second 4700S store to this address. Computed accesses remain possible. The register function is unknown. On the full P5 path this follows the handshake, so it cannot explain how that earlier handshake starts. Offline analysis only.

### Dec 14 — Group 7 placement
scripts/fe_group_fit.py checks 56 group records against logs/xtensa/fe-clock-targets.txt. In both BC builds all eight FE targets (including the first read) equal group base + field at +0x34 + 0x10 in the 0x01100000 window. P5 0x23d94–0x23dc6 uses that field without the extra 0x10 for a bit 8 poll on one branch. All five 4700S builds retain the group 7 descriptor predicting 0x0115f974, yet only groups 0–6 appear in their FE sequence. Group 7 contains selectors 25 and 26. This identifies a repeated clock-group pattern. It does not show a computed store, the function of the bit, or whether the group is physically implemented. See logs/xtensa/fe-group-fit.txt.

### Dec 14 — Group 7 wrapper reachability
scripts/group7_edges.py and logs/xtensa/group7-edges.txt identify both explicit group 7 transition wrappers in all six primary listings. Their guard aliases descriptor byte +0x14, initially 1 in every file. C03 0x23dbc requests 1 and 0x23ddc requests 0 via 0x23228. P5 equivalents are 0x2490c and 0x2492c. Raw CALL8 scanning found two callers of the P5 zero wrapper at 0x2b3a4 and 0x2c59f and none of the other eleven wrappers. No exact 32-bit wrapper pointer in its corresponding body. Generic indexed calls, alternate entry points and computed targets are outside this result. The initial local flag cannot establish actual clock status. P5 0x23d78 uses offsets 0x164, 0x150 and 0x158 for group 7, distinct from FE offset 0x174. No live changes.

### Dec 14 — Indirect group 7 zero request
scripts/group7_sweep.py and logs/xtensa/group7-sweep.txt connect feature 4 set to callback slot decimal 25 on P5 and all five 4700S images. Slot number and selector number are separate namespaces. C03 0x23338 registers 0x232cc. Its eight-group loop requests zero via 0x23324 unless a selector in the group has byte +2 nonzero AND byte +24 zero. For group 7 these are selectors 25 and 26. The stored bytes are all zero, but restore refreshes +2 from bits 26:20 at 0x0115f920 and 0x0115f948. If either read returns all ones and its +24 stays zero, the loop skips group 7. Otherwise a zero request still short-circuits if the cached group flag is already zero. No trace establishes these reads, callback timing or actual execution on the board. This path bypasses the dedicated wrapper, omits its preliminary stores and does not supply the missing FE write or BC handshake.

### Dec 14 — Group 7 state-one selector coverage
scripts/group7_selector_domain.py and logs/xtensa/group7-selector-domain.txt trace the shared clock setter (C03 0x22d40, P5 0x23890). The C03 0x29a30 loop advances 12 bytes per work record and four per selector, reading 20 words at 0x12cd0. The ordered IDs match across six builds and cover 0–13 and 19–24. Eight fixed calls supply 14–18. Frequency wrapper callers add 2 and 0 on all builds. P5 alone adds 25 via restore and two additional direct calls. Thus the resolved stock 4700S inputs cover exactly 0–24, excluding both group 7 selectors. No direct caller or full address pointer found for the remaining forwarding wrapper (C03 0x22e58). This is static coverage with stored table values. Runtime table changes, indirect callers and branch execution remain unverified. Next check other references to the selector array for possible changes.

### Dec 14 — Runtime selector and value separation
scripts/group7_runtime.py and logs/xtensa/group7-runtime.txt compare the five routines loading the selector structure directly in each of six images. Their instruction shapes agree after masking long addresses. The 20 IDs occupy base+8 through +0x57. The bulk profile loader and single request both target floats starting at +0x14c with stride 12. All 120 computed destinations are outside the ID array. The worker copies values to +0x5c with stride 12 and updates the mode at +0. The remaining two routines have no direct stores in the listed families.

C03 0x29cb0 takes a one-based row number 1–20 from the upper half, with the low half converted to float. Rows 12 and 13 map to selectors 19 and 20 and take a separate reply path without storing. Raw Q0 0x10 and Q3/Q4 0x1d share this handler on C03. C03 0x29a45 skips the worker loop when current and requested mode words match. Even a normal successful reply therefore cannot establish a hardware clock change. This narrows the stock configuration hypothesis. The check excludes neither indirect writes elsewhere nor changes to selector descriptors. No commands were sent.

### Dec 14 — Indexed selector descriptor writes
scripts/clock_index_fields.py and logs/xtensa/clock-index-fields.txt extend the earlier fixed-address scan to symbolic 28-byte selector indexing. Across each of five 4700S images and P5, 19 of 22 same-source SUBX8 sequences resolve to selector fields. The remaining three immediately scale by eight again (56-byte stride). Per image the scan finds eight group reads, one member read and seven address reads. All nine matched stores are byte stores at offsets 2, 3, 6, 24 or 25 or a four-byte float at 16. For valid indices none overlaps group/member at 0–1 or register address at 20–23. No stock remapping route found in these indexed paths. Linear propagation loses joins, loop-carried pointers, other indexing idioms and indirect copies. No inference about physical fuses or live clock behavior.

### Dec 14 — Conditional evidence from group 7 waits
scripts/group7_wait_matrix.py and logs/xtensa/group7-wait-matrix.txt test 24 synthetic cases against decoded branch conditions. The shared restore tail writes 0x10000 to 0x0115f958 without an immediate readback there. The optional group transition requests the same value and waits for bit 16 clear there after requiring bit 8 set at 0x0115f964. Selector 25 separately waits for bit 16 SET at 0x0115f920. P5 0x238b2 skips the group transition if the local flag is nonzero. Its stored initial value is one in all six builds. For a stable zero flag a constant all-ones response stalls at 0x0115f958. For flag one it passes the selected waits without demonstrating hardware response. Constant zero fails in both cases. This models only those predicates assuming the helper calls return and the cached flag stays stable. Actual boot flag unknown. Only P5 has a traced restore call with selector 25. These clock addresses differ from the GC registers observed on the SSD.

### Dec 14 — Clock coverage in historical 13fd captures
scripts/group7_capture.py and logs/xtensa/group7-capture.txt match group 7 base 0x5f800 in all six SMU tables to both checksum-verified BC discovery profiles at CLKB 11.0.1 instance 0 (HWID 47). Groups 0–2 match CLKA instances 0–2. This donor mapping cannot establish 4700S hardware availability or a specific clock function. Five historical 4700S captures contain 5,191 read records at only 33 distinct direct offsets after converting driver indices to bytes. Zero fall in the eight 0x800-byte windows beginning at the group bases. The selector trace contains 2,560 distinct index words from 0x8fff0000 to 0x8fff27fc. The combined run has 16 reads at four changing SMUIO addresses outside those windows. The archived all-ones GC results cannot be assigned to CLKB. No new hardware access.

### Dec 14 — CLKB input reaches two graphics writes
scripts/gop_clkb_scope.py and logs/xtensa/gop-clkb-scope.txt replayed 12 synthetic cases in Unicorn with the same BC ROM and two native GOP interpreters (P5 and C03). With gate zero and synthetic average 11, only one access in the 0x5f800–0x5ffff window occurs, a read at 0x5f9c8. Varying that input between 0, 10000 and all ones changes two write values at 0x9dc0 and 0xa81c. ATOM table 22 reads at 0xa9ae and uses the parameter again at 0xaa89 before masking index 0x2a07 at 0xaaac. Donor GC base 0x1260 plus archived GC 10.1.0 header offset 0x17a7 (index 0x2a07) suggests GCEA_DRAM_WR_LAZY by analogy. Both interpreters complete even with all ones. Gate 512 omits that CLKB access altogether. No observed CLKB write on these paths. These injected ROM replays establish data dependence only, with no board measurements or proof of native dispatch on 4700S.

### Dec 14 — CLKB repeat test
scripts/gop_clkb_repeat.py and logs/xtensa/gop-clkb-repeat.txt link two emulated GOP outputs to the P5 full-word save/restore pairs at context offsets 0x22c and 0x2b4. Both interpreters used the BC ROM. Only these words carried over in the synthetic model. With average 11, repeating input 10000 was stable and repeating after zero converged. After 0xffffffff then 10000, 0xa81c converged but 0x9dc0 retained XOR 0x14c000 from zero seeds or 0x144000 from header seeds. ATOM masks at 0xa98e and 0xa9e5 preserve bits 14 and higher. GC 10.1 header names suggest stall mode and decrement rates among the differences. Hardware writable masks, actual CLKB input and ordering remain unknown. No evidence that this sequence happened on either board or explains loss of boot. A repeated initialization in a future simulation should track prior register contents.

### Dec 14 — ABL input bounds for the arbitration replay
scripts/abl_gop_bounds.py and logs/xtensa/abl-gop-bounds.txt feed P5 ABL4 output into the P5 GOP with synthetic reads and the assumed scratch mapping. Refactored abl_scratch12.py and reproduced its previous log exactly. The four bit fields give an arithmetic maximum of floor((63+127+63+63)/4) = 79. At average zero both CLKB inputs give 0x1 at 0x9dc0. At averages 63 and 64 the second write changes from 0x3f01 to 0x4001 before the CLKB sample. Bit 14 can therefore originate from the average itself. It cannot independently identify a failed clock read. No observed board values for this combination. The example 11 and clock value 10000 are synthetic and the matching P5 scratch producer sequence was absent in the four distinct 4700S ABL4 bodies previously checked. No basis to attribute the failure to this mechanism.

### Dec 14 — Scratch 11 handling differs across interpreters
scripts/clock_div_compare.py, logs/xtensa/clock-div-compare.txt and disassembly/clock-div.asm compare two native UEFI interpreters using BC ATOM with the archived Linux module's isolated division tail. Opcode 39 resolves via ELF section-relative relocation 0xc290 to .text+0x19fb0. Linux sets both outputs to zero for a zero divisor. With synthetic scratch 11 values 0 or 128 both GOP replays raised an emulator exception after 271 I/O events at P5 +0xc8bb and C03 +0xcd25. Values 1, 50, 127 and all ones completed. This extends the previous P5 pre-DIV stop. The Linux test supplies decoded operands and does not execute the full startup path. A zero fallback provides no assurance of correct timings. No captured 4700S scratch value or evidence its normal boot used the donor ROM.

### Dec 14 — Linux POST applicability
scripts/donor_post_gate.py, disassembly/donor-post-gate.asm and logs/xtensa/donor-post-gate.txt replay the archived custom module in Unicorn. In 16 non-VF combinations only ipd_13fd_no_vbios=1, discovery=2 and 1002:13fd took the special skip edge to false. Other cases stopped before ordinary flag checks. Six isolated scratch decisions match inverse bit 9. C03 post-preparation BAR5 0x14c was zero, which would request POST under the donor scratch mapping if the normal scratch test were reached. That probe stopped at invalid discovery before POST. The special no-VBIOS path skips POST even with scratch clear. Neither result establishes execution of Linux ATOM division on 4700S. Synthetic globals, tracing prologue skipped and return thunk modeled. No driver loaded.

### Dec 14 — High index state across firmware and Linux
scripts/gop_high_index.py and logs/xtensa/gop-high-index.txt cover 24 native GOP replays with BC ROM and synthetic missing table header. In both interpreters scratch 7 bit 9 clear results in an MM_INDEX_HI write before 519 modeled memory operations. Bit 9 set leaves the high index untouched while still issuing one read and 518 writes. Under the Linux 31-bit split, a stale zero would shift those accesses down 2 GiB at 4096 MiB or 4 GiB at 6144 MiB. This is postprocessing of the address trace, with no simulation of feedback from shifted memory. The 256 and 512 MiB cases require zero. The archived C03 selectors trace explicitly writes zero at dword 6 before the first data read, matching Linux amdgpu_device_mm_access initialization. Stale GOP high index therefore cannot account for that failed scan assuming the write took effect. The invalid discovery signature alone establishes no GC state.

### Dec 14 — Register layout sensitivity
scripts/capture_mask_check.py and logs/xtensa/capture-mask-check.txt compare raw 13fd readings against unions of named header fields using both donor discovery bases. With GC 10.1.0 headers all 19 observations across five GC addresses have set bits outside the named masks. The 11 framebuffer readings have high byte ff while paired BC values and six 4700S MMHUB observations fit their 24-bit fields. GC 10.3.0 as a sensitivity check changes all three framebuffer offsets by -0x90 bytes to locations absent from the sample. Both headers retain the same two GRBM addresses. STATUS2 gains full bit coverage in 10.3.0 while STATUS3 still has 0x0ffe101f outside defined fields on all four reads. Thus a framebuffer layout mismatch alone cannot explain the status readings. Unnamed bits have no assumed mandatory readback. Donor GC is 10.1.3, the actual 4700S layout remains unverified, and this result establishes neither fusing nor physical failure.

### Dec 14 — Raw status operand comparison
scripts/status_operand_window.py and logs/xtensa/status-operand-window.txt scan every byte of eight primary SMU bodies for Xtensa L32R followed within 99 bytes by a same-base L32I resolving to 0x01108008 or 0x0110801c. Replacing literal displacements with their referenced values yields identical 26-byte conditional sample sequences in C03, board 046E and both BC bodies. A different 97-byte sequence sampling STATUS2 three times matches both BC builds and 4800S only. No additional candidate surfaced outside previously identified code. This independent byte scan does not require discovery profiles or function boundaries. It misses computed, forwarded and distant references. Shared operands support the proposed addresses, subject to the SMU to host mapping. Presence of these instructions does not establish dispatch or live status.

### Dec 14 — Link entry reachability
scripts/link_entry_scan.py and logs/xtensa/link-entry-scan.txt expand the CALL8 check to raw direct CALL0/4/8/12 and J encodings plus L32R followed by one or two ADDI/ADDMI operations within 95 bytes. The 4800S link entry at 0x27e58 has no hits. The preceding VM helper returns at 0x27e53. The adjacent 0x27f80 state setter provides four positive direct controls. Both BC link functions have the previously known wrapper call. An apparent second P5 CALL4 at 0x2b8db starts inside a three-byte CALL8 at 0x2b8d9 and is excluded on the decoded path. Neither BC outer wrapper had a matching reference. Longer calculations, external dispatch and non-entry transfers remain unresolved. Treat the link routine as retained code with unverified use.

### Dec 14 — Handshake reachability cross-check
The prior-turn summary said its findings had been added to the notes, but no matching entry was present in PROGRESS.md. This entry corrects that. Rechecked scripts/link_entry_scan.py output and logs/xtensa/link-entry-scan.txt. The scan does not establish a path to the missing handshake. `bit2-transfer-operands.tsv` confirms 0x0100b034 also appears in shared, unrelated bit-2 transfer code on both BC-250 and 4700S. Therefore a raw address reference cannot establish that the BC handshake is present. The 4700S transfer uses 0xfff00009/0xfff0000a, and no observed equivalent writes the BC handshake constant to 0x0100b00c. Static caller scans remain incomplete for computed dispatch. No register writes or hardware tests performed.

### Dec 14 — PSP-wide handshake constant screen
Scanned 490 extracted PSP-tree files for exact little-endian 0x75767570 and 16-bit halves 0x7576/0x7570. The exact dword occurs zero times. Halfword hits occur in many BIOS, ABL and trustlet files, including 4700S builds, so they are nonspecific byte matches and do not establish handshake code. This is a raw byte scan, not a disassembly of all PSP payloads. Encrypted, compressed or differently encoded routines may not expose constants. The five 4700S signed SMU bodies remain the strongest comparable executable samples for this question.

### Dec 14 — UEFI-wide exact-literal check for an SMN-side wake path
Added `scripts/scan_uefi_handshake_literals.py` and its output `logs/xtensa/uefi-handshake-literal-scan.txt`. The script deduplicates by SHA-256, then checks 41 top-level UEFI images and selected extracted modules for exact byte encodings of 0x0100b00c, 0x0100b034, candidate fabric addresses 0x0900b00c/0x0900b034, and 0x75767570 in either byte order. No 4700S image/module contains these literal byte strings. The BC 0x0100b00c occurrences are in UEFIExtract's `1 Padding` node; the 4800S 0x0900b00c hits are in `2 Padding`. Therefore this scan found no BIOS-executable copy of the specific wake write/handshake and no new host-side path. This is only exact-literal screening; calculated addresses, other encodings and opaque code remain outside scope. Offline only; no hardware/register access.

### Dec 14 — Host-side SMN route and unsafe prototype audit
Added `logs/host-register-prototype-audit.md`. Disassembly confirms the 4700S contains generic x86 Data Fabric indirect read/write helpers, but neither their endpoint mapping to SMU-local 0x0100b00c/0x0100b034 nor a 4700S startup effect is established. Existing caller screening excludes the known function-1/offset-0xd0 pair from all 312 direct calls in six 4700S images, subject to heuristic limits. Review also found legacy scripts targeting PCI config B8/BC on the GPU function or seeking to an SMN address as though it were a config offset; local AMD ATL source shows different FICAA/FICAD arrangements and a northbridge link. The kernel-module functions are no-ops and the C demo only prints. Preserved seven runnable Python prototypes with SHA-256 under `archive/unverified-register-prototypes/` and replaced their active paths with fail-closed notices. This reduces risk to the working BC-250 and prevents mistaking the prototypes for evidence. No hardware scripts were run; no register writes.

### Dec 14 — Corrected host-side route: signed SMU Q3 SMN commands
Cross-checking BC-250's EFI caller against all saved 4700S queue maps found Q3:0x2a, 0x2b and 0x2c handlers present in C03, C06, C07, C0A and board-stock 046E. Each entry has gate value 0x0201. C03 disassembly shows the read handler using helper 0x29f8, the address setter storing an argument, and the write handler calling 0x2a74; BC P5 uses the same helpers. BC community EFI source labels these as SMN read, SMN write-address setup, and SMN write-value. This is a credible host-to-SMU route that was missed by the earlier host-access audit and makes “no software route without an SMU edit” too categorical. Still unknown: gate semantics, successful 4700S dispatch, address-space mapping, and reachability/effect of the two wake targets. This is offline static evidence only; no message or hardware write was sent. Detailed evidence: `logs/xtensa/q3-smn-access-handlers.md`.

Further reading corrected the BC unlock sequence: it reads/scans SMU SRAM via Q2:0x0a, updates transfer-table metadata via Q2:0x23, stages a fake table via Q2:0x0a, then passes key `0x37` to select a transfer-table record. The DMA payload word is zero; the BC BIOS3 forged-table layout is intended to place that word at local `0x7b3c`. Q3:0x28/0x29 are used only for post-unlock SMU-memory fixups. Q2:0x23 exists in all five saved 4700S bodies with gate 0x6, alongside Q2:0x0a; the secure Q3 handlers are present with gate 0x201. Q2 handler structures match closely across BC P5 and 4700S, but the BC utility's table pointer and dead-zone assumptions are not validated on 4700S. See the later correction below: C03's corresponding permission field is at `0x7af4`, so a version-correct port would require different layout values. No firmware or hardware was touched.

**Dec 14 correction — translated SMN targets and Q3:0x98 limits:** Re-audited the address mapping before considering any queue command. Static PMFW setup at `0x1b25c` writes the local-to-global page map at `0x03220000`; local page `0x010` maps to global page `0x090` in BC P5 and 4700S C03/C06/C07/C0A. Therefore the translation-consistent global-SMN candidates for the BC-local wake operands are `0x0900b00c` and `0x0900b034`. This supersedes earlier notes proposing Q3:0x98 with numeric target `0x0100b034` as an endpoint match. Although Q3:0x98's descriptor has required permission mask zero, this only passes one dispatcher check: it does not prove that the command can safely reach a desired endpoint. The handler writes fixed `0xff`, does not supply B00C's `0x75767570`, does not perform a controlled B034 bit-0 update or acknowledgement loop, and discards its readback. A community report of a host-side hang elsewhere in `0x090xxxxx` is a further reason not to probe blindly. No mailbox message or hardware access was attempted. Current conclusion: no safe, validated unmodified-firmware GPU-wake route has been established. Reproduction/evidence: `scripts/decode_mp1_smn_window_map.py`, `logs/xtensa/mp1-smn-address-map.tsv`, `logs/xtensa/mp1-local-to-global-smn-map-audit-2026-12-14.md`; corrected current interpretations in `REGISTER_MAP.md`, `SMU_PSP_ANALYSIS.md`, and `FINAL_REPORT.md`.

**Dec 14 correction — inherited fuse-bypass prototype is not a bypass:** Audited `fuse-bypass-4700s.py`, its `.backup` duplicate, shell wrapper and `verify-registers.py` without running them. The Python programs mistakenly seek SMN addresses as offsets in `/sys/bus/pci/devices/.../config`; this is not an SMN access transport, and the offsets exceed PCI configuration-space bounds. The fuse-bypass script contains writes despite this invalid mapping, so active paths were replaced with fail-closed notices after preserving originals byte-for-byte and recording SHA-256 hashes under `archive/unverified-register-prototypes/`. These files did not bypass PSP/SMU signatures and demonstrated no GPU activation. No hardware was touched. Detailed audit: `logs/fuse-bypass-prototype-audit.md`.

**Dec 14 follow-up — BC-relative transfer pointer candidates:** Re-ran `scripts/audit_smu_smn_unlock_route.py` and refreshed `logs/xtensa/q3-smn-access-audit.txt` (reproducible output). Parsed the final `a14` data root used by each Q2:0x23 handler; BC P5 is `0x188a0`, C03 `0x184c0`, board 046E `0x184d0`, C06/C07 `0x184e0`, C0A `0x18500`. BC EFI documents its slot 243 pointer cell as `0x19780`; this matches `root - 0x50 + 243*16`. Applying that *assumed same layout and slot* yields candidates C03 `0x193a0`, 046E `0x193b0`, C06/C07 `0x193c0`, C0A `0x193e0`. Each is zero in its extracted image. These addresses are hypotheses for runtime writable state, not validated cells; key/state address and successful unlock compatibility remain unknown. No mailbox messages or register writes were sent. Detailed caveats: `logs/xtensa/q3-smn-access-handlers.md`.

**Dec 14 follow-up — secure Q3 write-address latch:** Added `scripts/audit_q3_secure_state_ptrs.py` and `logs/xtensa/q3-secure-state-ptr-audit.md`. Resolving the Q3:0x2b/0x2c L32R pointer literals shows the shared target-address latch is stored at local state base +4: BC P5 `0x8b0c`; 4700S C03/046E `0x8abc`, C06/C07 `0x8acc`, C0A `0x8adc`. This is direct static evidence that the secure-write helper has a valid, relocated state pointer in the 4700S SMUs, while also showing BC's internal addresses cannot simply be copied. It does not show the unlock gate accepts writes or identify the transfer-table/key scratch equivalents. No command was sent and no hardware state changed.

**Dec 14 follow-up — wake-register address-window mapping:** Added `scripts/audit_q3_smn_aperture.py` and `logs/xtensa/q3-smn-aperture-audit.md`. Q3:0x2a and Q3:0x2c handlers in BC P5 and all five 4700S/board SMUs call common read/write helpers. Their opcode shapes match; the helpers derive a page from the full high:low target and program selector `0x03220038`, then use aperture base `0x02c00000` plus the low 20 bits. Both wake addresses select page `0x10`, offsets `0x02c0b00c` and `0x02c0b034`. This corrects the earlier statement that high bits alias. Static mapping does not establish live aperture behavior or a handshake response. No mailbox messages or hardware writes were sent.

**Dec 14 follow-up — Q3 permission predicate traced (interpretation corrected below):** Added `scripts/audit_q3_dispatch_permission.py` and `logs/xtensa/q3-dispatch-permission-audit.md`. In all six sampled SMUs, descriptor tail `0x0201` is worker byte 1 plus required-mask flags 2, not a single lock value. Startup routine `0x1b024` samples bit 19 from internal address `0x012101c0` and stores it at context root + `0x64`. The first prose interpretation of the dispatcher branch was inverted; see the later correction on this date. The code labels bit 19 as security state but does not alone prove an irreversible fuse. No hardware commands were issued.

**Dec 14 follow-up — ungated Q3 fixed-value write:** Added `scripts/audit_q3_fixed_ff.py` and `logs/xtensa/q3-fixed-ff-audit.md`. Q3:0x98 has required mask zero in BC P5 and every saved 4700S/board image. It passes a host-supplied 32-bit SMN target through the common dynamic-page helper, but hardcodes the write value to `0xff` (width selector 2), then reads the same target. Static argument tracing shows `0x0100b034` selects page `0x10`, aperture `0x02c0b034`. This is a genuine existing-firmware write path that could reach the handshake control register without the gated Q3 messages, but it cannot write the required `0x75767570` timing value and does not provide a controlled bit-0-only request. Multi-bit effects and response are unknown; it is a research lead only, not a safe experiment. No command was sent and no hardware touched.


### Address-space correction — authoritative current interpretation (Dec 14)
The earlier Q3 notes incorrectly described SMU-local operand `0x0100b034` as the host-supplied fabric target and claimed it could reach the GPU handshake. The address-window helper does preserve page bits: local target `0x0100b034` selects page `0x10`, while candidate fabric target `0x0900b034` selects page `0x90`; both have aperture offset `0x02c0b034`, but different pages. BC runtime IP discovery gives GC segment 2 byte base `0x0900b000`, making `0x0900b00c/0x0900b034` plausible page-level counterparts to the same relative offsets. It does not prove register-by-register aliasing. Q3:0x98 remains a statically present, required-mask-zero handler that writes fixed `0xff` and reads back its supplied target; the code audit does not establish that the candidate address reaches the handshake register, nor that the command executes successfully on a retail 4700S. Therefore this is not yet a demonstrated bypass or a usable GPU wake path. No mailbox messages, register writes, firmware changes or board changes were made. See `scripts/audit_q3_fixed_ff.py`, `logs/xtensa/q3-fixed-ff-audit.md`, and the corrected `logs/xtensa/q3-smn-access-handlers.md`.


### Dec 14 — Q3:0x98 zero-argument guard cross-build audit
Added `scripts/audit_q3_zero_arg_guard.py` and `logs/xtensa/q3-zero-arg-guard-audit.md`. Across BC P5, stock 4700S board 046E, C03, C06, C07 and C0A, the handler reads its argument, branches around the fixed-`0xff` operation when the argument is zero, calls diagnostic helper `0x2268` twice, then (if those calls return) writes completion status 1. Every nonzero path reaches the arbitrary-target fixed-`0xff` writer and then reads the target. This confirms the same structure exists in saved 4700S firmware, but not live behavior. The community snapshot reports the zero argument causes an SMU hang; treat zero as unsafe. The source also shows the BC CPU-mask use supplies `0x0005a870` to its helper; this demonstrates one established SMU-window use but does not validate the candidate GPU address `0x0900b034`. `Q3:0x98` still cannot send the BC timing constant because its write data is fixed at `0xff`. No queue message was sent; the BC-250 was not accessed.


### Dec 14 — Direct PMFW-address interpretation of Q3:0x98
The exact numeric PMFW target `0x0100b034` passed to Q3:0x98 maps to page `0x10` and aperture `0x02c0b034`, the same mapped-window address reached by BC startup's direct target. This makes Q3:0x98 a plausible route to the B034 control address without assuming the separate `0x0900b034` fabric alias. The latter remains page-level only. Q3:0x98 is still limited to fixed `0xff`; it cannot reproduce the timing write at B00C (`0x75767570`) and does not establish acknowledgement or GFX wake. Zero argument is unsafe. No hardware commands were issued. Reproducible checks: `scripts/audit_q3_fixed_ff.py`, `scripts/audit_q3_smn_aperture.py`, `scripts/audit_q3_zero_arg_guard.py`.


### Dec 14 — Full-address caller confirmation
The archived BC DXE implementation calls Q3:0x98 with the full `MASK_REG=0x0115a870` argument (`Bc250CoreUnlockDxe.c`, `SendQueue3Message(MSG_WRITE_FF, MASK_REG, ...)`). This confirms that at least one published Q3:0x98 caller uses a full numerical SMN target, rather than always passing only its low 20-bit offset. The exact PMFW target `0x0100b034` is therefore a plausible argument and maps to page `0x10`/aperture `0x02c0b034`; that matches the PMFW mapped-window access. Static plausibility is materially stronger, but actual 4700S Q3 execution, register side effects, B034 handshake and GPU wake remain unverified. No message was sent.


### Dec 14 — Q3:0x98 is outside the secure-Q3 permission mask
Extended `scripts/audit_q3_dispatch_permission.py` to decode the Q3:0x98 descriptor from each of the six queue tables. Its required mask is zero in BC P5 and every saved 4700S/board image. Since the dispatcher checks that all required bits are available, zero passes this particular mask check even in the state where Q3:0x2a/0x2b/0x2c are rejected for missing bit 1. This corrects the overly broad conclusion that retail secure-Q3 denial blocks all SMN commands. Combined with the exact-target mapping and the published full-address Q3:0x98 caller, the fixed-`0xff` path is a credible unmodified-firmware route to try to write the numeric PMFW control address in future, but the B034 side effect and GPU wake remain unverified. It cannot provide B00C's `0x75767570` timing value; zero argument has a diagnostic/hang risk. No queue command or hardware write was performed. Reproduce in `logs/xtensa/q3-dispatch-permission-audit.md`.


### Dec 14 — Q3:0x98 startup-sequence capability matrix

Added `logs/xtensa/q3-98-startup-capability-matrix.md` to compare this handler against each missing BC-250 startup step. The handler is a static candidate for one fixed-`0xff` write and one immediate read; it is not the BC request/poll routine and cannot express the timing constant, bit-0-only update, acknowledgement loop, 64-bit post-ack transfer, or derived credit/configuration writes. If the handler were someday shown to produce a B034 response, that would be useful evidence for a live control endpoint but still would not prove initialized GFX or usable CUs. This tightens earlier wording that described Q3:0x98 as a route to "try": no command is proposed or authorized, and no board was touched.


### Dec 14 — Q3:0x98 does not return its SMN readback

Added `scripts/audit_q3_98_readback_disposition.py` and `logs/xtensa/q3-98-readback-disposition-audit.md`. In all six saved handlers, the `0x29f8` read result returns in caller `a10` under the Xtensa CALL8 windowed ABI, then the next instruction overwrites `a10` with the preserved request context (`a2`). The handler calls shared helper `0xfa8` with that context and completion value 1; the helper stores that value in the indexed context result slot. The archived BC EFI caller waits for `Q3_RSP` and exposes only its terminal status. Therefore Q3:0x98 itself cannot confirm a B034 readback to its caller; an independent read observation would be necessary. This does not prove the write has any hardware effect. Static-only; no mailbox command or hardware action. ABI reference: Linux Xtensa ABI Interface (see `SOURCES.md`).


### Dec 14 — Q3 generic SMN-read path cross-check

Extended `scripts/audit_q3_98_readback_disposition.py` to scan whole Q3 handler functions in all five saved 4700S/board SMUs for calls to generic read helper `0x29f8`, then decode descriptor permission bits from the extracted bodies. Only message `0x2a` and `0x98` call it in these images. Message `0x2a` requires permission mask `0x2`; `0x98` is unmasked but discards its readback and returns completion status 1. This means the apparent Q3:0x98 lead is not self-verifying, while the other direct Q3 generic-read handler is subject to the same secure permission gate as the write helper. This bounds only direct Q3 calls to helper `0x29f8`; it does not rule out other queues or access methods. Output: `logs/xtensa/q3-98-readback-disposition-audit.md`. Offline only.


### Dec 14 — live BC-250 Linux/Vulkan reference snapshot

Read-only inspection on the local Bazzite host confirms this is the reference BC-250 (`01:00.0`, `1002:13fe`, amdgpu). Kernel reports SMU 88.6.0, KFD `gfx1013`, 24 active CUs (2 SE × 2 SH/SE × 10 CU/SH configured), 48 SIMD and graphics/compute/SDMA rings. RADV enumerates `AMD BC-250 (RADV GFX1013)` on Mesa 26.3.1 via `vulkaninfo`; device-local and host-visible Vulkan heaps total about 14.91 GiB. DRM separately exposes 512 MiB visible VRAM and 15,466,496,000 bytes GTT; those accounts are not interchangeable. This establishes Vulkan device discovery and active compute queues, not a compute benchmark or LLM run. Existing `amdgpu.gttsize=14750` / TTM boot settings were only recorded, not changed. Full snapshot and caveats: `logs/live-bios/bc250-read-only-reference-2026-12-14.md`. No writes, workload or reboot.
## 2026-12-14 — legacy bypass script feasibility correction

Inspected the preserved original `bypass-smu-lock.py` against its actual I/O path. It seeks SMN addresses such as `0x0100b00c` directly inside Linux's PCI config file, which is not an SMN aperture and cannot perform the claimed register transaction; its GPU-ID search also does not match the Cyan Skillfish `13fe` ID and falls back to an unverified endpoint. The code neither edits signatures nor implements a PSP bypass. The current runnable pathname is a fail-closed notice; archived code remains for offline inspection only. Added a concise static audit at `logs/legacy-bypass-prototype-static-audit-2026-12-14.md`. No script, hardware access, register operation, firmware change, or board change occurred. A genuinely mapped host transaction could still be investigated separately, but even successful writes would not alone prove GPU wake or compute.

## 2026-12-14 — narrowed the host Data Fabric helper lead

Compared the 4700S `AmdFabricAriPei` read/write selector construction with the pinned Linux ATL FICAA/FICAD implementation. The PEI helper exposes Data Fabric component registers through a tuple (node/socket/die, function, 8-bit instance, register offset under 0x400); it does not accept a full 32-bit PMFW SMN address such as 0x0100b00c/0x0100b034. No mapping from either PMFW location to a DF function/instance/register tuple has been established. This removes the helper itself as a presently supported direct route, while leaving open a separate host-bridge SMN index/data mechanism if its 4700S topology and permissions can be documented. Updated `logs/host-register-prototype-audit.md`. Offline disassembly/source comparison only; no code was run, no register was accessed, and the BC/4700S hardware remains untouched.

## 2026-12-14 — separated nonfunctional SMU scripts from PSP exploit research

Checked the public `PSPReverse/amd-sp-glitch` repository against the separately audited pAMDora/ProjectSomnacin source. The former documents a 2021 voltage-fault-injection attack against Zen 1/2/3 PSP boot flows and explicitly requires target-specific constants; it is not a ready-made 4700S bypass or a GFX startup patch. Re-read the 39C3 transcript: although the event description advertises EL3 execution, the speaker describes EL1 execution as the practical result and says EL3 was not needed. This corrects shorthand that might mistake the `EL3Payload` filename or event blurb for proof that an EL3 path was used to activate GPU hardware. The old SMU bypass scripts remain nonfunctional as written; a real PSP compromise could create a new privileged research foothold but would not itself supply missing GPU startup behavior. Recorded the source distinction and evidence limits in `logs/psp-bypass-project-comparison-2026-12-14.md` and `SOURCES.md`. Read-only source review; no code executed, no hardware or firmware modified, and Gemini's folder was not accessed.

## 2026-12-14 — independent public 4700S experiment cross-check

Reviewed the current public bullo95 4700S lab journal as an attributed, non-peer-reviewed field report. It describes BIOS changes exposing PCI `1002:13fd` and 512 MiB UMA while sampled GPU registers remain `0xffffffff` and AMDGPU fails at GMC initialization; it also reports no GFX message handlers in public C06–C0A PMFW builds. The author reports that one host-side read in the mapped `0x090xxxxx` MP1 window froze their board and required power removal. This is a strong reason to keep that region off limits for blind host reads; it is not our measurement, not proof of permanent hardware damage, and not a result to reproduce on the BC-250. Added the source and explicit limits to `SOURCES.md` and `logs/public-4700s-journal-crosscheck-2026-12-14.md`. No hardware or firmware was accessed or changed.

## 2026-12-14 — current unlock-route synthesis

Added `logs/bypass-and-unlock-feasibility-2026-12-14.md` to separate three often-confused items: the invalid local PCI-config “fuse bypass” scripts (preserved and fail-closed), the real BC-250 EFI utility's Q2 transfer-table/debug-access sequence (static handlers exist on 4700S but its runtime-state portability is unverified), and Q3:0x98's fixed-`0xff` operation (not a substitute for GPU startup). Updated README and report summary to make the latest `0x010` local page → `0x090` global page mapping authoritative. Re-read the public EFI C source and queue disassembly; no source was run and no hardware commands were issued.

## 2026-12-14 — Q2 transfer key `0x37` dispatch trace

Ran Ghidra headless in read-only mode on the BC P5 and 4700S C03/C06/C07/C0A imported SMU bodies. Correctly resolved the Xtensa dispatch scaling (`addx2 index,index` = 3×index), then confirmed key `0x37` takes the same generic status/state stub in all five firmware bodies. Traced the BC tool's Q2:0x0A subcommand `0x23` through the C03 equivalent: it passes key `0x37` and DMA parameters to a shared-shape routine that finds or adds a keyed transfer-table entry and configures the transfer helper. The separate top-level Q2 message ID `0x23` edits table metadata; C03 has a structurally matching handler, but literals, roots and runtime queue state differ. This materially strengthens the *static software-path plausibility* of adapting the BC queue-unlock flow, not proof that it works on a 4700S. Its SRAM scan, table pointer/slot assumptions, live transfer, secure-Q3 access and GPU effect remain unvalidated. A temporary 2-byte-stride decode was invalid and has been segregated under `logs/xtensa/discarded-invalid-stride2/`. Evidence: `logs/xtensa/q2-transfer-key-0x37-static-trace-2026-12-14.md` and adjacent decoded/decompiled outputs. No hardware operation or firmware modification was performed; Gemini's directory was untouched.


## 2026-12-14 — BIOS3 runtime SMU hook portability audit

Validated the BC-250 BIOS3 `SMU_OFFCHIP_FW` 0.58.6.0 wrapper and body, parsed its queue table, and used Ghidra to verify the public repository's hard-coded Q3:0x22 hook at `0x1ba6e`. The patched instruction is inside the invalid-selector error path; its SRAM RPC stub at `0x12000` uses function pointer/arguments at `0x12080`, then returns via the BC3-specific `0x1ba76`. Queue-table plus instruction comparison found analogous, shifted Q3:0x22 paths in 4700S C03/C06/C07 and C0A; exact handler, candidate branch, and return offsets are recorded in `logs/xtensa/bios3-runtime-smu-hook-portability-2026-12-14.md`. The C03 Q2:0x23 ring base statically resolves to `0x184c0`, versus BC BIOS3's exact `0x18850`; transfer-table root and runtime exploit assumptions remain unknown. This makes a version-specific adaptation plausible enough for further offline analysis but does not establish a viable 4700S exploit or GPU recovery. SHA-256 manifest, extracted BC3 body, queue parse, disassemblies and read-only Ghidra outputs are saved under `extracted/smu/body-bc3/` and `logs/xtensa/`. No hardware was touched or firmware modified; Gemini's folder was not accessed.

### 2026-12-14 — C03 ring/table pointer geometry resolved statically

A deeper Ghidra trace matched the BC BIOS3 Q2:0x0A transfer helper to C03's helper, rather than relying only on P5 comparison. BC BIOS3 gets its transfer-table pointer through literal `0x18480 -> 0x19784`; C03 uses literal `0x18108 -> 0x193f4`. The corresponding ring bases are BC3 `0x18850` and C03 `0x184c0`. In both firmware bodies, the fake entry target is pointer slot minus four, exactly `0x0f30` from the ring base; with 16-byte ring entries, that is index 243 in each. This matches the upstream exploit's hard-coded index and resolves a key static porting uncertainty. It does not establish C03 runtime overwrite, table state, SRAM hole, `0x7B3C` gate equivalence, secure-Q3 access, or code execution. Added evidence to `logs/xtensa/bios3-runtime-smu-hook-portability-2026-12-14.md` and `SMU_PSP_ANALYSIS.md`; decompilation is retained in `logs/xtensa/bc250-bios3-q2-transfer-helper2.c.txt` and `logs/xtensa/c03-q2-dispatcher-deep.c.txt`. All Ghidra re-analysis was `-readOnly`; no hardware access or firmware modification.

### 2026-12-14 — C03 counterpart to the BC3 `0x7B3C` gate found

Decompiled the exact BC BIOS3 and C03 Q3 queue dispatchers and inspected their literal pools. The source utility's `0x7B3C` target is the BC3 dispatcher's state word at context root `0x7AD8 + 0x64`; C03 uses the same predicate but its root is `0x7A90`, making the corresponding target `0x7AF4`. The dispatcher restores required permission bit 1 when that word is zero, so the public tool's write-to-zero intent has a plausible C03 analogue. This also explains why searching only for literal `0x7B3C` in C03 was misleading. It materially improves static portability of the *permission-gate step*, while leaving the runtime ring corruption, dynamic state, safe executable stub placement, mailbox behavior and GPU recovery unproven. Saved exact decompilations to `logs/xtensa/bc3-debug-gate-refs` and `logs/xtensa/c03-queue-permission-path`; expanded analysis in `logs/xtensa/bios3-runtime-smu-hook-portability-2026-12-14.md` and `SMU_PSP_ANALYSIS.md`. Read-only offline work only; no hardware commands or firmware edits.

### 2026-12-14 — corrected C03 overflow target estimate

Auditing the old `audit_smu_smn_unlock_route.py` output against the actual Q2:0x23 handler found an unsupported extra `-0x50` adjustment in the earlier candidate table. C03 uses `0x184c0` directly as its ring base; entry 243 is `0x193f0`, and the separately traced transfer-table pointer slot is `0x193f4`, so the four-byte overlap target aligns exactly. Fixed the script to calculate `ring_base + 243*16`, regenerated `logs/xtensa/q3-smn-access-audit.txt`, and corrected the earlier candidate addresses in `logs/xtensa/q3-smn-access-handlers.md`. The other 4700S targets are still structural estimates; only C03's transfer-pointer slot was independently traced in this pass. No exploit was run and no hardware/firmware touched.

### 2026-12-14 — C03 runtime RPC hook parameters audited offline

Compared the public BIOS3 RPC stub to C03 Q3:0x22 and its queue-completion helper. C03 has a corresponding invalid-selector patch site at `0x1ba62`, return at `0x1ba6a`, and the same `0x0ba0 -> 0x7000` queue-base pointer. The `0x0fa8` helper is byte-identical across BC3 and C03 and writes status through the same descriptor layout used by the RPC stub. Selector sets differ, and a long Xtensa jump would overwrite bytes beyond the two-byte instruction, so replacement bytes/displaced instructions had to be rebuilt specifically for C03. Runtime writability/executability of `0x12000/0x12080`, queue behavior, and post-exploit state are still unknown. Added `logs/xtensa/c03-bios3-port-parameter-audit-2026-12-14.md` with confirmed versus unverified constants; no candidate had been assembled yet and no hardware/firmware was touched.

### 2026-12-14 — C03 volatile RPC bytes assembled and cross-checked

Used Ghidra 12.2's Xtensa assembler in a read-only project to assemble the public `rpc.s`. The BC3 hook and 72-byte stub exactly match the upstream embedded `patches.hex`. Reassembled a C03 candidate with hook `0x1ba62 -> 0x12000` and final return `0x1ba6a`; it changes the three-byte hook jump to `86 66 d9` and the stub's final jump from `46 8b 26` to `46 88 26`, while the preceding 69 stub bytes match BC3. Exported isolated `hook.bin` and `rpc_stub.bin` plus a manifest under `extracted/patch-candidates/c03-rpc-volatile/`; hashes are in `logs/xtensa/c03-rpc-candidate-sha256.txt`. This is a volatile SRAM candidate only, not a BIOS/PSP image or unlock utility. No hardware commands or flash writes were performed, and runtime SRAM execute permissions, exploit delivery, cleanup, and GPU effect remain unknown.

### Dec 14 — separated generic SMN helper from PMFW-local GFX bus

Followed the address path after the C03 RPC-candidate assembly check. The generic Q3 helpers (`0x29f8`/`0x2a74`) use the dynamic `0x03220038`/`0x02c00000` window; the BC startup routine instead accesses local Xtensa addresses `0x0100b00c` and `0x0100b034`. The local page map translates page `0x010` to global `0x090`, while the public 4700S journal reports a Q3 `0x98` attempt at `0x0900b100` hung the SMU. Therefore an arbitrary generic-helper call is not a validated route to replay startup. A narrower conditional lead remains: if the BIOS3-style volatile RPC path really yields SMU code execution on C03, custom Xtensa instructions could in principle issue local-bus operations directly. The current RPC artifact contains no such writes, and ring/gate/hook execution, safe sequencing, and any GPU response remain unproven. Added `logs/xtensa/rpc-to-local-gfx-window-audit-2026-12-14.md`; offline only, no hardware or firmware touched.

### Dec 14 — checked whether RPC payload size itself blocks startup-code porting

Read the upstream BC implementation paths rather than assuming the 72-byte RPC stub is the entire payload. `patcher.py` accepts multiple Intel-HEX segments, `smu_write_bytes` writes variable-length data into SMU SRAM, and `patches/link.ld` places helper code at many separate offsets. Thus, if the C03 unlock/write chain could be ported and a suitable SRAM region confirmed, the callable stub could theoretically dispatch a larger staged routine; code size alone is not the decisive blocker. This does not establish a C03 SRAM hole or a safe port of the BC handshake. Recorded in `logs/xtensa/rpc-to-local-gfx-window-audit-2026-12-14.md`; no payload containing GPU writes was built, and no board was touched.

### Dec 14 — quantified what a BC startup port would actually contain

Counted the saved P5 disassembly instead of treating the handshake as a standalone switch. The call sequence is followed by local B004/B008/B2E0 writes, a 42-byte add-with-carry helper, and an 840-byte helper containing 72 static store sites that replay a saved context before the state-2 setter (the companion snapshot structure is documented in the next entry). The 77-byte handshake itself polls forever if the response bit never appears. C03's preparation path has no identified counterparts for these BC routines; raw copying would also mis-handle PC-relative literals and data pointers. This weakens “just replay the two handshake writes” as a plausible complete GPU-start plan, while leaving a custom runtime implementation technically possible if the C03 volatile execution chain works and the structures can be reconstructed. Evidence: `logs/xtensa/bc-startup-runtime-port-dependency-audit-2026-12-14.md`, `c03-secondary-preparation-path.md`, and saved instruction/function TSVs. Offline only; no GPU-writing code was built or run.

### Dec 14 — found the BC credit helper is paired with a runtime snapshot

Followed the 840-byte BC helper one step further. Its companion `0x2a68c` captures register values from several internal windows into a structure rooted at `0x12f2c`; the restore helper `0x2a344` reads those same 63 fixed offsets plus 48 loop-generated fields (111 saved values total). The capture call at `0x2a075` is guarded by a status-field check. This means the big post-handshake routine is not a self-contained constant table that can simply be copied into C03: it replays a board/runtime snapshot. A new reproducible comparison script found zero L32R references to pointer `0x12f2c` in C03, while the same numeric data range is zeroed in BC P5 and has 39 nonzero words in C03; those bytes are not evidence of matching structures. Added `scripts/audit_bc_credit_context_table.py`, its TSV output, and details/corrections in `logs/xtensa/bc-startup-runtime-port-dependency-audit-2026-12-14.md`. Static-only; no payload or hardware operation.

### Dec 14 — checked BC snapshot MMIO windows against C03 literal references

Extended the prior check beyond the BC snapshot's SRAM context pointer. An exact `l32r` scan finds one C03 reference matching any of the six BC snapshot local-window bases: `0x0110a200` at C03 PC `0x1f79a`, in function `0x1f78c`. That routine uses the base at offsets `0x8c`, `0xd4`, `0x11c`, `0x120`, and `0x18c`, then reloads the register with a different base; BC snapshot capture instead reads `0x0110a200 + 0x200` in a loop and uses five other windows. This is a real numeric overlap but no matching capture behavior identified. Exact-literal scan cannot rule out computed/aliased C03 accesses. Reproduction: `scripts/audit_c03_bc_snapshot_window_overlap.py`; output: `logs/xtensa/c03-bc-snapshot-window-overlap.tsv`. Updated `logs/xtensa/bc-startup-runtime-port-dependency-audit-2026-12-14.md`. Offline only; no board interaction or firmware changes.

### Dec 14 — checked simple computed-address aliases for BC snapshot reads

Added a per-function constant-propagation scan for direct Xtensa loads/stores whose base comes from `L32R` plus simple moves/immediate offsets. BC's capture helper has 57 distinct resolved read addresses in its six internal windows. C03 has five statically resolved accesses in those same window ranges, and none of its loads target one of the BC capture read addresses. This makes the lone literal-base overlap less suggestive of a reusable snapshot routine. The scan does not resolve indexed addressing, arbitrary arithmetic, dynamic aliases, or data-dependent paths. It was later expanded to all distinct archived 4700S main-SMU images plus the 4800S body. Reproduction: `scripts/audit_bc_snapshot_platform_matrix.py`; matrix output: `logs/xtensa/bc-snapshot-effective-addresses-platform-matrix.tsv`; original C03-only output: `logs/xtensa/c03-bc-snapshot-effective-addresses.tsv`; analysis appended to `logs/xtensa/bc-startup-runtime-port-dependency-audit-2026-12-14.md`. Offline only.

### Dec 14 — extracted and disassembled 4800S SMU for an additional reference

Extracted signed, uncompressed PSP SMU body 0.4D.D.0 from the archived AMD 4800S image, recording wrapper/body SHA-256 in `extracted/smu/body/4800s-smu-manifest.json`, then analyzed it in Ghidra Xtensa LE 32-bit. A cross-platform constant-address pass found 29 accesses in BC's six snapshot-window ranges for 4800S, including 11 loads at exact addresses read by BC's snapshot helper; each audited 4700S image has five accesses and zero exact read-address overlaps. This is a new related-register lead, not evidence that the full BC capture/restore or GPU startup is present.

The 4800S body also has local `0x0100b008` zero/one stores in function `0x27e58`, accesses to `0x0100b018`, and two paths writing `0x0113ede4/e8` (RLC GTS offset pair). One helper at `0x281f4` adds 2 to a 64-bit source at `0x0115ac2c/30`, then stores at `0x0113ede4/e8`, structurally resembling BC's `0x2a9d4` helper but reading a different source pair. Ghidra found no direct references to `0x27e58` or `0x281f4`, so call reachability is unresolved; the large event/update path `0x1ecb0` is directly called by `0x1ec74` but is not identified as cold-start GPU initialization. No decoded 4800S access matched the BC `0x0100b00c` or `0x0100b034` handshake targets. Matrix outputs are `logs/xtensa/bc-snapshot-effective-addresses-platform-matrix.tsv` and `logs/xtensa/local-b-gfx-effective-addresses-platform-matrix.tsv`. Details and caveats: `logs/xtensa/4800s-smu-gfx-path-comparison-2026-12-14.md`; disassembly/decompilation and xref output under `logs/xtensa/`. Static only; no hardware or firmware changes.

### Dec 14 — narrowed static reachability of two 4800S GC-adjacent helpers

Scanned the full 262,144-byte 4800S SMU body for exact little-endian pointers to functions `0x27e58` and `0x281f4`; neither occurs, aligned or unaligned. The common eight-entry callback arrays used by indirect calls in `0x27a88`/`0x27b40` resolve to `0x279b8`, `0x27a08`, `0x27a18`, `0x27a28`, and `0x27a38`, not either helper. This supports “not in the obvious static callback path,” not “unreachable”: encoded/relative references and runtime-built tables remain untested. Added `scripts/audit_4800s_gfx_helper_reachability.py` and updated `logs/xtensa/4800s-smu-gfx-path-comparison-2026-12-14.md`. Static analysis only.

### Dec 14 — verified what the C03 “bypass” candidate actually injects

Re-opened the isolated artifact and feasibility audit after the question about whether the bypasses themselves inject GPU wake code. They do not. `extracted/patch-candidates/c03-rpc-volatile/hook.bin` is a 3-byte jump to `0x12000`; `rpc_stub.bin` is a 72-byte generic SMU RPC dispatcher that calls a supplied function pointer with five arguments and returns a result/status. Its manifest explicitly says it has not been run and does not change PSP-signed firmware. The public BC EFI unlock is a separate queue/debug-access technique; it does not supply the missing BC startup routine for 4700S. A custom volatile Xtensa payload could theoretically be staged and called if the unlock, SRAM placement, and ABI all work, but no GPU-wake payload has been built or validated. See `extracted/patch-candidates/c03-rpc-volatile/README.md`, `manifest.json`, `logs/bypass-and-unlock-feasibility-2026-12-14.md`, and `logs/xtensa/rpc-to-local-gfx-window-audit-2026-12-14.md`. Static artifact review only; neither board was accessed.

### Dec 14 — distinguished attempted wake scripts from the SMU RPC candidate

A closer source audit refines the prior clarification: some archived “fuse bypass”/“SMU bypass” prototypes do embed the *intended* BC handshake (`0x75767570` to local `0x0100b00c`, request bit 0 at `0x0100b034`, poll acknowledgement bit 1). They attempt those operations through Linux PCI config-file seek/read/write, which is not an SMN access aperture and cannot perform the stated transaction. The prototypes also stop before the full BC post-ack credit/context and GTS setup. This differs from the newer C03 RPC candidate, whose 3-byte hook and 72-byte stub contain no GPU register writes. Corrected `logs/bypass-and-unlock-feasibility-2026-12-14.md` to make the distinction explicit. Source-only review; no prototype was run and no hardware was accessed.

### Dec 14 — classified all archived bypass access methods

Expanded the source audit from two representative scripts to the full archived prototype set. They fall into three groups: direct seeks to large SMN-looking offsets in PCI config files; assumed `0xb8/0xbc` index/data transactions against GPU PCI functions; and C/logging stubs with no transaction. The first is not an SMN aperture. The second conflicts with the pinned Linux/ATL host-bridge FICAA/FICAD access model (the examined paths use `0x5c/0x98` or `0x8c/0xb8`, not GPU-function `0xb8/0xbc`). Several scripts contain the handshake values, but none proves delivery, and none includes all BC post-ack setup. Added a per-file mechanism table to `logs/legacy-bypass-prototype-static-audit-2026-12-14.md`. Offline source review only.

### Dec 14 — clarified what “injecting the wake sequence” could mean

Rechecked the upstream BC BIOS3 unlock source and the isolated C03 RPC artifact. There are two separate stages: the exploit uses Q2 queue/transfer operations to stage data in SMU SRAM, while its RPC hook calls a supplied function pointer. The current 72-byte C03 RPC stub is only that generic call mechanism; it has no GPU-wake writes. Some older prototypes contain the intended handshake values, but their host access paths do not demonstrate that the writes reach SMN. So the user’s proposed combination is technically meaningful in principle: a successful C03 runtime unlock plus a custom, version-correct Xtensa payload could attempt the wake operations. It remains untested and the handshake alone may be incomplete because BC follows it with runtime snapshot/context restoration and further setup. Added this distinction to `logs/bypass-and-unlock-feasibility-2026-12-14.md`; no artifact was run and neither board was accessed.

### Dec 14 — parsed the BC-250 boardview's GFX power path

Added a small offline GenCAD parser and recorded explicit BC-250 boardview connectivity: PUA1's four GFX PWM nets reach PUA21–PUA24; each stage's switching node reaches a corresponding PLA21–PLA24 inductor; the output net `APU_VDDCR_GFX_RUN` includes all four inductor outputs and many U25 SoC pins. The view also names GFX enable and run power-good nets. This is firmer reference-platform evidence for a four-phase GFX supply, not proof of 4700S routing, phase count, rail capacity, or die response. Updated `PCB_COMPARISON.md` and `SOURCES.md`; artifact hash and reproduction command are in `logs/bc250-boardview-gfx-rail-audit-2026-12-14.md`. Static file parsing only; neither board was accessed.

### Dec 14 — distinguished the RPC stub address from the exploit's scanned scratch hole

Checked the exact static byte ranges in both C03 and BC BIOS3 bodies. C03 has a 0x28a zero run from 0x12000 (BC BIOS3: 0x19c); the 72-byte RPC body plus its 32-byte scratch structure fit statically, and the C03 disassembly has no decoded PCs in either range. The public exploit's scan below 0x7b20 is for a separate dynamically selected fake-transfer-table hole, not how the RPC stub's fixed 0x12000 link address is selected. This sharpens the offline placement evidence but does not prove runtime address mapping, SRAM permissions, or exploitability. Added `scripts/audit_rpc_static_hole.py`, updated the candidate README, and recorded limits in `logs/xtensa/c03-rpc-static-hole-audit-2026-12-14.md`. Static inspection only.

### Dec 14 — classified the BC post-handshake context fields

Cross-referenced the 63 explicit addresses captured/restored by the BC P5 startup path against Linux Navi10-family register headers: 30 GCEA, 11 GUS, 20 GCMC VM/NB, 1 GCVM, and 1 still unnamed. Its 16-iteration loop adds 48 values across three SDP credit registers. The sequence therefore restores substantial memory-fabric, address-decoding, VM-aperture, and credit state; a two-write handshake is not evidence of a complete compute-GPU startup. Register names remain header-derived candidates, and the indispensable minimum subset is unknown. Generated `logs/xtensa/p5-snapshot-register-name-map.txt` and documented evidence limits in `logs/xtensa/bc-p5-context-register-classification-2026-12-14.md` and the startup-port audit. Static only.

### Dec 14 — identified the C03 GC helper as VM invalidation, not GPU wake

Mapped the C03 helper's four writes/reads through `0x0110a200` to related Linux register names: GCVM engine-0 invalidation address range, request, and acknowledgment. Its second half targets the analogous MMHUB operation. A raw body scan also found no three-byte or aligned four-byte function-address literal for this routine. This narrows the interpretation: C03 retains a VM-invalidation code path, but direct/runtime reachability remains unproved and it is not the missing BC GFX startup handshake or the BC 111-field snapshot restore. Updated `logs/xtensa/dec13-c03-bc-hub-access.md` and the startup dependency audit. Static-only.

### Dec 14 — checked Linux support for the observed 4700S GPU PCI ID

Local Linux v7.3.6 and current upstream `amdgpu_drv.c` list Cyan Skillfish `1002:13FE` but not observed 4700S `1002:13FD`. Existing Cyan driver paths also require platform register/IP setup and firmware loading; the Skillfish2 `13FE` path uses discovery and PSP firmware. A PCI-ID-only patch could at most make AMDGPU probe an already-responsive device; it cannot start the GPU. Details and source links: `logs/linux-4700s-pci-id-support-2026-12-14.md`. Static source review only.

### Dec 14 — reconciled PCI presence with actual failed GPU bring-up

Updated hypothesis D to distinguish the modified firmware's real `1002:13fd` PCI function/BAR response from GPU operation. The archived owner capture confirms the PCI function and resource assignment, while the subsequent AMDGPU probe fails at IP discovery and Vulkan sees no adapter; no ring, CU, or shader result exists. This supports physical/PCI presence, not a live compute engine. The omitted Linux PCI ID is an additional software mismatch but cannot explain all-ones MMIO or missing discovery content. Evidence pointers and limits are in `HYPOTHESES.md` row D and the linked physical logs. No hardware accessed.

### Dec 14 — built and independently decoded an offline C03 handshake probe

Created a 138-byte Xtensa handshake-only payload at candidate C03 body address `0x12100` (`0x12100–0x12189`), assembled with Ghidra and independently re-imported/disassembled as raw Xtensa bytes. The exporter now requires the independent decode to reproduce every payload byte and checks the expected branch destinations. SHA-256: `784a0536892bc96f2e39539745bbcb4b428d52e7dac673fd40bf42eeb492c684`; see `extracted/patch-candidates/c03-rpc-volatile/wake-probe/` and its manifest. It reports an already-high ack separately, otherwise writes the BC timing value and request bit, polls bit 1 for a finite instruction-count loop, and restores the request bit on timeout. A detected ack would prove only that bit observation, not GPU startup. This is an offline research artifact—not an SPI/BIOS image and not a complete BC initialization port. Runtime SRAM mapping/execution and local-bus semantics remain unverified; the payload omits post-ack writes, GTS timing, credit/context restoration and graphics/memory setup. It has not been run on hardware. Also corrected a dependency-audit typo: the BC post-ack writes are local `0x0100b004`/`0x0100b008` (not `0x0100b204`/`0x0100b208`); `0x0100b2e0` is separate.

### Dec 14 — built a larger offline wake-sequence prefix and checked the Debian session

Built a separate 256-byte C03 Xtensa candidate at `0x12100` containing the BC request/acknowledgement plus the known post-ack B004/B008/B2E0 writes and 64-bit `+2` GTS transfer. Ghidra assembled it against the C03 architecture, then independently imported/disassembled the raw bytes; exporter validation confirms byte-for-byte decode, in-range control-flow targets, and static placement in the C03 zero run. SHA-256: `edfb67ff8c23361e6dd462c99b0aa77f44e0393e1fedb67f21c5e5cc97314e80`; full description is in `extracted/patch-candidates/c03-rpc-volatile/wake-stage/`. It remains an incomplete prefix: no pre-handshake prep, caller-specific work, 111-field context/credit restoration, or state-2 transition. Offline only; no board operation.

For the asked prior-attempt check, reviewed the saved matching Codex session and existing physical-comparison notes. The old prototype source contains the intended values but accesses them through PCI config-file offsets, which is not an SMN transaction. The saved 4700S experiment record covers other preparation writes/readbacks, not a transmitted B00C/B034 handshake. I cannot prove the Debian disk has no separate log because the machine is inaccessible: Tailscale ping replies from `debian` (<TAILSCALE_IP>), but TCP/22 timed out again; tested alternate common ports were refused or timed out, and Tailscale SSH stopped at host-key verification. So the session record shows **no prior live handshake attempt**, while live disk confirmation is still pending. No credentials were entered and no hardware/register write was sent.

### Dec 14 — built an alternate post-ack payload with the C03 sideband helper

Cross-checked BC P5's post-handshake `(1,0)` call against the 4700S C03 body. C03 does contain the same RMW helper at `0x1edf0`: its literal `0x173d8` is `0x0115aa00`, and offset `0x1f0` yields local word `0x0115abf0`. The existing C03 prep routine calls it with `(1,1)` to set bit 1. The four other direct callers set/clear bits 0, 3, and 4; none clear bit 1. This updates the earlier “no C03 equivalent” wording: helper/address overlap is real, while the bit's meaning and correct sequence position remain unknown.

Built a second, separate offline candidate at `0x12100` that calls C03 helper `0x1edf0` with `(1,0)` after the BC handshake and B2E0 write, then performs the known GTS `+2` transfer. Ghidra Xtensa assembly and an independent raw-binary Ghidra import/decode account for every byte; the only external flow is the expected call to `0x1edf0`. It is 265 bytes, ends at `0x12209` in the static zero range, SHA-256 `4cd9362442d9dfd8e64a3bbce5729a12e3f6e0b0015c2b80c271756496178422`. This remains incomplete and speculative: no snapshot/credit restore or state-2 transition, and no evidence that clearing this bit at this stage wakes GFX. The previous 256-byte no-sideband alternative remains preserved. Neither payload was run or flashed; no board was touched. Details and reproducible validator: `extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear/`, `scripts/export_wake_stage_sideband.py`.

### Dec 14 — packaged the volatile C03 wake candidate as Intel HEX segments

Traced the public RPC stub ABI and confirmed statically that it loads a function pointer from `0x12080`, passes up to five arguments, and returns the callee result through its scratch block. Packaged the C03-specific hook (`0x1ba62`), 72-byte stub (`0x12000`), and 265-byte sideband-clear payload (`0x12100`) into an Intel HEX data-only bundle with type-2 segment addressing compatible with the public parser. A round-trip parser validates the exact three address ranges and data, checks checksums and the original hook bytes, and confirms the two code ranges were zero-filled in the archived C03 body. Bundle SHA-256: `f3341172378ae4e235923b0ca0dc528f368b5f885d3e74c705e8032f10c5c4c8`. This is not a complete unlock patch, loader, or instruction to run: the C03 write/gate path, runtime SRAM permissions, invocation, and all hardware effects remain unverified. Generator and data bundle: `scripts/build_c03_wake_bundle.py` and `extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear-bundle/`. No machine or board was written.

### Dec 14 — verified C03 helper call ABI; candidate arguments are correct

Audited C03 helper `0x1edf0` at instruction level after the caller/callee register names initially looked inconsistent. The helper consumes callee `a2/a3`; the original C03 prep caller sets caller `a10/a11 = (1,1)` immediately before `call8 0x1edf0` at `0x27dee–0x27df2`. Under Xtensa windowed `call8`, those caller argument registers rotate into callee `a2/a3`. The alternate candidate likewise sets caller `a10/a11 = (1,0)`, so its intent to clear bit index 1 is encoded correctly. The apparent ABI bug was a false alarm; no candidate bytes needed changing. Added a static exporter guard for that argument setup and documented the convention in the artifact README. Re-ran the offline exporter: 265 bytes at `0x12100–0x12209`, SHA-256 `4cd9362442d9dfd8e64a3bbce5729a12e3f6e0b0015c2b80c271756496178422`. Rebuilt the Intel HEX data bundle: SHA-256 unchanged at `f3341172378ae4e235923b0ca0dc528f368b5f885d3e74c705e8032f10c5c4c8`. This verifies encoding and static helper ABI only; it does not validate local bus mapping or the meaning/safety of the write. No hardware was touched.

### Dec 14 — refreshed the working BC-250 reference with passive Linux reads

On the current Bazzite host, DMI confirms BC-250 P3.00 and PCI lists Cyan Skillfish `1002:13fe` at `0000:01:00.0`, bound to AMDGPU. The running kernel/KFD reports 24 active CUs (`SE 2 × SH/SE 2 × 10 CU/SH` nominal topology with active count 24), 2 SDMA engines, a 16,217,251,840-byte KFD heap, 512 MiB visible VRAM, and 14,750 MiB GTT. Current boot logs report SMU firmware `0x00580600` (88.6.0), successful SMU initialization, and GFX/compute rings. Installed Mesa packages are 26.3.1 and Vulkan loader 1.4.363.0; this is package evidence only, not a fresh Vulkan workload/query. DPM sysfs reports SCLK 1000/1990/2000 MHz and MCLK 450 MHz. Debugfs was inaccessible without privilege; no direct SMU/register commands or workloads were used. Full snapshot and caveats: `logs/live-bc250-current-readonly-2026-12-14.md`. No system state was changed.

### Dec 14 — verified prior handshake activity on the Debian research disk

Correction to the earlier “live disk confirmation pending” note above: the Debian server became reachable through Tailscale, and its Fedora drive was mounted read-only with Btrfs no-log-replay before inspection. On that disk, the experiment notes distinguish the 4700S C03 queue-3 `0x1b` prep test from the BC-style local `0x0100b00c` write / `0x0100b034` bit-0 request and bit-1 polling sequence. The saved 4700S experiment record documents no transmitted BC-style handshake. There is a separate, read-only host-SMN capture on an external C0A 4700S board that read `0x0100b034` as `0xffffffff` twice; that is not a request/acknowledgement attempt and does not establish that the handshake was tried. Relevant mounted-drive records: `logs/live-bios/bc250-startup-host-smn-crosswalk.md`, `logs/live-bios/combined-c03-offline-result.md`, and the saved Codex session indexed as “Continue AMD 4700S GPU research.” The old prototype source’s similarly named values were PCI config-file offsets, not SMN transactions. No SMN writes, firmware writes, or board modifications occurred during this check. Earlier this same progress entry incorrectly said disk confirmation was pending; this paragraph supersedes that status.

### Dec 14 — rechecked the owner's 4700S PCB photos

Inspected the original December 7 front and rear photos, including the CPU power-input area and the GFX/core test-point area. They show a fitted 8-pin CPU power connector, populated regulator-area parts/inductors, and clearly labeled `TP_APU_VDDCR_GFX_RUN_B` and core-run pads. The images do not map the regulator output or establish die connectivity/current capacity; no power conclusion can be drawn from the components' appearance. This leaves electrical capability unresolved and does not change the GPU-startup verdict. Updated `PCB_COMPARISON.md`; no board was powered or modified.

### Dec 14 — qualified the local evidence trail for the Debian check

Rechecked current mounts and the cited files in this workspace. The Debian research drive is not mounted now, and the two cited filenames (`bc250-startup-host-smn-crosswalk.md`, `combined-c03-offline-result.md`) are not present in the local project tree. The earlier Dec 14 note records that they were read on the server's read-only mounted drive and reports their conclusion (no transmitted BC-style handshake in the saved experiment record; two C0A reads only). This turn could not independently reopen those source files, so retain that result as a prior read-only inspection, but treat the missing source artifacts as a reproducibility gap until they are copied into this research workspace with hashes or rechecked from the server. No network mount or server write was attempted now.

### Dec 14 — recovered and hash-verified the Debian handshake source notes

Correction to the immediately preceding local-evidence note: the server remained reachable over LAN even though SSH on Tailscale IP initially timed out. Logged into `debian`, confirmed its Fedora research drive was already mounted `ro,relatime,rescue=nologreplay`, then copied the three relevant text notes with `scp` (read-only source). The remote and local SHA-256 values match for `bc250-startup-host-smn-crosswalk.md` (`201b4c3c…e060e13`) and `combined-c03-offline-result.md` (`469ec1ca…89b79ae`); the third source audit is also preserved and hashed. The notes show the BC request/poll sequence was statically traced, but C03's tested path did not send it; the external C0A `0x0100b034` observations were two all-ones **reads**, and the crosswalk explicitly says no host target was selected in that follow-up. This supports “no documented 4700S handshake attempt in the recovered experiment records,” not a universal claim that nobody ever tried it. Provenance and full hashes: `logs/live-bios/README.md`. No disk, firmware, register, or hardware state was modified.

### Dec 14 — revalidated official 4700S BIOS archive availability

Rechecked AMD's current 4700S support and Previous Versions pages, then probed its direct ZIP URLs with the referrer required by AMD's download server. C06–C0A returned HTTP 200; freshly downloaded temporary copies of all five hash-match the preserved originals byte-for-byte. Current C03/C04/C05 URLs return 404. The support page lists C0A; the Previous Versions page only exposes older chipset drivers. C03 remains preserved from the public TousLesDrivers mirror, and C04 remains a board-owner-reported revision without a ROM image. This records current endpoint status, not proof those older releases never existed. Updated `SOURCES.md` and the acquisition coverage audit; full status/hashes: `logs/amd-4700s-official-urlcheck-2026-12-14.md`. No firmware was installed or written to hardware.


### Dec 14 — independently rechecked the recovered handshake evidence

Reopened the locally preserved Debian source notes rather than relying only on the earlier status entry. The crosswalk explicitly labels the C0A `0x0100b034` values as two host **reads** of `0xffffffff`; it says no host target was selected in that follow-up. The C03 experiment summary says its prep/framebuffer test did not include a verified host equivalent for BC credits or the wake handshake. So the documented-record answer remains: **no BC-style request/poll attempt is recorded for the 4700S**. This does not rule out an unlogged attempt. Rechecked the project checksum manifest: all 827 entries available in the tree validate; no mismatch or warning was reported. Source-note provenance and hashes are in `logs/live-bios/README.md`. No server or hardware access was needed for this recheck, and no system state was changed.


### Dec 14 — reconciled “handshake not tried” with existing SMN handlers

The recovered Debian notes show no recorded 4700S transmission of the BC request/poll sequence. Reconciled that result against the local all-build disassembly: all five archived 4700S SMUs retain Q3 `0x2a/0x2b/0x2c` secure SMN read/address-latch/write handlers shaped like BC's, but their dispatch requires permission bit `0x2`. Q3 `0x98` passes its separate zero-mask check yet is only a fixed-`0xff` write and cannot implement the handshake. Thus absence of a prior attempt is not evidence that no SMN transport exists; the possible route depends on the still-unproven unlock/RPC chain and would still not equal full GPU initialization. Updated the executive verdict and route distinction in `FINAL_REPORT.md`, with evidence pointers to `logs/xtensa/q3-smn-access-handlers.md` and `logs/bypass-and-unlock-feasibility-2026-12-14.md`. Static evidence only; no command or hardware action.


### Dec 14 — corrected the BC exploit source-build comparison

Re-ran the offline queue/ring audit and found its BC row was P5 0.58.7.1, even though the public ring-overflow exploit targets BIOS3 0.58.6.0. Their ring bases differ: BIOS3 is `0x18850`, so slot 243 reaches `0x19780` as in the source; P5 is `0x188a0`, yielding `0x197d0`, which is not the public exploit target. Updated `scripts/audit_smu_smn_unlock_route.py` to analyze the exact BIOS3 body/queue table separately and label P5 as comparison-only. The regenerated table confirms C03's `0x193f0` remains cross-checked against pointer slot `0x193f4 - 4`; other 4700S slot addresses remain inference. Updated the portability note to preserve this correction. Static file analysis only; no mailbox or hardware access.


### Dec 14 — separated Q3 SMU-SRAM writes from Q3 SMN writes

Cross-checked the public BC unlock caller against the Q3 queue audit. It has two distinct wrappers: `smu_write32()` sends Q3 `0x28` (SMU-local target) then `0x29` (value), used for post-unlock SRAM state fixups; `smn_write32()` sends Q3 `0x2b` (SMN address latch) then `0x2c` (value); secure `sec_smn_read32()` uses Q3 `0x2a`. This prevents treating the local-state write pair as a direct GPU-register transport. The descriptors are gated in the saved firmware, and the tool's sequence assumes its preceding Q2 key/transfer stage makes them usable. Added the distinction to `logs/xtensa/q3-smn-access-handlers.md`; no queue command or hardware operation was performed.


### Dec 14 — documented why the isolated handshake probe is not a safe stand-alone test

Reconciled the BC parent call flow with the two offline C03 payload descriptions. The original BC bit-1 polling loop has no timeout; the C03 research artifacts add an instruction-count bound, but a single local-bus read could still stall, so the loop bound is not a wall-clock guarantee. On timeout both artifacts leave the B00C timing word altered; the longer prefix also omits pre-handshake work and the large captured context/credit restore. Therefore an ack observation would not prove command processing or usable CUs, and these artifacts should not be run on either board. Added this interpretation and stop conditions to `EXPERIMENT_PLAN.md`; no hardware interaction occurred.


### Dec 14 — corrected exact BIOS3 transfer selector/key semantics

Re-traced the EFI utility payload `{0x23, phys_hi, phys_lo, words, 0, 0x37}` against the exact BC BIOS3 0.58.6.0 SMU body using Ghidra headless in read-only mode. Selector `0x23` (not `0x37`) dispatches to `0x36556`; that handler passes final argument `0x37` as a keyed transfer-table lookup to `FUN_00032940`, then the mode-zero path reaches the transfer helper. C03 has the matching selector-0x23 path at `0x31a01` -> `0x31d36` -> `FUN_0002e120` -> keyed entry lookup -> helper. The previously noted selector-0x37 jump-vector stub is a different generic status path and is not used as the utility's selector; corrected the report wording accordingly. This confirms static implementation continuity only; live transfer, exploit-state portability, and GPU effect remain unknown. Evidence: `logs/xtensa/q2-transfer-bios3-key-clarification-2026-12-14.md`. No SMU messages, hardware access, flash writes, or Gemini-folder access.


### Dec 14 — resolved C03's distinct B034 bit-2 use

Read-only Ghidra decompilation confirms C03 `FUN_00029618` programs selectors `0xfff00009/0xfff0000a` via B01C/B020 and sets bit 2 in B034 for both operations. The guarded updater `FUN_00029710` also updates low 12 bits of B018 and pulses `0x0113c2d8` under a semaphore; no exact direct CALL8 to that updater appears in C03, though indirect reachability remains possible. This is a separate settings/indirect-port path, not evidence that the BC bit-0 request/bit-1 acknowledgement handshake was tried or implemented. It strengthens evidence that the local control page has retained PMFW code, while leaving execution and physical effect unproved. Evidence: `logs/xtensa/c03-b034-bit2-transaction-2026-12-14.md` and `logs/xtensa/c03-local-b034-usage.c.txt`. No hardware or firmware was touched.


### Dec 14 — rebuilt the offline C03 wake-sequence bundle

Regenerated `extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear-bundle/` using `scripts/build_c03_wake_bundle.py`. The output is a 23-record Intel HEX data bundle containing the C03 volatile RPC stub, the 265-byte partial BC-derived wake prefix, and the C03-specific hook segment. Bundle SHA-256: `f3341172378ae4e235923b0ca0dc528f368b5f885d3e74c705e8032f10c5c4c8`. This is a build artifact for offline review, not a BIOS image or runnable unlocker. It omits the pre-handshake work and the 111-field snapshot/credit restore, lacks a verified C03 SRAM loader/invocation route, and has no recovery mechanism; do not flash or execute it. Build command only read local files and wrote the output bundle; no hardware, firmware, BC-250, or Gemini directory was touched.


### Dec 14 — built a candidate for the preserved 4700S board firmware

Corrected the earlier artifact-target mismatch: the saved physical-board SPI image contains PMFW 0.46.E.0, not C03 0.46.D.0. Confirmed matching 046E/C03 hook-site and handler bytes, matching zero-filled candidate regions, and the 046E equivalent of C03's sideband-clear helper at `0x1ee10`. Reassembled the 265-byte partial prefix against the 046E Ghidra program; only the 3-byte `call8` instruction changes, and byte diff shows one displacement byte changed at offset 179. Independently decoded all payload bytes with Ghidra; the only external flow is `0x121b2 -> 0x1ee10`. Built a separate board-stock 046E Intel HEX bundle with hook, RPC stub and partial payload; bundle SHA-256 `1296b1dcb3730a159bc4d3fdfb1a939d4758b7c7a2b38e8c63ac5c546c2b0e00`. It remains incomplete and unexecuted: the pre-handshake, 111-field snapshot/credit capture/restore, state-2 transition, verified loader and recovery are absent. No hardware, firmware, BC-250 or Gemini directory was touched. Details: `logs/xtensa/board-stock-046e-wake-bundle-build-2026-12-14.md`.


### Dec 14 — checked for reusable 4700S values for BC's large GFX restore

Built the BC restore target set from 63 explicit capture/restore register addresses plus three repeated credit destinations (66 unique targets, 111 saved values when the 16-iteration loop is counted). Scanned five archived 4700S main PMFW bodies with bounded L32R/move/immediate-offset resolution. Found zero direct loads/stores to those addresses across 330 target/build combinations. This makes the gap in the 046E partial candidate concrete: there is no obvious direct existing 4700S code path to reuse for that large restore; the BC implementation gets its values from a paired runtime capture. This does not exclude indexed/computed accesses, aliases or helper-dispatched SMN operations, and does not prove which subset is indispensable. Script/output and limitations are documented in `logs/xtensa/bc-restore-register-presence-2026-12-14.md`. No hardware was touched.


### Dec 14 — distinguished BC state transition from cold-start GPU initialization

Traced the state guard: BC P5 `0x2a184` returns immediately if its state byte is 2, and the archived initial byte is 2. Board-stock 046E `0x27efc` has the same guard and initial state byte 2. The BC B00C/B034 + credit/context sequence runs only on the non-2 path, then sets state back to 2. Its paired state-3 path conditionally captures context through `0x2a68c`; this is the only direct caller of that snapshot routine. The saved board-stock 046E queue map also lacks BC's Q3:0x1B transition entry. This changes the interpretation: the custom 265-byte artifact is a fragment of an unvalidated state transition and does not establish a cold-start GPU enable. Added exact trace and artifact qualifications in `logs/xtensa/bc-state-transition-vs-cold-start-2026-12-14.md`. No hardware was touched.


### Dec 14 — bounded cross-build enumeration of the state byte

Enumerated every statically resolved direct access to the saved PMFW state byte in BC P5 and five 4700S PMFW bodies. BC has five direct accesses; each 4700S image has exactly three: event callback read, setter write, and guarded transition read. All six archived images set the state byte to 2 in their extracted initial data. This does not exclude computed pointers or runtime changes, but no additional direct 4700S writer emerged. The resulting comparison is `logs/xtensa/state-byte-reference-matrix.tsv`, generated by `scripts/audit_state_byte_refs.py`. Corrected the board-stock artifact heading and expanded the cold-start caveat in the firmware analysis and experiment plan. No hardware was touched.
### Dec 14 — deprecated misleading GPU-enable placeholders

Inspected the three local scripts presented as 4700S enable/bypass tools. They were mock-only: they printed hypothetical SMN operations, did not access hardware, and some could imply success without a real transaction. Preserved byte-identical originals under `archive/deprecated-gpu-enable-prototypes/` and verified all three archived SHA-256 values. Replaced the runnable paths with fail-closed notices (exit 2) explaining that there is no verified cold-start payload or PSP bypass. Corrected the prior feasibility note, which had inaccurately said the active scripts already failed closed. No board, register, firmware image or flash was touched.


### Dec 14 — expanded handshake-operand search across extracted 4700S firmware

Extended the literal search to 3,557 SHA-256-distinct files from 4700S update packages, UEFI/PSP extractions, stock graphics/SMU/ABL components, C03/C0A disassembly, and the saved physical-board SPI extraction. Found zero exact-byte occurrences in either endianness for local `0x0100b00c`/`0x0100b034`, mapped global candidates `0x0900b00c`/`0x0900b034`, or `0x75767570`. This rules out only unchanged literal copies in the scanned files; computed/encoded values, unextracted payloads and alternate startup paths remain possible. Added reproducible scanner, captured output and interpretation limits. No hardware/register/firmware modifications.

### Dec 14 — narrowed the C0A ABL graphics-mode request gate

Re-traced the full C0A ABL1 caller: it copies the preceding helper's return status to `r7`, stores literal 6 into the local state slot, then checks status and compares that slot with 6. Therefore the local comparison is not an independent hardware/SKU gate; the effective gate is the preceding initialization helper returning zero. The success path calls PSP SVC 0x28 for message IDs 0x0b and 0x0c, both with argument zero. This is evidence for an attempted early graphics-mode request on the success path, not evidence of a successful service, GPU power-up, or mode-zero semantics. Added the exact trace and qualification to ABL, GPU initialization and final report notes. No hardware or firmware was touched.

### Dec 14 — separated ABL SVC calls from the extracted TOS dispatcher

Cross-reconciled ABL0's SVC 0x02 directory-load calls with the trusted-OS dispatch trace. ABL0's statically traced boot path uses SVC 0x02 to load ABL1–ABL4 and proceeds to ABL1, while the extracted TOS dispatcher rejects IDs below 0x51, including 0x02 and 0x28. Therefore that TOS table is not established as the universal ABL service receiver; its 0x28 rejection cannot prove the graphics request fails. The actual service/context layer remains unidentified and may be ROM-resident. Recorded the cross-layer evidence and limits. No hardware or firmware was touched.

### Dec 14 — enumerated ABL PSP-SMU service calls across stages

Added a reproducible halfword-aligned Thumb SVC `0x28` scan over extracted ABL0–ABL4 bodies. It finds seven calls in every ABL1 build (IDs `0x08`, `0x09`, `0x0a`, `0x0b`, `0x0c`, `0x0e`, `0x0f`), no calls in ABL2/ABL3, and two calls in each available ABL4 (IDs `0x07`, `0x0d`). Validated the ABL1 sites and message labels against the Thumb-seeded Ghidra listing and firmware strings/error paths. This shows the ABL service is a generic early SMU-message path for memory, rails, clocks and graphics; it does not locate the PSP receiver or show a hidden B00C/B034 handshake. No service invocation or hardware access occurred. Evidence and limits: `logs/abl/abl-svc28-census-all-stages.md`; raw candidates: `logs/abl/abl-svc28-census-all-stages.tsv`; scanner: `scripts/scan_abl_svc28_candidates.py`.

### Dec 14 — cross-checked SVC 0x28 against public PSP/AGESA references

PSPReverse's pinned syscall table describes SVC 0x28 as a PSP message-to-SMU call returning status, but does not document its arguments for ABL and lists SEV as the user. ASUS AMD server POST-code tables independently name unsupported PSP-SMU messages, SMU-reported errors and ABL failure to set PSP-SMU reserved addresses via SVC. This supports the generic mediated-service interpretation, not a 4700S-specific handler or proof that graphics startup invokes the missing BC handshake. Added source-qualified note `logs/abl/svc28-public-abi-crosscheck.md` and indexed the sources in `SOURCES.md`. No hardware or firmware was touched.

### Dec 14 — checked the ABL loader's independent SVC dictionary

The pinned AMD-SP-Loader `syscalls.json` labels decimal SVC 40 (`0x28`) `_SVC_SMU_MSG`, matching the PSPReverse message-to-SMU description and the ABL callsites. Its README explicitly says underscore-prefixed syscall names are unofficial/guessed; its argument list is empty, so this is not a handler or ABI proof. Added a qualified source note and SHA-256 provenance. No device or firmware was touched. Evidence: `logs/abl/svc28-loader-symbol-crosscheck.md`.

### Dec 14 — verified ABL's separate low-ID service context

Read the C0A and BC P5 ABL1 instructions around SVC 4/5 and the C0A SVC `0x1c`: SVC 4 returns a mapping used by subsequent byte accesses, SVC 5 releases that mapping on a path, and SVC `0x1c` writes/query-returns data through an output pointer. These observed ABL calls are all below `0x51`, which the separately extracted TOS dispatcher rejects. This is direct evidence that the captured TOS low-ID table is not the universal ABL service receiver; it cannot be used to conclude ABL's SVC `0x28` fails. The actual receiver remains unresolved, and this does not prove a GPU wake. Full trace: `logs/abl/svc-low-id-context-audit.md`. No hardware or firmware was touched.

### Dec 14 — inspected a public Cezanne PSP SVC dispatcher and iGPU-control note

Downloaded and preserved public Cezanne PSP Stage 1/Stage 2 entries, plus the Cezanne PSP release notes. Statically traced the Stage 2 ARM SVC vector at runtime `0x14254` into a Thumb dispatcher at `0x16c88`. The visible dispatcher supports a build-specific set of IDs and sends decimal 40 (`0x28`) to its unsupported path; decimal 28 (`0x1c`) is a different service. This does not identify the 4700S ABL receiver, which may be a distinct PSP ROM/service context. Separately, Cezanne PSP release notes document `PLAT-47178 Add SVC call to set iGPU is disabled` in bootloader 0.11.0.14. That confirms a platform-specific iGPU-state service existed on Cezanne, not that it powers up the 4700S GPU. Analysis: `logs/abl/czn-public-psp-svc-dispatch-2026-12-14.md`. No firmware or hardware was modified.

### Dec 14 — corrected Cezanne SVC conclusion with historical AMD build

Compared the newer Cezanne PSP Stage 2 (`0.11.11.75`, which rejects decimal SVC 40 / `0x28`) against the historical AMD firmware_binaries commit 33fc7df8 (release-note version `0.11.0.68`). The older build dispatches IDs 0–98 via a table; ID 40 routes through `0x7722` to `0x6e94`, whose code passes request/message fields through an internal status-polled request/response context. This is consistent with the public `_SVC_SMU_MSG` label and shows the service ABI changed across Cezanne builds. The iGPU-disabled SVC is documented separately, but its ID/implementation is still unknown. This does not reveal the 4700S receiver or provide the missing GFX wake sequence. Corrected the analysis to keep the conclusion version-specific. No hardware or firmware was modified.

### Dec 14 — inventoried all explicit ABL1 SVC immediates on 4700S and BC

Parsed every SVC instruction in the existing Thumb-seeded Ghidra listings for C0A ABL1 and BC P5 ABL1. Both use the same distinct IDs (`0x04`, `0x05`, `0x06`, `0x0a`, `0x19`, `0x1b`, `0x1c`, `0x26`, `0x27`, `0x28`, `0xf3`); each has seven `SVC 0x28` sites. Existing call tracing maps the graphics path to generic SMU messages 0x0b/0x0c. No extra C0A ABL1 SVC ID emerged that matches the separately documented Cezanne iGPU-disabled service (whose ID remains unknown). This narrows the visible ABL1 call surface but cannot rule out equivalent behavior inside a generic SVC, PSP ROM or another component. Static counts differ only for 0x26/0x27; they are not executed-call counts. Evidence: `logs/abl/abl1-svc-id-census.md`; script/output saved. No hardware or firmware modified.
### Dec 14 — decompressed the public Cezanne AGESA bootloader into indexed modules

Parsed the public AMD TypeId 0x30 Cezanne AGESA bootloader container and extracted all 18 indexed zlib modules (541,256 expanded bytes) with a reproducible script and per-module SHA-256 manifest. The entry code begins in ARM A32; this invalidates the earlier exploratory raw Thumb halfword scan as a way to identify services. I have not yet traced a reachable SVC for the release-note iGPU-disabled feature, and the module IDs remain unnamed. This adds inspectable Cezanne code but does not show a 4700S equivalent or a GPU wake sequence. Details and limits: `logs/abl/czn-type30-module-extraction.md`. No hardware or firmware was modified.

### Dec 14 — corrected Cezanne PSP stage attribution and traced Stage 2 SVC 0x28

Rechecked `$PS1` load addresses against AMD's 0.11.11.75 file manifest. The 20,224-byte TypeId 0x01 image loaded at `0x14100` is Stage 1, so the dispatcher previously described as the current Stage 2 (which rejects decimal SVC 40 / `0x28`) was misattributed. Independently traced the actual current A/B Stage 2 TypeId 0x73 image (67,648 bytes, load `0x100`): its SVC vector at `0x128` reaches handler `0x288`, dispatcher `0x71b8`, and TBB `0x71ec`; ID 40 indexes the table at file offset `0x7218`, routes via `0x73bc` to `0x7864`, and the valid request path calls `0x6e84`, which writes through a shared request/response context and polls completion. This agrees with the older 0.11.0.68 legacy Stage 2 path. The corrected result is stage/context-specific behavior; the separate PLAT-47178 iGPU-disabled service remains unidentified, and this exposes no 4700S equivalent or cold-start sequence. Added a reusable parser and JSON trace, corrected the prior analysis/report wording, and preserved exact historical source files/hashes. No hardware or firmware was changed.

### Dec 14 — checked follow-on meaning of AMD's iGPU-disabled state

Cross-checked the public Cezanne PSP release-note entry `PLAT-47178` against a later RN-specific entry, `PLAT-53198`, which says to skip an RSMU interrupt for CLKB registers when iGPU is disabled. This suggests an iGPU-disabled flag can be consumed as a firmware guard; it does not establish that the Cezanne SVC powers on a GPU, nor that the Cezanne and Renoir items share an ABI. The two issue IDs/platform contexts remain distinct, and the SVC ID/arguments/caller are still unknown. Added `logs/abl/czn-igpu-disabled-state-followup.md`; no firmware or hardware was accessed or changed.

### Dec 14 — traced the Cezanne iGPU-disabled setter candidate to its ABL caller

Scanned the 18 extracted public CZN TypeId 0x30 modules for aligned Thumb `SVC #0x61`; module 0 contains one call at file offset `0x930`. Its ABL code packs local fields into a 32-bit argument. Independently traced service ID `0x61` through both the historical 0.11.0.68 and current 0.11.11.75 CZN Stage 2 TBBs: each loads an internal state pointer, reads the first argument, and stores the word through that pointer (`0x101e4` and `0x101a8` in the respective images). The caller/handler pairing and `PLAT-47178` release note make `0x61` the strong candidate for the iGPU-disabled state setter; no symbols prove the state name, its consumer, or that it controls power. CZN AGESA notes separately mention an ABL call missing in an iGPU-disabled+dGPU S0i3 issue, consistent with a state handoff but not proof that this is that call. The C0A and BC P5 ABL1 SVC inventories contain no direct `0x61`; this does not exclude equivalent behavior through their generic service path. Added reproducible `scripts/trace_czn_svc61_state.py` and JSON trace, corrected prior notes. No hardware, firmware, or Gemini files were changed.

### Dec 14 — aligned Cezanne iGPU-state SVC caller and receiver across AMD commits

Compared matching public AMD firmware snapshots: commit `3e4a2e53` has no aligned SVC `0x61` caller in its CZN TypeId 0x30 ABL, and its TypeId 0x01 PSP Stage 2 table excludes ID `0x61`; commit `163812cb` has one ABL caller (module 0 offset `0x964`) and a same-commit PSP Stage 2 route that stores the first argument through an internal pointer. This version-aligned add/remove evidence strengthens the association with the `PLAT-47178` “set iGPU is disabled” feature. It still does not prove the unsymbolized field's meaning or a GPU power-on effect. Saved separate reproducible traces for each ABL generation and kept the 4700S analysis separate. No BIOS was changed and no hardware was touched.


### Dec 14 — found SVC 0x61 in 4700S and BC trusted OS; separated it from Cezanne ABL service

A cross-check of existing full PSP trusted-OS instruction listings found SVC `0x61` at 4700S C0A TOS `0xf61e`, alternate 4700S TOS `0xf9c6`, and BC-250 P5 TOS `0xfa06`. The 4700S/BC callsites are in structurally similar table-processing routines: on a nonzero result from an earlier SVC `0xf2` call, the routine sets a status byte to zero, calls `0x61` with `r0=1`, `r1=1000`, then calls `0x5f`. This is a separate PSP TOS service context from Cezanne ABL SVC `0x61`, whose CZN Stage 2 handler stores a packed first argument. Numeric ID equality does not prove common semantics. No named GFX address or known BC wake operand is visible in that call path, but the error branch also writes `0x40000000` through a computed pointer at offset `0x718`; its target is unresolved, so a hardware side effect cannot yet be ruled out. This does not establish a GPU wake. Corrected the ABL census wording to stay component-scoped and added `logs/abl/psp-tos-svc61-context-compare.md`. No hardware or firmware was touched.
### Dec 14 — cross-checked a nearby trusted-OS pointer write against public Linux PSP registers

Followed the C0A TOS `0xd007be11` write at `*(root+0x74)+0xa24`. Linux AMD XDNA source uses that literal as `PSP_NOTIFY_INTR` and maps PSP interrupt register `MP0_C2PMSG_73` to offset `0x3810a24` on newer NPU platforms. This makes the store plausibly a PSP notification/doorbell, but the platform is different and the 4700S runtime pointer mapping is unknown. It does not classify the separate indirect `+0x718` SVC 0x61 error-path write, identify a GPU wake sequence, or alter the missing-4700S-SMU-sequence result. Added the qualification to `logs/abl/psp-tos-svc61-context-compare.md`. Static research only; no hardware or firmware changed.


### Dec 14 — control-flow classification of the TOS `+0x718` write

Compared the complete trusted-OS record-processing branches on 4700S C0A and BC P5. Both are inside a loop over `DR`-tagged records processed via SVC `0xf2`: the error route stores `0x40000000` at `*(state+0x74)+0x718` and enters SVC `0x61` cleanup, while the success route runs helper calls and stores `0x80000000` at the same field. This error/success pairing makes a generic driver-record status/completion marker the leading interpretation, not a GFX wake register. Exact field ABI and RAM/MMIO mapping remain unknown; hidden effects in SVC `0xf2` are not ruled out. Added to `logs/abl/psp-tos-svc61-context-compare.md`. Static listing comparison only; no hardware or firmware changed.
### Dec 14 — audited whether the BC wake handshake was actually tried on the 4700S

Read the saved physical-board `combined-c03-gate-run.jsonl` event by event and compared it with the offline 138-byte wake-probe artifact, archived prototype audit, and already-recovered Debian-drive notes. The measured C03 run sent Q0:0x02 and Q3:0x1b, applied the GFX preparation values, opened PCI command access (`0x387c`), and re-read four BAR5 registers that remained `0xffffffff`; it contains no access to `0x0100b00c` / `0x0100b034`, no BC credit restoration, and no GTS step. Separate C0A Debian notes record two host reads of candidate `0x0100b034` returning all ones, but explicitly say its address translation was unresolved; no BC bit-0 request/poll was sent. The wake-probe source contains a bounded request/ack candidate but its README says it has never run; legacy prototypes cannot count as a test because they do not implement a valid SMN access path. Corrected the experiment status: the BC handshake response on the physical 4700S is unknown, and the earlier all-ones reads did not test it. Full evidence/limits: `logs/current-handshake-attempt-audit-2026-12-14.md`. No hardware was accessed or changed this turn.

### Dec 14 — corrected the 4700S AMDGPU PCI-ID interpretation

Compared the retained Fedora-era and Linux v7.3.6 `amdgpu_drv.c` tables with a newly pinned upstream mainline copy (commit `0c2bc7e77f8a46125d6da37a048612fe7dd4be24`). All omit `1002:13FD` from explicit Cyan Skillfish entries, but include a vendor-1002 VGA-class wildcard (`class 030000`, full class mask) with `CHIP_IP_DISCOVERY`. The physical 4700S record is `1002:13FD`, class `030000`, and its journal records an automatic AMDGPU probe followed by invalid discovery-signature rejection. Therefore missing explicit ID support does not explain the probe failure: generic IP discovery already matched. Assigning a future exact ID to the legacy Cyan profile would change initialization strategy and bring unverified fixed-register/IP-version and firmware/GPU-info assumptions; it is not a simple bind fix or GPU wake. Updated `logs/linux-4700s-pci-id-support-2026-12-14.md`, `LINUX_DRIVER_ANALYSIS.md`, `FINAL_REPORT.md`, `SOURCES.md`, `README.md`, and `EXPERIMENT_PLAN.md`. Mainline source SHA-256 is recorded in `logs/SHA256SUMS`. Static source/evidence analysis only; no driver, hardware, firmware, or Gemini files were changed.

### Dec 14 — rechecked exact Cyan GPU-info blob in current upstream and Alpine package index

The canonical `torvalds/linux-firmware` raw path still returns HTTP 404, and Alpine Linux official package contents for `linux-firmware-amdgpu` edge/non-free/x86_64 has no exact `cyan_skillfish_gpu_info.bin` match. This contradicts the community guide’s broad Alpine/current-package claim for that exact file, while remaining a bounded check (not proof no downstream artifact exists). The blob is only a legacy driver topology/config dependency; it is distinct from the missing SMU cold-start sequence and would not wake the 4700S GPU. Evidence and limits: `logs/cyan-firmware-current-package-check-2026-12-14.md`. No device, firmware, driver, Gemini directory, or boot configuration was changed.

### Dec 14 — pinned the actual partial-CU granularity and its limit

Read Linux v7.3.6 GFX10 CU enumeration, not only the PS5 unlock patch: the driver expands each enabled WGP into a pair of CU bits (`3 << (2 * wgp_idx)`) and merges the inactive-WGP fuse/config field with a VBIOS mask. The PS5 base-Cyan patch assumes 2 SE × 2 SH × 10 CU/SH and uses WGP masks across those arrays. This establishes 2-CU mask granularity in that related driver path, but not a two-CU minimum bootable GPU, not 4700S topology, and not a way around failed GC MMIO/cold start. Updated `logs/ps5-linux-gpu-reference-audit.md`, `LINUX_DRIVER_ANALYSIS.md`, and `COMPUTE_MINIMUM.md`. Static source inspection only; no register writes or hardware access.

### Dec 14 — independently checked Arch's latest official firmware file list

Arch's official `linux-firmware-amdgpu 20261124-1` file inventory (745 files) has Cyan Skillfish2 runtime-engine blobs but not the exact `cyan_skillfish_gpu_info.bin`. Combined with the exact Alpine edge file query and two Fedora RPM snapshots, this falsifies the broad current-Arch/current-Alpine package claim for those official feeds; possible vendor/community repacks remain outside the check. No GPU-info payload has been found from an authentic public package source, so synthesizing one from BC/PS5 assumptions would be a guess and is not justified as an experiment artifact. Evidence: `logs/cyan-firmware-current-package-check-2026-12-14.md` and the official Arch file-list link in `SOURCES.md`.

### Dec 14 — corrected the host-CPU SMN access claim and separated PCI-config windows

Compared pinned upstream Linux `amd_node.c` with the coreboot `amdtool` reference and the external C0A read-only notes. Linux's AMD Zen SMN path uses PCI config `0x60/0x64`; coreboot `amdtool` uses `0xB8/0xBC`, which is not established for the 4700S. External C0A logs report that 0x60/0x64 reads of safe/control registers worked, candidate `0x0100b034` returned all ones, and an access at `0x0900e230` froze that separate machine. This corrects the broad claim that the CPU cannot access SMN: CPU SMN access exists, but no demonstrated safe host route reaches the GFX wake registers. The flexible Q3:0x2c handler is secure-gated; the C03 ring-exploit port remains static/unverified. Added pinned source snapshots and `logs/host-smn-window-generation-audit-2026-12-14.md`. No hardware was touched.

### Dec 14 — checked the suggested DRIVER_SCRATCH address gap offline

Searched 490 extracted PSP payload files and 14 extracted PMFW bodies for exact little-endian `0x10100250/254/258` address literals: no hits. Broad low-word matches in PMFW are ambiguous; C03's corresponding code location disassembles as an indirect function-table loop, not a scratch-register address. This closes only the exact-literal check, not synthesized or remapped address possibilities. Recorded scope and limits in `logs/scratch-address-static-scan-2026-12-14.md`; no machine or firmware was touched.

### Dec 14 — tried to refresh the Debian handshake record

SSH to the previously supplied Debian host `<TAILSCALE_IP>` timed out after five seconds, so no session or remote command ran. The recovered notes already show only all-ones reads of candidate B034, not a request/poll handshake; this remains a conclusion from saved records, not a fresh live-server check. Logged in `logs/current-handshake-attempt-audit-2026-12-14.md`.

### Dec 14 — cross-checked the secure-write path against a second community RE project

Read `lorek123/bc250-notes` at pinned commit `e670762077599e3968b430073963bf3468e51e54`, without running code. Its literature survey describes Q3:`0x98` as a nonzero-argument write of fixed `0xff` to a supplied SMN address, with zero reported dangerous. This independently aligns with our BC/4700S static handler matrix, but the survey itself says the community findings were not retested on that author's board. It provides no missing GPU wake sequence and does not resolve 4700S target mapping. Added `logs/external-bc250-smu-crosscheck-2026-12-14.md` and source entry. No hardware commands were issued.

### 2026-12-14 update: later-build transfer-slot cross-check

Fresh offline Ghidra decompilation traced the C03-equivalent transfer-metadata routines in C06, C07, and C0A. The ring-derived targets are `0x19410` for C06/C07 and `0x19430` for C0A; the corresponding table-pointer slots are four bytes later (`0x19414` and `0x19434`). This resolves the static address-porting gap for C03, C06, C07 and C0A, but does not validate the live overwrite, queue state, or GPU wake. A follow-up Ghidra trace now maps the 046E image too: target `0x19400`, pointer slot `0x19404`. Full method and exact decompiler evidence: `logs/xtensa/c06-c07-c0a-transfer-slot-xref-check-2026-12-14.md` and the adjacent `*-transfer-table-pointer-trace.c.txt` artifacts.

### 2026-12-14 — rechecked the Debian research node without changing it

Tailscale confirms `debian` (<TAILSCALE_IP>) is online and directly reachable, but SSH on port 22 times out and common SSH/HTTP/SMB/NFS ports are not accepting connections. `tailscale ssh` stopped at unknown-host-key verification; host-key checks were not bypassed and no password was sent. No remote command ran and no local mount exposes its files. Therefore the archived drive notes remain the only available evidence about whether the wake handshake was attempted; this is not a fresh remote audit. Detailed results and the exact port list are in `logs/debian-remote-access-check-2026-12-14.md`. No BC/4700S hardware or firmware was touched.

### 2026-12-14 — distinguished AFU image checking from the actual recovery flash

Compared the supplied UEFI Shell photos with the saved recovery record and AFU help. `/D` only displayed/checked the ROM file; `/O` is the backup option. The later command `AfuEfix64.efi before.rom /P /B /N /R /K` did run a flash: the screen reports erase, update and verify completion for Boot Block, Main Block, NVRAM Block and NCB Block. The saved notes identify USB `BEFORE.ROM` as a copy of the prewrite `read1.bin` dump (16 MiB, SHA-256 `4b7f4ab7a8c415c78593e197e97de276fdc48096ffad577b2302b662cda454a3`), not AMD's public C0A package image. It is a prior board dump with historical NVRAM/UMA settings, not factory stock. The photo does not independently prove a subsequent full-chip readback or successful POST. Details: `logs/uefi-shell-flash-screenshot-audit-2026-12-14.md`. No additional flash or hardware action was taken.

### 2026-12-14 — completed the live read-only 4700S SSD and Codex-session cross-check

Found that SSH must use Tailscale's TCP proxy (`ProxyCommand=tailscale nc %h %p`); direct SSH to the Debian Tailscale IP still times out. The known ED25519 host key matched. The 4700S SSD is mounted on Debian as `/mnt/4700s-research-ro`, `/dev/sdc3`, Btrfs read-only with `rescue=nologreplay`. Confirmed the source `combined-c03-gate-run.jsonl` has 11 lines and SHA-256 `08e9e188c85afb7e91d3ae99624d0cdc9fb137cedd821a39f210c18a23ad82eb`, matching our local archive byte for byte. It contains the preparation/gate/BAR5 test, not the BC B00C/B034 request-poll, credit restore, or GTS setup. Read the remote `STATUS.md` and scanned the full saved Codex JSONL (219,530 records through 2026-12-11T06:50:11Z); these preserve static analysis and offline payload work but no verified 4700S handshake run. The SSD/session snapshot predates the Dec 14 AFU photo and does not establish current flash contents or a later POST. Replaced the stale SSH-timeout-only caveat in `logs/current-handshake-attempt-audit-2026-12-14.md`. No BC/4700S hardware or firmware was changed; the SSD remained mounted read-only.

### Dec 14 — independently reran the 4700S handshake corpus scan

Re-executed `scripts/scan_4700s_handshake_corpus.py` against the current local research corpus (3,557 unique files). It again found zero exact little- or big-endian byte matches for the BC timing word, local handshake operands, or mapped global-address candidates in the scanned 4700S images/modules. This confirms the saved scan output is reproducible on the present corpus; it still cannot rule out runtime-constructed equivalents or different sequencing. An attempted live Debian refresh now receives SSH `Permission denied`; the earlier authenticated, read-only drive/session audit remains the last successful remote observation. No hardware or firmware was touched.

### Dec 14 — byte-verified the preserved 4700S recovery images

Compared all local 16 MiB recovery copies. The three stored `read1.bin` copies and `read2.bin` are identical (SHA-256 `4b7f…54a3`); `NOW1.ROM` and `NOW2.ROM` are also identical to each other (`c6a4…e4c1`) but differ from `read1` at 8,003 byte positions. The archived 512 MiB `AFTER.ROM` differs from `read1` at exactly the four documented APCB checksum/placement/size bytes. The 7,999-byte `NOW` vs `AFTER` difference is confined to the first 128 KiB, predominantly the variable-store area, and includes NVAR records; this is consistent with populated/preserved NVRAM but does not date or attribute the writes. The separate factory image hashes to `ad11…a67f` and differs from the prewrite board dump. The Dec 14 AFU photo is consistent with an attempt to program `read1`, but the exact USB file and any later chip readback are absent. Full hashes, offsets, caveats: `logs/recovery-image-byte-crosscheck-2026-12-14.md`. No hardware or firmware was touched.
### Dec 14 — compared executable UEFI modules across saved recovery images

Ran the bundled UEFIExtract NE alpha 76 on temporary copies of `read1.bin`, `NOW1.ROM`, `AFTER.ROM` and factory `board-stock.bin`; preserved source images were untouched. The parser found the same 72 post-NVRAM FFS file records in `read1`, `NOW1` and `AFTER`; all record identifiers, offsets, sizes and CRCs matched. Independently SHA-256 hashed the extracted GFX PEI and Base PEI TE bodies: both are byte-identical across those three images. Exact comparison against public C0A then revealed four `.text` bytes in those two modules: GFX PEI `0xE2A4BA` changes `JNE` to unconditional `JMP`, preserving an attribute-2 descriptor even with PCD token `0x4b` zero; NBIO Base PEI `0xE30AD6` replaces `SETE CL` with three NOPs, removing a token-zero contribution to a helper argument. Their source and purpose are unknown. They appear in the last-known-booting `read1` and therefore do not by themselves explain why a subsequent flash attempt failed to POST; they also do not implement GPU cold-start. The `NOW1` difference is concentrated in NVAR and the `AFTER` variation is the four previously recorded UMA/APCB bytes. Factory `board-stock.bin` uses stock C0A versions of these two modules, so it is not byte-equivalent to the last-known-booting dump. Current SPI contents and the reported no-POST remain unresolved without a fresh readback. TE bodies and disassemblies are now preserved under `extracted/recovery-dec06-read1/` and `disassembly/recovery-dec06-read1/`. Details: `logs/recovery-image-uefi-structure-audit-2026-12-14.md`; extraction script: `scripts/audit_recovery_uefi_modules.py`. No board or firmware was touched.
Cross-checked the 3-byte NBIO Base edit against the Dec 4 post-boot report: the same `0xE30AD6–0xE30AD8` replacement was reported verified on the live board, followed by successful POST and PCI enumeration as `1002:13fd`. That experiment still failed before GPU SMU/CU initialization, so it validates identity/profile exposure only. The archived report's raw chip reads are absent locally; this is cross-document corroboration, not an independent hash of that experiment's SPI image. This same patch is present in `read1`, `NOW1`, and `AFTER`; current flash after the later AFU operation remains unknown.

## 2026-12-14 continuation: compare saved PSP NV-data payloads

Extracted PSP directory 0 entries 13 (`PSP_NV_DATA~0x4`) and 14 (`PSP_BOOT_TIME_TRUSTLETS~0xc`) from the saved 4700S recovery images using PSPTool in a temporary venv. `read1.bin`, `NOW1.ROM`, and `AFTER.ROM` contain byte-identical copies of both entries. `board-stock.bin` has the same boot-time trustlets but differs in 67,698 byte positions of the 128 KiB PSP NV-data entry. This accounts for a large portion of the previously observed differences near 0x9Bxxxx; the semantics of the opaque NV records remain unknown. It does not establish that the NV data caused the no-POST condition, and the current chip contents remain unverified. No data was written to hardware; no BC-250 or Gemini-folder files were touched. Full method and limits: `logs/psp-payload-crosscheck-2026-12-14.md`.

## 2026-12-14 continuation: identify the nature and limits of PSP NV-data differences

Audited the public `PSPReverse/amd-nv-tool` parser at pinned commit `5a055a1ae7870f1e77d87dcf0b178580c86d5685`. Its code models NVx2/NVx3 as HMAC-authenticated sequences with AES-CTR-encrypted fields and requires an external LSB key or secret to decrypt; none was available or used. The first 64 KiB NVx3 block parses in read1 and factory images, while strict parsing of the second half stops on a record-layout assertion, so I am not calling either second half valid or corrupt. The image comparison itself remains firm: read1/NOW1/AFTER have identical PSP NV-data and boot-time trustlets; factory stock has different NV-data but the same trustlets. This is opaque per-system PSP state, not evidence of a readable GPU enable switch. Recorded the parser source, hashes, exact limits and no-transplant warning in `logs/psp-nvdata-format-audit-2026-12-14.md` and `SOURCES.md`. No chip access, firmware writes, register writes, boot changes, or BC-250 actions.

## 2026-12-14 continuation: clarify the successful AFU command

Checked the exact AMD C0A package `FLASH.nsh` and guide against the user-provided AFU screen. AMI Aptio AFU's generic documented meanings are `/B` boot block, `/P` main BIOS, `/N` NVRAM, `/K` non-critical blocks, and `/R` preserve SMBIOS. The screen's NVRAM/NCB erase-update-verify lines are consistent with `/N` and `/K`; `/R` is not a recovery flag. This confirms AFU did attempt and internally verify the shown writes, while leaving full-chip equality, unrequested ROM-hole coverage, and a successful POST unproved. Added the exact package hashes, scope and limits in `logs/afu-flash-option-meaning-2026-12-14.md`, and appended the correction to the screenshot audit. No hardware was touched.

## 2026-12-14 continuation: bound RP2040 SPI-reader risk

Checked Winbond's W25Q128JV datasheet and RP2040 `pico-serprog` documentation. If (and only if) the exact fitted part is W25Q128JV SOIC-8, pins and family voltage are now documented in the experiment plan. Clarified that flashrom `-r` is only a software read command; a programmer can still electrically drive VCC/SPI, and powering the motherboard at the same time risks contention while powering the chip on an unplugged board can still back-feed other rails. Because the exact chip suffix, adapter circuit and isolation topology are not verified, no damage-free in-circuit read can be promised. Added a staged future read path and stop conditions. No board/programmer was connected or modified.
### Dec 14 — distinguished JV and JW SPI flash voltage families

Checked Winbond manufacturer product records: W25Q128JV is 2.7–3.6 V, while W25Q128JW is 1.7–1.95 V. A 4800S archive filename containing `W25Q128JW` cannot be used to choose a programmer voltage for the 4700S. The owner photo available locally does not resolve the actual chip marking, so exact part identification remains open and no clip/programmer connection is recommended from the current evidence. Updated the SPI read-path log and source list. No hardware was touched.

### Dec 14 — traced the public Cezanne PSP SVC 0x28 mailbox path

Disassembled the SVC 0x28 route in three public Cezanne PSP Stage-2 builds. Each routes the ABL request tuple (message ID, message argument, result pointer) through a shared PSP-to-SMU request/response helper; in the current build the handler at `0x7864` loads the three saved arguments and calls helper `0x6e84`. That tuple matches the 4700S/BC ABL `ChangeGfxMode` callsite (`0x0b`, mode zero, result pointer), making an analogous PSP-mediated route plausible. This is cross-generation evidence only: the 4700S receiver is still untraced, and no evidence says this bridge performs the BC-only extra wake sequence. Added a reproducible script and bounded report. Static analysis only; no hardware or firmware action.


### Dec 14 — cross-checked public bullo95 BIOS startup modules against the owner's dump

Re-ran the selected UEFI PEI body audit on public Images D/E, the saved `read1.bin`, and official C0A. Both public Images D and E contain `AmdNbioBaseARIPei` and `AmdNbioGfxARIPei` bodies byte-identical to official C0A. The corresponding two modules in `read1.bin` have different SHA-256 hashes (same sizes), consistent with the previously documented small code edits. This means the author's reported APCB test is evidence against the stock C0A PEI path, but it is not an exact experiment on `read1.bin`; the impact of its PEI edits remains unknown. The audit covered these two selected modules, not every firmware component. Reproduction and hashes are in `logs/bullo95-uefi-module-crosscheck-2026-12-14.md`. Offline read-only analysis only; no hardware/firmware changes, and Gemini folder untouched.

### Dec 14 — completed full executable and Setup comparison of public APCB images

Expanded the previous two-PEI cross-check to every UEFIExtract-parsed TE/PE32 image section. Each image (public D, public E, owner `read1`, official C0A) yielded 241 bodies. D/E match 241/241, proving the six-byte APCB-only patch changed none of the parsed executable bodies. E vs `read1` has nine different bodies: AmdVersionDxe, Setup, HardwareSignatureEntry, AmiDeviceGuardApi, SbRun, SbRunSmm, AmdVersionPei, AmdNbioGfxARIPei, and AmdNbioBaseARIPei. E's two graphics PEIMs match C0A; `read1` differs in them. Parsed the changed E Setup IFR: 40 forms/261 controls overall, but GFX Configuration form 0x274F has zero controls and the searched integrated-GFX/CU/UMA labels are absent. This rules out a visible GFX Setup control in Image E and strengthens the finding that APCB changes alone did not start GFX in that image; it does not prove the owner PEI edits matter or identify the other module differences' effects. Full evidence: `logs/bullo95-executable-section-comparison-2026-12-14.md`; JSON, summary, persistent Image E extraction, and comparison script are preserved. Offline only; no hardware/firmware changes; Gemini folder untouched.

### Dec 14 — attributed the saved GFX-mode APCB flash and corrected the postboot platform

Read the mounted 4700S SSD strictly read-only. Its same-session records show two identical 16 MiB pre-write reads, a flashrom internal-programmer log reporting erase/write plus verify success, and a post-write 16 MiB readback byte-identical to the candidate (SHA-256 `46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547`). The candidate differs by 11 bytes, adding a four-byte APCB/CBSG record consistent with the previously traced ABL config key `0x016A=1`. The flash timestamps fall at the end of a journal boot that identifies the CPU as AMD 4700S, strongly attributing the write to that board. Crucially, the later `postboot.log` is from a different boot: its system journal identifies an AMD BC-250, BIOS P3.00, and CPU AMD BC-250. It naturally reports `1002:13FE` and 24 CUs; the installed safety probe expected 13FD and stopped before BAR access. That result is not evidence the patched 4700S GPU woke. No same-board post-write 4700S boot result is preserved, and later AFU activity leaves current SPI contents unknown; this does not establish that the APCB edit caused the reported no-POST. Full evidence, hashes and limits: `logs/gfxmode-apcb-flash-attribution-2026-12-14.md`. No live board/register access or firmware write occurred during this audit; the Debian SSD was mounted read-only and Gemini files were untouched.

### Dec 14 — compared Dec 11 pre-write 4700S SPI dump with Dec 6 recovery dump

Recovered the saved Dec 11 pre-write dump from the Debian host's read-only mounted SSD and verified its SHA-256 against the two recorded identical pre-write reads. Compared it offline with `recovery-dec06/read1.bin`: both are 16 MiB, but 2,687,635 byte positions differ (16.02%, in 34,714 contiguous runs). Largest run is 32,660 bytes at `0x9a3b79–0x9abb0c`; other major differences cluster across `0x8xxxxx`, `0x9xxxxx`, `0xbxxxxx`, and `0xe0–0xe8xxxx`. This proves these two dumps are not byte-identical; the ranges have not yet been semantically classified, so this is not evidence that either is factory-good or that these differences caused the boot failure. Full hashes and limits: `logs/dec11-prewrite-vs-dec06-bios-compare-2026-12-14.md`. Offline read-only analysis only; no hardware access or writes; Gemini folder untouched.

### Dec 14 — classified the saved Dec 11 pre-write image against C03 and the last-known-booting dump

New offline result: the 16 MiB pre-write image differs from the Dec 6 `read1.bin` at 2,687,635 positions (16.02%), but differs from the preserved C03 updater at only 3,595 positions. Of those, 3,588 are in the first 128 KiB NVAR area, three are APCB bytes, and four are decoded PEI code edits. UEFIExtract found 206 identical unambiguous TE/PE32 bodies between pre-write and C03; only GFX PEI and NBIO Base PEI differ, while SMU PEI is identical. Disassembly confirms GFX `JNE→JMP` preserves the likely UMA descriptor at token 0x4b, while Base `SETE CL→NOP×3` removes a token-zero contribution to a helper argument. PSPTool reports pre-write SMU 0.46.D / ABL 21.4.7 and 12 primary-directory entries, versus `read1` SMU 0.46.E / ABL 21.5.26 and 17 entries. This explains why the raw prewrite/read1 diff is not a simple corruption metric. The two PEI edits predate the later 11-byte APCB candidate, but their boot impact remains unknown; no current SPI readback or same-board post-write boot exists. Preserved three TE bodies and their disassembly, with hashes and caveats in `logs/prewrite-c03-read1-classification-2026-12-14.md`. Offline only; no hardware write or read, BC-250 untouched, Gemini folder untouched.

### Dec 14 — validated the reconstructed GFX-mode APCB candidate structure

Applied the 11 archived byte changes in memory to the saved Dec 11 pre-write image (no patched file written). The reconstructed full-image SHA-256 exactly matches the archive's candidate/readback hash `46156c…1547`. The APCB checksum validates to a zero sum over the declared `0x48c` bytes; saved official C03/C0A and community D/E images validate under the same additive rule. The APCB extent, CBSG group extent (`0x54→0x58`) and nested record extent (`0x20→0x24`) each grow by four bytes; the resulting CBSG end equals the APCB end. This supports that the archived edit is structurally/checksum-consistent and makes an outer-length/checksum failure less likely. At this point the record was structurally validated but its selector had not yet been decoded; see the subsequent Dec 14 entry for the ABL selector/value trace. It still does not establish runtime consumption, same-board POST, or GPU startup. Reproducible output and caveats: `logs/gfxmode-apcb-structure-validation-2026-12-14.md`; script: `scripts/audit_gfxmode_apcb_record.py`. No hardware or firmware was touched.

### Dec 14 — decoded the candidate APCB key through the ABL mode gate

Cross-referenced the reconstructed candidate against the ABL1 parser bitfield operations and selector-`0x16a` caller. The added descriptor is `0x00016a01` (selector `0x16a`, one-byte width); the corresponding third packed value byte is `1`. The ABL compares that returned byte with one, sets `Phase1 AgesaBootMode=6`, and—if the earlier supervisor request succeeded—calls the early GFX-mode SVC path with mode argument zero. This path also modifies the AutoCal context byte. C03 ABL1 shares its complete body with C06/C07/C08; its nonzero GFX-SVC status path reaches a terminal spin. Therefore the candidate could plausibly cause a pre-OS hang if that request fails, but no same-board post-write boot or live SVC status ties this to the reported no-POST. This is a stronger interpretation than the earlier “unknown config key” wording; it still does not demonstrate GPU activation. Details and reproducible parser output: `logs/gfxmode-apcb-structure-validation-2026-12-14.md`, `scripts/audit_gfxmode_apcb_record.py`. Offline only; no firmware or hardware was touched.

### Dec 14 — corrected Dec 13 boot attribution to BC-250

Read the root/system journal for boot ID `5eb0427800cf4f1bbf1003627dff992c` from the Debian-hosted SSD while it was mounted `ro,rescue=nologreplay`. Although user-session records use hostname `4700s` and start `codex-amd4700s-resume.service`, the system journal reports DMI `AMD BC-250/AMD BC-250`, BIOS `P3.00 12/09/2021`, CPU0 `AMD BC-250`, and PCI endpoint `1002:13fe`. AMDGPU identifies Cyan Skillfish, creates a KFD node, reports 24 active CUs, and initializes; the kernel then reports `Cannot find any crtc or sizes`, while KDE reports no outputs. This is the BC-250 boot, not a 4700S boot. An earlier progress entry already had this attribution; the mistaken hostname-only interpretation is corrected here. This log is useful as a BC-250 driver control but provides no evidence of a same-board post-write 4700S boot or GPU state. Evidence/limits: `logs/dec13-bc250-attribution-2026-12-14.md`. No hardware or firmware was touched; the SSD stayed read-only and Gemini files were not accessed.
### Dec 14 — traced the Cezanne SVC 0x61 state to its downstream consumer

Continued the unresolved Cezanne reference audit rather than treating the iGPU-disabled SVC candidate as a dead write. In public TypeId 0x73 Stage 2, the `0x101a8` global written by the SVC 0x61 handler is also loaded in an AGESA bootloader-management path. That consumer checks the word, extracts bits 0–15 and 16–23, and passes them through a routine whose adjacent diagnostic is “Managing Recovery Mode.” A further call (`0xcde0`) packs fields into a PSP-internal reference-counted record; its tail (`0x7bfc`) validates/releases the record, not dispatches an SMU command. This is a concrete downstream use, but neither the global's semantic name nor an SMU/GPU effect is proven. Added `logs/abl/czn-svc61-state-consumer-trace-2026-12-14.md` and reproducible static scanner `scripts/trace_czn_svc61_consumer.py`. Reproduced the two literal references against SHA-256 `eb8edf5bcaf75e72bd7cc43e4cf5a18150d3a853e254c21f96ab9588f42dc6a8`. No runtime tests, hardware access, firmware modification, or BC-250 changes.
### Dec 14 — resolved the Cezanne SVC 0x61 caller's packed fields

Extended the Cezanne reference audit into the actual caller function at TypeId 0x30 module offset `0x718`. SVC `0x61` does not take a boolean: the caller packs a 16-bit field from one local byte (special value `0x0068`) and a second parameter byte. The path is reached when context byte `+0xfc` is nonzero or the record key is `0x68`; for key `0x60` with that context byte set, the caller rewrites the fields to `0x68` and `fp+8` before proceeding. This narrows the likely purpose to a command/state update but still cannot name selector `0x68` or prove GPU semantics. Saved the fixed Thumb listing in `logs/abl/czn-svc61-call-context.instructions.txt`, added `scripts/disassemble_czn_svc61_call_context.py`, and expanded the consumer trace. No hardware or firmware was touched.

### Dec 14 — corrected an inverted Q3 dispatcher predicate

Re-read the actual C03 Xtensa instructions at `0x0ef9–0x0f24` after comparing them with the public 4700S journal's reported Q3 `0xfd` result. Found that the prior interpretation in the Q3 permission audit was inverted: after clearing permission bit 1, the dispatcher restores it immediately when the startup flag is zero; if the flag is nonzero, it restores the bit only when the internal read at `0x03210064` equals `0x80000000`. Therefore secure Q3 commands are denied when the startup flag is nonzero AND that internal read differs from `0x80000000`. Updated the static audit script and its notes, plus `REGISTER_MAP.md`, `EXPERIMENT_PLAN.md`, and the handler analysis. The community journal's host read of `0xffffffff` is a distinct access and does not establish what the SMU's local read returned; its observed status `0xfd` is consistent with the denied branch but does not independently identify both runtime values. Q3:0x98 remains a distinct ungated fixed-`0xff` handler, not a way to send the missing arbitrary timing/handshake writes. This corrects our prior logic and removes the basis for assuming the BC key step alone would open 0x2a–0x2c on 4700S. Offline disassembly/script rerun only; no mailbox commands, hardware reads/writes, firmware edits, Gemini-folder access, or BC-250 changes.

### Dec 14 — mapped the BC BIOS3 zero-write gate step onto 4700S C03 (static only)

Corrected the interpretation of the BC BIOS3 EFI transfer: `0x37` is the Q2:0x0A transfer-table lookup key, while the DMA data word is zero and the forged table is arranged to place it at BC BIOS3 local `0x7b3c`. C03's corresponding Q3 permission field is `0x7af4`; an analogous table record would need its header at `0x7af0`. If a correctly adapted runtime transfer could write zero there, the corrected C03 dispatcher predicate suggests it could open the secure Q3 commands without editing signed SMU firmware. This is a new static lead, not a demonstrated exploit: C03 table/dead-zone layout, runtime overwrite, queue behavior, and any GPU wake remain unverified. The public BIOS3 utility is not portable unchanged and no live-write recipe was created. Full derivation and evidence: `logs/xtensa/q2-gate-zero-write-portability-2026-12-14.md`. Offline analysis only; no BC-250 or 4700S hardware/firmware touched, Gemini folder left untouched.

### Dec 14 — identified a conditional mailbox-only handshake route after the gate lead

Cross-referenced the C03 gate mapping with its existing Q3 `0x2a/0x2b/0x2c` secure SMN read/address-latch/write handlers. If the adapted Q2 transfer can open the relocated gate, these stock handlers could in principle let host software attempt the BC B00C/B034 handshake without first installing an RPC hook or editing the signed SMU. This separates the missing cold-start routine from the possibility of host-requested SMN operations. The path remains entirely untested; runtime gate overwrite, message availability, and local-versus-global address semantics remain unresolved. The local-to-global table suggests `0x0900b00c/0x0900b034`, but the separate Q3 helper's expected target is not proven, and a different access in that page reportedly hung. An acknowledgement would not establish credits, GTS setup, shader execution, or usable GDDR6. Added `logs/xtensa/q3-handshake-via-unlock-feasibility-2026-12-14.md` and updated `EXPERIMENT_PLAN.md` and `FINAL_REPORT.md`. Offline analysis only; no BC-250 or 4700S hardware/firmware touched, Gemini folder left untouched.

### Dec 14 — cross-checked the gate-transfer geometry against the actual board-stock PMFW

The preserved physical-board firmware is 0.46.E.0. Its Q3 permission field is `0x7af4`; an independent Ghidra trace gives Q2 ring base `0x184d0`, index-243 ring target `0x19400`, and transfer-table pointer slot `0x19404`. Thus both the ring/pointer geometry and gate data-slot relationship (`0x7af0` header → `0x7af4` data) now have static, version-matched addresses for the saved board image, instead of relying only on C03. Runtime dead-zone/table state, queue acceptance, DMA behavior, and overwrite remain unknown; this does not justify a hardware write, especially while the board is no-POST and current SPI contents lack an independent readback. Updated the gate note, handler audit, address table, experiment plan and final report. Evidence: `logs/xtensa/046e-transfer-slot-crosscheck-2026-12-14.md`, `logs/xtensa/q3-dispatch-permission-audit.md`, `logs/xtensa/q2-gate-zero-write-portability-2026-12-14.md`. Offline only; no hardware/firmware touched, BC-250 untouched, Gemini folder not accessed.

### Dec 14 — reconciled the board-stock exploit plan with the newly cross-checked 046E addresses

Found the existing `board-046e_exploit_plan.json` and compared it with the direct transfer-slot trace instead of leaving a duplicate profile. Its ring base `0x184d0`, index-243 target `0x19400`, pointer slot `0x19404`, gate `0x7af4`, and candidate record header `0x7af0` match the source/disassembly evidence. Replaced its stale `unverified` PMFW-body hash with the measured SHA-256 `5f86acf64b0c2482474c64aa4bbc75d5fbe21c4c7d9ce00e1e8a33f330e86454`, including the nested preflight field; added the evidence paths and outstanding runtime/address/recovery questions; corrected its stale “no reusable bundle” metadata to point at the separate, incomplete 046E wake-prefix bundle; and refreshed the plan's entry in `extracted/patch-candidates/generic-psp-smn-runtime-unlock/SHA256SUMS` (new plan hash `17d9dd5f…295f`). `sha256sum -c` verified all seven entries in that manifest. Removed the redundant static-profile file created during this turn. The plan remains explicitly dry-run and is not ready to invoke: actual SPI identity, runtime SRAM dead-zone, queue state, gate overwrite, and safe Q3 target are unresolved. No hardware/firmware touched; BC-250 untouched; Gemini folder not accessed.

### Dec 14 — refreshed the read-only Debian SSD/Codex snapshot check

Tailscale ping to `<TAILSCALE_IP>` succeeded; SSH authenticated using the previously supplied credentials for read-only inspection. `findmnt` confirms `/dev/sdc3` is Btrfs mounted at `/mnt/4700s-research-ro` with `ro,rescue=nologreplay`. The remote `amd-4700s-research/STATUS.md` and research tree are an older snapshot: the status records the combined C03 gate/BAR test (all-ones graphics reads, gate restored) and concludes no known host route; project artifacts top out at Dec 11, and the session/history listing shows no newer Codex conversation than Dec 11. That snapshot predates the Dec 14 static Q2 gate-portability and Q3-mailbox analyses documented locally, so it contains no evidence that those new paths were attempted. Remote drive and project files were only read; nothing was copied to or changed on the host. Gemini's separate investigation directory was not accessed; no BC-250 hardware was touched.


### Dec 14 — resolved the generic Q3 SMN target-address convention from its aperture code

Reconciled the Q3 helper disassembly with the archived BC community implementation. The helper does not reuse PMFW’s preconfigured local page-0x10 mapping: it computes the supplied target’s page (`target >> 20`), writes that page ID to the dedicated aperture-map entry 0x1c at `0x03220038`, then accesses the corresponding offset through slot 0x1c. The BC Q3:0x98 source independently shows the same formula (`page` into `0x03220000 + 0x1c*2`) and describes its argument as a global SMN target. Thus, for the BC startup’s PMFW-local operands `0x0100b00c/0x0100b034`, the corresponding generic Q3 target candidates are `0x0900b00c/0x0900b034`, based on the separately decoded local-page-to-global-page map. This resolves the static address convention and corrects earlier notes that called it unresolved or treated `0x0100b034` as the generic target. It does not prove a live response, safe access, successful gate opening, or GPU wake. Q3:0x98’s fixed `0xff` still cannot implement the required timing and controlled request/acknowledgement; Q3:0x2a/0x2b/0x2c remain gated and untested. Re-ran `scripts/audit_q3_smn_aperture.py` across BC P5 and five 4700S builds and regenerated `logs/xtensa/q3-smn-aperture-audit.md`. Updated `README.md`, `q3-smn-access-handlers.md`, the address-map audit, handshake feasibility note, `EXPERIMENT_PLAN.md`, `REGISTER_MAP.md`, and `FINAL_REPORT.md` to reflect the corrected distinction. All work was offline; no mailbox operation, hardware access, firmware modification, or BC-250 change occurred. Gemini’s separate folder was not accessed.

### Dec 14 — refreshed the 046E dry-run plan after resolving Q3 address semantics

Updated the board-stock 0.46.E.0 exploit-plan metadata so its outstanding question no longer says the generic Q3 argument format is unresolved. The remaining item now asks whether the statically translated global targets `0x0900b00c/0x0900b034` respond safely through Q3 on this exact PMFW build; static mapping is not live validation. Refreshed the plan’s SHA-256 entry and verified all seven files in the manifest successfully with `sha256sum -c` from the manifest directory. The plan remains dry-run only: no payload or hardware operation was performed, no firmware was changed, the BC-250 was untouched, and Gemini’s directory was not accessed.


### Dec 14 — separated Q3 mailbox targeting from the local Xtensa wake payload

Compared the offline wake-probe assembly with the resolved helper convention. The RPC probe is intended to execute local Xtensa load/store instructions and therefore retains PMFW-local operands `0x0100b00c/0x0100b034`; converting those literals to global addresses would be incorrect for that instruction path. Generic Q3 SMN helper calls instead use translated global targets `0x0900b00c/0x0900b034`. Cross-checked the pinned community journal directly: it reports Q3:0x98 to global `0x0900b100` hung the SMU, and separately reports a host-read hang at `0x0900e230`; these are attributed reports from another build/context, not tests of B00C/B034 or gated Q3:0x2a/0x2b/0x2c. Updated `audit_q3_fixed_ff.py` and regenerated its report to remove stale wording that treated the PMFW-local operand as the generic Q3 target. Updated the RPC/local-window audit, external-journal cross-check, Q3 handshake note, and final report. Verified the generator output matches the saved Q3:0x98 audit. No hardware/mailbox access or firmware changes; BC-250 untouched; Gemini folder not accessed.
### Dec 14 — separated Q3 handshake expressibility from safe GPU access

Traced the retained C03 secure SMN command set against BC's caller API. Q3 `0x2a` can read a 32-bit target; Q3 `0x2b/0x2c` latch a target and write a supplied 32-bit value. Thus, conditional on the gate-opening path and live helper behavior, those commands can represent the BC timing write, control-register read/modify/write, and acknowledgement polling; Q3 `0x98` cannot, because it hardcodes `0xff` and discards its readback. The critical qualification is that Q3 `0x2a/0x2c` share the same generic aperture helpers as Q3 `0x98`; the journal's reported Q3 `0x98` hang at another `0x090xxxxx` target therefore remains relevant caution, not a result specific to secure commands or B00C/B034. No live command was sent. Detailed note: `logs/xtensa/q3-secure-handshake-expressibility-2026-12-14.md`.

Read-only SSH through Tailscale to the Debian source drive: the first check in this turn used batch mode and therefore did not submit the already-provided password; it was not a valid test of password authentication. Retried interactively with the known host key and the supplied credentials. At 23:06, Debian again reported the 4700S SSD mounted Btrfs read-only with log replay disabled. Its STATUS.md still describes only the combined C03 preparation/framebuffer test and says no verified wake handshake; the research tree and saved Codex session still end Dec 11, before the local Dec 14 Q2/Q3 analysis. This agrees with the existing full-session audit; no new handshake attempt is present in the remote snapshot. No remote file was changed, and Gemini's directory was not accessed. See `logs/debian-remote-access-check-2026-12-14.md` and `logs/current-handshake-attempt-audit-2026-12-14.md`.



### Dec 14 — audited Tiny Core recovery kit offline

Verified the kit’s SHA256SUMS and confirmed that `read1.bin` exactly matches the preserved Dec 6 last-known-booting dump (16 MiB, SHA-256 `4b7f…54a3`); `stock.bin` exactly matches the preserved factory dump (`ad11…a67f`). Read `restore.sh` and found it is a genuine internal-flash write path: after two matching reads it asks for `YES`, then runs `flashrom -p internal -w`. It does not compare the current ROM against the known board image, validate target identity, or require preserving current reads off the USB. Its recovery steps also require reaching EFI and booting Tiny Core, so they cannot help if the board currently has no POST/EFI output. No script was run, no files in the kit were modified, and no board was accessed. Detailed safety audit: `logs/recovery-kit-offline-audit-2026-12-14.md`.


### Dec 14 — reconciled recovery kit with AFU screenshot history

Cross-checked the kit’s `read1.bin` against `logs/uefi-shell-flash-screenshot-audit-2026-12-14.md`: the pictured AFU write argument `BEFORE.ROM` is identified in the archived notes as a copy of this exact Dec 6 image. AFU reported block erase/update/verify and “Process completed,” so the kit’s default image appears to repeat a previously attempted write; no independent post-AFU full-chip readback is archived. A separate verified-pair Dec 11 pre-GFX-mode image also exists outside the kit, but its boot success is not documented and the later APCB candidate has no same-board POST record. Therefore none of these image choices should be re-flashed blindly; a fresh independent current SPI readback is the key missing evidence. See `logs/recovery-kit-offline-audit-2026-12-14.md`. Offline file/log review only; no board access, read, or write.


### Dec 14 — marked the local recovery kit as no-flash during research

After finding that its `restore.sh` can program firmware and that its default target appears to repeat the image shown in the AFU screenshots, added a prominent stop notice to local `4700s-recovery-kit/README.txt` and `STEPS_FOR_HOME.txt`. The notice says not to flash during this investigation, distinguishes the unknown current SPI from saved candidate images, and notes that the EFI/Tiny Core route cannot operate without EFI access. The flash script is unchanged; the physical USB stick was not connected or updated, so its copy may still have the older instructions. No board access or firmware write occurred. Full details/hashes: `logs/recovery-kit-offline-audit-2026-12-14.md`.


### Dec 14 — corrected the 4700S owner-board SPI flash identification

Re-opened the native-resolution motherboard macro `Pictures/Screenshots/IMG-20261207-WA0013.jpg`. It visibly shows the Macronix logo and a package marking consistent with `25U12873F` (likely MX25U12873F), not the earlier tentative Winbond JV assumption. Macronix's official datasheet gives 1.65–2.0 V (1.8 V nominal), 128 Mbit, and SOP-8 pinout 1=/CS, 2=SO, 3=SIO2, 4=GND, 5=SI, 6=SCLK, 7=SIO3, 8=VCC; direct 3.3 V signals exceed the part's VCC+0.5 V absolute input limit. This conflicts with public Winbond specimen reporting and an archived flashrom note saying W25Q128.V, so exact fitted part remains “likely, not electrically confirmed.” Do not connect a 3.3 V RP2040/clip. Corrected `EXPERIMENT_PLAN.md`, `PCB_COMPARISON.md`, `SOURCES.md`, and the SPI audit with the manufacturer's datasheet and uncertainty. No physical connection was made.


### Dec 14 — resolved the meaning of the conflicting flashrom chip label

Checked flashrom's upstream Winbond chip table: `W25Q128.V` is its generic family designation, not a full suffix/voltage identification. That archived log therefore does not justify calling the chip specifically W25Q128JV. Its Winbond-family detection still conflicts with the Macronix logo/marking on the owner macro photo. The likely explanations are different onboard chips, different specimen/capture attribution, or a bad/misidentified probe record; none is proven. Added this distinction to the SPI audit, experiment plan, PCB comparison, sources and final report. External voltage remains unresolved until the actual BIOS chip is identified; the photographed Macronix-like part must be treated as 1.8 V. Source: upstream flashrom chip table.


### Dec 14 — reconciled owner chip photo with manual JSPI evidence

Reviewed the board-scale underside image as well as the Macronix macro and the manual-derived JSPI table. The owner photo shows multiple candidate IC packages; the board overview cannot associate the Macronix-marked likely 1.8 V flash with the JSPI header. The manual labels JSPI power pins +3.3V_SPI but does not provide a schematic, so that label does not prove the Macronix part is the BIOS or establish its rail. The archived flashrom `W25Q128.V` is a generic Winbond-family identifier and is spatially unassociated with the macro photo. There are two incompatible identification observations whose relationship is unresolved: the Macronix-marked package in the owner photo and the generic Winbond-family response in the archived probe record. This does not establish that the board has two flash chips. Added `logs/owner-board-spi-location-review-2026-12-14.md`; no probing or electrical connection.


### Dec 14 — corrected stale 4700S no-POST status in current summaries

Cross-checked the later owner screenshots against the older no-POST wording: the board reached the UEFI shell, recognized the USB volume, and AFU reported erase/update/verify completion. This contradicts using the earlier no-POST report as the latest established state. The after-flash boot and independent current SPI readback are still unknown, so the correct status is “post-flash boot unverified,” not “confirmed bricked” or “confirmed recovered.” Updated README, FINAL_REPORT and the Q3 feasibility note; no board interaction or firmware action was performed by this review. Evidence: `logs/uefi-shell-flash-screenshot-audit-2026-12-14.md`.


### Dec 14 — independently reproduced the standard P5 APCB comparison

Read the separate Gemini audit without modifying its folder, then independently compared the local extracted 4700S C03 APCB entry against the archived standard `BC250_5.00.bin`. Parsing the header's declared length (0x488 / 1,160 bytes) gives exactly 12 differing bytes; the remaining 7,032 bytes of each 8 KiB extracted entry are identical. These differences are instance ID, checksum, date/version, and repeated UMA mode/size fields. This reproduces the other audit's narrow byte-level claim. It also exposed a comparator trap: the local `BC250_P5clv_8core_v2.ROM` APCB record is 0xB7C / 2,940 bytes, so it is a distinct variant; its first 1,160 bytes differ from C03 at 44 positions. Added a reproducible script, JSON output, and a note making this variant distinction explicit. No firmware or hardware was touched; the Gemini folder remained read-only. See `scripts/compare_c03_vs_bc_p5_apcb.py` and `logs/c03-vs-standard-bc-p5-apcb-crosscheck-2026-12-14.md`.
### Dec 14 — checked the pAMDora GPU-defect claim and CVE applicability

Re-read the preserved 39C3 subtitles against the official talk page. At 03:23–03:50, the researcher says the desktop kit is the same SoC/ROM family and explains that some chips are broken and sold with the GPU disabled. This makes defect-based salvage a stronger attributed explanation, but does not identify the defect granularity or diagnose the owner's chip. Cross-checked CVE-2025-29951 against AMD-SB-4013: it is described as a generic ASP bootloader overflow, but 4700S is not listed, and AMD's Ryzen 4000 desktop table does not list that CVE. The CVE therefore cannot currently be used as evidence of an applicable 4700S exploit. Updated the hypothesis matrix, source index and final-report summary; full limits and direct links: `logs/pamdora-defect-and-cve-scope-2026-12-14.md`. Offline transcript review and read-only web research only; no code execution, hardware access, firmware modification or Gemini-folder access.
### Dec 14 — reconciled AFU write against the known booting image

Cross-linked the AFU photograph with the preserved Dec 6 board dump and physical-board log. `read1.bin` is a verified 16 MiB full-chip image documented as booting Fedora at 256 MiB high UMA with PCI ID 1002:13fd. The photo's `/P /B /N /R /K` command reports erase/update/verify completion across Boot, Main, NVRAM and NCB blocks. The archive says `read1.bin` was copied to the USB as `BEFORE.ROM`, so this appears to have been an attempt to restore that known-booting image; the historical USB file itself was not hashed, and no independent post-AFU full-chip read or successful POST is recorded. This separates the earlier GRUB placement failure from the later reported firmware-level symptoms and means repeating the same write would not resolve the key uncertainty. Added `logs/post-afu-recovery-evidence-chain-2026-12-14.md` and a README status note. Archive/image review only; no hardware read/write, flash operation, BC-250 access, or Gemini-folder access.
### Dec 14 — used artifact timestamps to rule out the NOW captures as AFU readbacks

Checked preserved filesystem timestamps against the owner photo clock and recovery experiment note. `NOW1.ROM`/`NOW2.ROM` are dated 22:06 on Dec 7 and are identified in the experiment record as prewrite captures; the AFU programming photo shows 22:16. The later 22:41 `AFTER.ROM` is hash-matched to the deliberately modified 512 MiB UMA APCB candidate, not an external chip dump. Thus the archive has no post-AFU full-chip readback despite the later filename timestamp. File timestamps support the event ordering but are not cryptographic chain-of-custody proof. Added this chronology to `logs/post-afu-recovery-evidence-chain-2026-12-14.md`; no hardware access or firmware operation.


### Dec 14 — independently rechecked live upstream AMDGPU matching

Resolved `torvalds/linux` master to commit `741be8d29b7ed4f9410ff8e70589e93b816f150a`, fetched the AMDGPU PCI table, and compared its SHA-256 with the archived current-mainline copy: exact byte match. Current upstream still has no explicit Cyan `13FD` entry, but its wildcard AMD VGA-class entry assigns generic IP discovery, consistent with the previously observed 1002:13FD/class 030000 probe. This confirms that an ID-table omission is not the reason for the earlier probe failure and offers no new wake-up path. No code, board, or firmware changed. Details: `logs/linux-master-cyan-skillfish-recheck-2026-12-14.md`.


### Dec 14 — checked the Debian SSD's later live FLR snapshots

The local `/home/user/mnt-4700s*` paths were empty mountpoint directories, so they were not evidence of mounted drives. Reconnected to Debian through `tailscale nc`; verified `/mnt/4700s-research-ro` is `/dev/sdc3` Btrfs mounted `ro,rescue=nologreplay`. Found seven small Dec 11 snapshots missing from the local archive and exported them with their SHA-256 values after checking the hashes directly on the source. On boot `[REDACTED_UUID]`, an archived PCI FLR returned but six candidate GC/GFXHUB reads stayed `0xffffffff`; meanwhile other MMHUB/control/aperture reads were meaningful, and a paired 13fd/13fe snapshot differs at two candidate MMHUB offsets. This narrows “whole BAR dead” but does not validate the GC map, prove an internal reset, or diagnose silicon. Confirmed the historical combined C03 gate JSONL contains only Q0:0x02 and Q3:0x1b; no B00C/B034 handshake, credits or GTS. All evidence predates the Dec 14 AFU event and says nothing about current post-flash state. No board/BC-250 was accessed; Debian SSD remained read-only; Gemini folder not accessed. Details: `logs/debian-ssd-flr-crosscheck-2026-12-14.md`.


### Dec 15 — traced the MMHUB engine-0 readback to Linux GART setup

Matched the remote paired MMHUB snapshot to the generated MMHUB 2.0 header by exact address arithmetic: BAR5 `0x69c1c/0x69c20` are candidate engine-0 invalidation range LO/HI. Upstream `mmhub_v2_0_program_invalidation()` explicitly writes `0xffffffff/0x1f` across 18 engines during `gart_enable`; the BC values therefore match driver initialization exactly. The 4700S `0/0` is consistent with its logged invalid-IP-discovery failure before GART setup. This removes a misleading hardware-health contrast; 13fd MMHUB identity remains unproven and the graphics startup result remains unresolved. Archived current upstream source/header with SHA-256 and corrected Linux, map, source and final-report docs. No hardware/register access. Details: `logs/mmhub-engine0-gart-programming-correlation-2026-12-15.md`.


### Dec 15 — reconciled the Debian SMN bank capture against existing CU-mask work

Re-opened the exported paired `0x5d000–0x5dfff` SMN dumps and statically reviewed the archived read-only module source. The raw `0x5d5c1` quartet is `ff ff ff ff` on the 4700S and `18 18 18 18` on BC-250, but the mask interpretation and its limitations were already documented in the Dec 8 comparison note. No independent asymmetric-board control, register definition, or new consumer appears in this export. Therefore this is not a new confirmed GPU recovery lead; it remains a candidate that could indicate either a disabled-WGP mask or an inaccessible/unpowered block. No module execution or hardware access. Hashes and reconciliation: `logs/debian-smn-bank-reconciliation-2026-12-15.md`.


### Dec 15 — checked a newer public Cyan driver patch series for 4700S applicability

Reviewed and hash-preserved six relevant SkillFishOS kernel patches at pinned upstream commit `ca65e8d860cc32bae6bc850f06da23584942360d`. The filenames use an `ariel` prefix, but the repository is BC-250-focused and the CU/WGP unlock patches explicitly guard PCI ID `0x13FE`. Their CC/SPI writes occur in the driver's CU-enumeration routine after graphics IP setup; adjacent GFXOFF/KIQ patches address power-state hangs and all-ones MMIO, while the fault probe changes logging only. This is a genuine source cross-check, but no new 4700S wake path: it confirms CU unlock is downstream of GPU discovery and does not address `0x13FD` cold start or the missing SMU sequence. No patch applied or built, no hardware access, and Gemini folder untouched. Details and artifact hashes: `logs/skillfishos-kernel-patches-review-2026-12-15.md` and `sources/SkillFishOS-driver-patches-2026/`.


### Dec 15 — verified the Debian SSD export is current

Reconnected to the authorized Tailscale host and confirmed `/mnt/4700s-research-ro` is `/dev/sdc3` Btrfs mounted `ro,rescue=nologreplay`. The newest live-bios file is dated Dec 11 at 18:15 EET. Re-hashed all 108 remote files modified since Dec 10 and compared them with the local export: 108 identical, none missing or changed. There is no newer remote experiment evidence to reconcile at this time. This confirms archive currentness, not the board's present hardware state. No module execution or hardware/register writes. Details: `logs/debian-ssd-currentness-check-2026-12-15.md`.

### Dec 15 — traced the NBIO Base PEI PCD 0x4b consumer into descriptor tables

Traced the C0A NBIO Base PEI token-0x4b branch through its generic descriptor interpreter, and confirmed the BC-250 caller uses the same structure with local token 0x82. The initial note wrongly implied that table contents were not yet decoded; that earlier work already exists in `scripts/base_tables.py` and `logs/base-tables.txt`. See the immediately following correction for the verified table replay and register-field cross-reference. This offline trace involved no hardware/register writes, flash, reboot, BC-250 changes or Gemini-folder access.


### Dec 15 — corrected and extended the NBIO Base PEI token-0x4b trace

Correction: the initial note above incorrectly said the descriptor tables were undecoded. Existing `scripts/base_tables.py`, `logs/base-tables.txt`, `GPU_INITIALIZATION.md` and `REGISTER_MAP.md` already contained that work. Re-ran `.venv/bin/python scripts/base_tables.py` in the isolated project environment and confirmed its entire output is identical to `logs/base-tables.txt`. Then cross-mapped the nine token-zero-selected RMWs against the pinned Linux NBIO 2.3 register/mask headers: candidate fields set `EPF0_DUMMY_EN`, set EPF0 device ID `0x145a`, set class code `0x130000`, and clear EPF0 `FUNC_EN`; other fields alter EPF1/EPF0 PCI straps. This directly supports a firmware PCI-hiding/re-identification mechanism and agrees with the reported stock `1022:145a` identity. It still says nothing about GFX island wake or CU functionality, and NBIO 2.3 field naming remains unverified on the 4700S. Corrected the new note and updated HYPOTHESES, GPU_INITIALIZATION, REGISTER_MAP, FINAL_REPORT and README. No hardware/register access, BIOS write, reboot, BC-250 modification, or Gemini-folder access. See `logs/4700s-pcd-4b-nbio-base-descriptor-trace-2026-12-15.md`.

### Dec 15 — cross-checked the unresolved `0x1013400c` index

Rechecked the local NBIO 2.3 register headers and exact-address searches. The `0x000c` `mmPCIE_INDEX` name is from an unrelated base-0 SYSDEC block, not the firmware SMN index. A current NBIO 7.9 header has an address block based at `0x10134000`, but its named registers begin at offset `0xd040`; it is a different IP generation and does not resolve offset `0x0c`. No register name or function is assigned. `0x1013400c` remains an unresolved firmware-controlled index; see `logs/1013400c-register-map-crosscheck-2026-12-15.md`. Offline only; no hardware or firmware changes.

### Dec 15 — resolved the C03 Q2 ring-overflow index arithmetic offline

Checked the actual C03 body literals and Q2:0x23 handler, not just its resemblance to BC BIOS3. Candidate argument 243 is below the C03 `0x1fffff` bound; adding it to the group-0 base `0x16c00000` yields low byte `0xf3`, which the handler uses as the next subqueue-1 ring index. A 31st q4 append begins at ring offset `0x780`, overwrites the adjacent counter words, and sets that low-byte index. The subsequent q1 append therefore lands at C03 `0x193f0`, exactly four bytes before the transfer-table pointer slot `0x193f4`; q4's own counter becomes 2 after the handler's increment. Added an offline arithmetic simulator and evidence note, and appended the finding to `SMU_PSP_ANALYSIS.md`. This is a more complete static port map, not a live exploit or proof of arbitrary code execution; queue state, runtime allocations, permissions, and GPU startup remain unverified. No SMU commands, hardware/register access, flash, reboot, BC-250 change, or Gemini-folder access. See `logs/c03-q2-ring-overflow-static-geometry-2026-12-15.md`.

### Dec 15 — cross-checked the 4700S dummy endpoint identity

Matched the NBIO Base PEI token-zero descriptor tuple (`1022:145a`, class `0x130000`) against the preserved hwdata PCI ID database: it labels `1022:145a` a Zeppelin/Raven/Raven2 PCIe Dummy Function and class `0x13` Non-Essential Instrumentation. Together with the descriptor's candidate EPF0 function-disable and dummy-enable writes, this strengthens the conclusion that firmware intentionally substitutes a placeholder PCI function. The exact strap field mapping remains a cross-version NBIO 2.3 inference; this does not establish whether the underlying GFX island is functional, fused, or powered. Recorded in `logs/4700s-pcd-4b-nbio-base-descriptor-trace-2026-12-15.md` and `GPU_INITIALIZATION.md`. Offline database comparison only; no board, firmware, or Gemini-folder changes.

Also compared archived NBIO Base PEI executable hashes: C06, C07, C08, C09 and C0A are identical (25,216 bytes, SHA-256 `0d7fa128fdf07c10ddc57075fcce1f4a0a8775f69f0c7989b905bdd242e08089`); C03 is a distinct body. This bounds the C0A descriptor trace across those five updates at the executable level, without implying runtime branch execution. Hash comparison only.

### Dec 15 — reconciled the dummy profile with the owner's booting image

Re-read the byte-level recovery audit and directly verified offsets in the preserved 16 MiB images. Factory C0A has `0f 94 c1` (`SETE CL`) at `0xE30AD6`; known-booting `read1.bin` has `90 90 90`, suppressing the token-zero contribution to the Base PEI descriptor selector. At GFX PEI offset `0xE2A4BA`, factory C0A has `75` while `read1.bin` has `eb`, preserving the graphics UMA descriptor. The recovery audit documents a later boot from this profile with PCI function `1002:13fd`, followed by AMDGPU discovery failure before SMU/GFX startup. This links the dummy-profile and UMA policy experiments to the known result: PCI visibility plus UMA reservation was achieved, GPU initialization was not. Current-board state remains unknown because there is no verified post-AFU SPI readback. Updated `GPU_INITIALIZATION.md` and `FINAL_REPORT.md`; no hardware, flash, or BC-250 access.

### Dec 15 — audited archived runtime evidence for a prior BC wake-handshake attempt

Rechecked the preserved Debian SSD export at the transaction level instead of relying on the earlier summary. The archived 4700S live captures show Q3 message `0x1b` (argument 3), candidate-credit reads, and a temporary framebuffer gate; none records the BC writes to `0x0100b00c` / `0x0100b034`. The host-SMN evidence at `0x0100b034` is explicitly two reads returning all ones. This means the available records do not show that the handshake was tried and failed; they show that it remains untested on the board. It does not establish that the handshake is safe, host-accessible, sufficient to start GFX, or a likely fix. Added a hash-indexed evidence note at `logs/debian-live-gpu-wake-runtime-audit-2026-12-15.md`. Offline archive review only; no remote command, BC-250 access/change, register write, flash, reboot, or Gemini-folder access.

### Dec 15 — corrected the pAMDora execution-level claim

Re-read the preserved primary 39C3 subtitles at the relevant timestamps. They describe PSP EL1 execution, explicitly say EL3 was not used, and separately state the BootROM FIQ bug was not exploited because the required non-watchdog FIQ could not be triggered. Updated `SMU_PSP_ANALYSIS.md`, `EXPERIMENT_PLAN.md`, and `FINAL_REPORT.md`, and added `logs/pamdora-talk-execution-level-and-gpu-relevance-2026-12-15.md`. This narrows the PSP lead: it does not demonstrate a BootROM exploit, signature bypass, or GPU wake sequence. No code ran and no hardware, firmware, BC-250, or Gemini directory was touched.

### Dec 15 — reconciled the BC wake-code comparison against the physical board's 046E PMFW

Cross-checked the prior public-release comparison against the exact 0.46.E.0 primary SMU body saved from the 4700S SPI image. Reproduced its four resolved accesses to `0x0100b034` and inspected the instructions: they OR bit 2 for indexed configuration transfers, while `0x0100b00c` has no resolved access. The board-stock body also has no resolved accesses to BC's post-ack timing/GTS destinations or its three GCEA credit targets in the existing bounded scans. This confirms that the archived physical-board PMFW does not contain the obvious BC startup sequence, while preserving the limits against computed/indirect or alternate-stage equivalents. Added `logs/board-046e-wake-sequence-crosscheck-2026-12-15.md` and linked it in `FINAL_REPORT.md`. Offline disassembly only; no board, BC-250, or Gemini-folder access and no hardware/firmware changes.

## 2026-12-15 — ABL SVC 4 mapping helper review

Reviewed the C0A ABL1 `0x5d62c` helper and its direct call sites. It page-aligns a caller-supplied address, calls SVC 4 to map the page, performs typed reads/writes through the returned pointer, and unmaps with SVC 5. This is a plausible PSP-side primitive to investigate, but we have not established address-domain access, service permissions for arbitrary SMN/GC pages, or reachability from pAMDora payload context. It does not show that the missing BC-250 GPU startup sequence can be replayed. Logged full evidence/limits at `logs/abl-svc4-smn-route-review-2026-12-15.md`. No hardware or firmware changes.

### Follow-up: resolved ABL SVC 4 call arguments

C0A ABL1 uses its SVC4 map/SVC5 unmap abstraction for real dword SMN reads and writes. Resolved direct callsites include reads at 0x13b00078 and writes at 0x13b00068, plus several other non-0x0900b000 addresses. No fixed ABL call found so far directly addresses the BC GPU wake page. One descriptor-driven read/write path remains to have its accepted address range traced; it cannot yet be called an arbitrary SMN write primitive. Full table and caveats: `logs/abl-svc4-smn-route-review-2026-12-15.md`. This is a limited but genuine PSP/ABL route lead, not a demonstrated GPU wake path. Static-only; neither board was touched.

### Address attribution refinement

Cross-checked resolved ABL SVC4 caller targets against PSPReverse’s SVC table and the public `amdpsp-re` SMN map. ABL reads the 0x5d000 SMU-fuse page, including 0x5d79c used by its GFX clock-cap policy; separate reads/writes hit 0x1c000/0x1d000 northbridge PCIe-function pages and 0x50000 UMC0. This narrows the likely purpose of those calls: they access config/fuse/memory-controller regions, not the missing GPU wake page. The 0x13b00000 page remains unidentified. The public map is cross-generation and tentative. No hardware touched.

### Descriptor-driven SVC4 path bounded

Traced the previously unresolved ABL callback path from registration (`0x6128a` stores callback `0x5faf5`) through wrapper `0x60d34`, parser `0x5faf4`, and node-index setup (`0x66b48`, callers `0x5e182`/`0x5e4d2`). Its address templates use fixed SMN regions `0x50000`, `0x53000`, and `0x1c000`; caller-derived selectors are byte-sized, and valid loop indices are nonnegative signed-byte values. A conservative arithmetic bound is `0x07f5b0ff`, so this built-in callback cannot generate the known global wake targets `0x0900b00c/0x0900b034`; the fixed middle-address bits also exclude local `0x0100b00c/34`. This does not constrain a custom payload directly invoking SVC4. Reproducible bound: `scripts/audit_abl_smn_descriptor_bound.py`; full trace/limits: `logs/abl-svc4-smn-route-review-2026-12-15.md`.

### Dec 15 — checked whether pAMDora's ABL0 context could reach SVC4

Reviewed the pinned ABL0 payload, ABL0 C0A SVC instruction listing, RP2040 PIO SPI injector, and 39C3 exploit transcript. The payload invokes SVC1 before replacing its SVC vector, while a later ABL stage demonstrably uses SVC4/5 for SMN map/unmap. This makes an ABL0 SVC4 call before vector replacement a concrete, still-unproven avenue to test the missing wake writes without modifying signed PMFW. No active service implementation or arbitrary-address permission was found, and the known wake addresses have not been tested or mapped through this route. The PIO design overlays SPI read data and toggles target reset; it is not itself a BIOS-chip write, but requires exact build/wiring compatibility and a working path into ABL0. No payload was modified/built/run and no hardware was touched. Evidence: `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`.

The reference injector's fixed flash offset/size is an exact fit for sampled C03 ABL0, but not later images: C06–C08 move the entry by `0x200`, C09 grows it, and C0A moves it and grows it substantially (`0x520`, version `22.4.6.0`). This blocks treating the public binary as a plug-in payload for a later 4700S BIOS; any later-build research needs a fresh target-specific derivation. No source binary was built or altered.

### Dec 15 — cross-checked the pAMDora exploit against its BC-250 write-up

Read the original Positive Technologies/Habr report rather than relying only on the conference talk and Somnacin source. It reports a dual-flash TOCTOU key substitution booting modified Trusted OS on a BC-250 and a later ABL0/CCP path to PSP ROM access. Its author explicitly did not have a 4700S. The ABL0 report identifies SVC `0xF2/0xF3` as read/write services restricted to `0x3*` MMIO addresses; these are distinct from ABL1 SVC4/5 SMN mapping and do not show access to the GPU wake page. This is stronger precedent for PSP-level code execution on BC-250, but still only an extrapolation for the 4700S and no evidence of GPU recovery. Updated `SOURCES.md` and `logs/pamdora-psp-boot-research-2026-11-28.md`; no payload execution or hardware access.

### Dec 15 — disassembled the public Zen 2 PSP BootROM candidate

Imported `anonpsp/bootroms/e06f2a-zen2-rom.bin` into Ghidra 12.2 as ARM LE at `0xffff0000` and exported 108 discovered functions/16,357 lines of disassembly. The SVC vector (`0xffff0008`) branches to `0xffff6bac`, whose instruction is `MOVS pc,lr`, a return stub rather than an SVC-number dispatcher. This corrects the earlier SVC4 route framing: BootROM itself does not visibly implement SVC4 mapping; any working ABL SVC4 route would require a handler installed by a later stage or another mechanism. Exact 4700S provenance of the public Zen2 ROM is not established, and the active ABL receiver remains unresolved. Added the raw artifact/hash, Ghidra project, exporter and evidence note `logs/public-zen2-psp-rom-svc-vector-audit-2026-12-15.md`. Offline analysis only; no payload execution or hardware/firmware changes.

### Dec 15 — qualified the BootROM SVC-vector result against Cortex-A5 security states

Checked ARM's Cortex-A5 TRM: Secure and Non-secure states have separate VBAR/vector bases. Therefore the public ROM candidate's high-vector `MOVS pc,lr` stub does not rule out a separate ABL SVC handler; the earlier note now explicitly says this. Its Ghidra export has 108 discovered functions and 12 CP15 transfer instructions, none accessing c12 VBAR/MVBAR, but that is only a bounded observation and does not establish the PSP's runtime state/vector base. The 4700S ABL receiver remains unlocated; no external type-0x1 bootloader is present in saved 4700S/BC firmware, and the captured TOS low-ID table does not explain ABL's working SVC #2 path. Added the ARM TRM citation to `SOURCES.md` and tightened `logs/public-zen2-psp-rom-svc-vector-audit-2026-12-15.md` / `SMU_PSP_ANALYSIS.md`. Next static target: reconcile the ABL call context against Secure/Non-secure vector setup and boot-stage handoff, without assuming the ROM stub is universal. Offline only; no hardware or firmware changed.

### Dec 15 — directly traced TOS Secure VBAR/MVBAR setup in both platforms

Searched the existing Ghidra instruction exports for CP15 c12 operations and found a direct vector-install path in both the 4700S C0A and BC-250 P5 Trusted OS bodies. Their reset path at `0x98` reaches setup at `0x140`; it disables SCTLR high vectors, loads literal zero, then writes VBAR (`MCR p15,...,c12,c0,0`). Both TOS images have an SVC vector at body offset `+8` branching to the body-resident handler at `+0x240`. Separate code writes MVBAR (`c12,c0,1`) to `0x840` (C0A instruction `0x40be`, BC P5 `0x40c6`). This confirms a later Secure TOS vector/dispatcher, independent of the public BootROM candidate's SVC return stub. It still cannot explain ABL's SVC #2/#4/#5/#0x1c calls, because the analyzed TOS dispatcher rejects the same low IDs on its visible routes. The separate ABL service context remains a live static research question. Full address/literal evidence and limits: `logs/psp-secure-vector-install-and-abl-context-2026-12-15.md`. No hardware or firmware changes.

Correction to the preceding TOS vector note: I initially transcribed the MVBAR literal as `0x8400`. Re-reading the exact little-endian words at C0A `0x40cc` and BC P5 `0x40d4` gives `0x00000840`; the correct MVBAR value is `0x840`. The VBAR value at literal `0x3b0` is independently `0`. Corrected all same-day report/log references. This address correction does not change the SVC-context conclusion.

### Dec 15 — verified the saved board-stock PSP TypeId 0x01 bytes

Read the 12-byte TypeId `0x01` payload in `recovery-dec06/board-stock.bin` at file offset `0x8e0400`: it is ASCII `dummy binary` (`64 75 6d 6d 79 20 62 69 6e 61 72 79`; SHA-256 `83d7e597ac9401d1af2423eb80150bc2fd53c347d425a6602b809417f6874bc5`). The surrounding directory payload boundary is filled with `ff`. This is a placeholder, not executable PSP firmware, and reconciles the board-stock snapshot with the distinct C03–C0A update-image inventory. BC-250 P5's same-type entry is a 46,592-byte blob. The observation supports an on-chip ROM handoff but does not identify the exact ROM stage or prove any reachable GPU wake service. Details: `logs/psp-type1-board-stock-placeholder-2026-12-15.md`. Read-only offline work only.

### Dec 15 — traced ABL0 SVC 0x2d in its APCB-loading context

Found SVC `0x2d` in all nine sampled 4700S/BC-250 ABL0 payloads. Its call occurs in the APCB load/validation path, uses `r0=0x60`, an SPI-region-like `r1`, an in/out length pointer in `r2`, and a context argument in `r3`. The older firmware group requests 8 KiB at `0x7a0000`; C0A/BC P5 requests 128 KiB at `0x7b0000`, then passes the returned data through APCB header/length/checksum validation. The public syscall table only calls it “flash memory related,” so APCB flash read is a strong contextual inference, not a fully reversed handler. C0A and BC P5 ABL0 bodies are byte-identical, and no observed argument names a GPU register or wake address. This is a separate ABL SVC context example but does not advance a direct GPU wake route. Details: `logs/abl0-svc2d-apcb-flash-read-trace-2026-12-15.md`. Static offline review only.

### Dec 15 — cross-linked APCB service to the unresolved ABL SVC receiver

The new ABL0 SVC `0x2d` trace strengthens the vector/context conclusion: C0A's APCB service error path exits rather than continuing, and the same ABL0 binary is present on BC-250 P5. Thus at least one low-ID ABL service is required to succeed outside the captured TOS dispatch table. This establishes that the TOS rejection is not the universal ABL SVC handler, but it does not establish SVC4 support or a GPU-address mapping permission. Cross-linked `logs/psp-secure-vector-install-and-abl-context-2026-12-15.md` and `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`.

### Dec 15 — corrected the related 4800S PSP SVC-dispatch analysis

Found an address-base error in the earlier type-0x1 bootloader disassembly: the PSP second-stage body is loaded at runtime `0x100`, so the SVC vector literal `0x294` points to file offset `0x194`, where an ARM exception handler exists. Rebased raw-byte tracing confirms a dispatcher at runtime `0x42d8`; SVC4's table entry branches through `0x450c`/`0x45d2`, passes the saved original `r0` argument to a helper, then updates a PSP page-table entry and returns a mapped-window address. A separate range validator is not called on this SVC4 path. This makes an SVC4-mediated mapping route a concrete lead on the related 4800S image. It does not show the 4700S has the same service, establish that GPU SMN pages pass validation, or prove a wake write can reach them. The old zero-dispatcher conclusion has been withdrawn; details and exact offsets: `logs/psp-4800s-rebased-svc-dispatch-2026-12-15.md`. Offline static analysis only; no payload execution or hardware/firmware changes.

### Dec 15 — computed the 4800S SVC4 transform for both candidate handshake aliases

Traced the SVC4 saved-argument route through the 4800S PSP bootloader and evaluated its actual address arithmetic. The helper uses table base literal `0x03220000`, derives a frame field from `(address >> 4) & 0x0fff0000`, and returns `low20(address) + (selector << 20) + 0x01000000` (32-bit arithmetic). For the observed selector `0x8300`, both `0x0100b00c`/`0x0100b034` and `0x0900b00c`/`0x0900b034` return `0x3100b00c`/`0x3100b034`; the corresponding extracted frame fields differ (`0x10` versus `0x90`). The PTE slot computes to `0x03230600`. This confirms a static mapping path for the candidate address shapes in the related 4800S image, not a live read/write or proof of a matching 4700S service. Reproduction and limits: `logs/psp-4800s-rebased-svc-dispatch-2026-12-15.md`, `scripts/calc_4800s_svc4_mapping.py`, and `disassembly/psp-bootloader-4800s/svc4-mapping-address-arithmetic.txt`. Analysis only; no service, hardware, or firmware was touched.

Correction to the immediately preceding mapping-arithmetic entry: I initially propagated the dispatcher literal `0x8300` as the SVC4 map index and reported a false fixed mapping VA of `0x3100b00c`. Tracing through helper `0x3450` shows it overwrites `r1` with a CLZ-derived slot allocated from bitmap address `0x82f8`. SVC5 unmap confirms that the returned VA encodes and frees this slot. The corrected allocator has 20 possible indices (8–27); candidate mapped VAs therefore range across slots `0x01800000`–`0x02bfffff` with the target's low 20-bit offset, and the live slot is unknown. The frame field is `0x10` for the `0x010xxxxx` spelling and `0x90` for `0x090xxxxx`. The earlier table is withdrawn; corrected script/output and full trace are in `logs/psp-4800s-rebased-svc-dispatch-2026-12-15.md` and `scripts/calc_4800s_svc4_mapping.py`. Static only; no mapping was invoked.

### Dec 15 — traced initialization of the related 4800S SVC4 mapping pool

Found the mapper initializer call at runtime `0x0cf2` targeting `0x4f1c`. On this setup path it clears 56 bytes at PTE base `0x03220000`, then initializes bitmap `0x82f8` to `0xfffffff0`. The allocator masks to `0x00ffffff`, so its initial free CLZ slots are 8–27 (20 entries); with no earlier mappings, the first mapping uses slot 8 and returns candidate window address `0x0180b00c`/`0x0180b034`. Subsequent slots depend on earlier SVC4 calls and are released by SVC5. This replaces the previous uncertainty about the allocator's initial state, but it remains an inferred 4800S setup path, not a 4700S runtime observation. Added assertions and slot enumeration to `scripts/calc_4800s_svc4_mapping.py` and the base-aware call/init disassembly to `scripts/disasm_psp_4800s_base100.py`; full offsets/caveats: `logs/psp-4800s-rebased-svc-dispatch-2026-12-15.md`. Static only; no service or hardware register was accessed.

### Dec 15 — checked 4700S ABL0's inherited SVC context

The rebased C0A ABL0 listing uses SVC IDs `0x2d`, `0x06`, `0x00`, `0x01`, `0xf3`, `0x19`, `0x0a`, `0x1c`, and `0x02`, but has no SVC4/5 caller and no visible CP15 c12/VBAR/MVBAR setup. This means the ABL0 code relies on an inherited PSP exception/service context; SVC `0x2d` is already used before the SVC1 memory/stack setup. A custom pAMDora-style payload could syntactically request SVC4 before replacing its vector, but support in the inherited 4700S receiver and address policy remain unknown. Evidence/limits: `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`; static listing only.

### Dec 15 — rechecked the attached Debian 4700S disk for an actual wake-handshake attempt

Connected to `debian` over its LAN address and verified `/dev/sdc3` was mounted at `/mnt/4700s-research-ro` with Btrfs `ro` and `rescue=nologreplay` options. Read the saved C03 combined-run JSONL, candidate-credit follow-up, status and BC startup/host-SMN crosswalk directly from that mount. The captured run includes Q3:0x1b preparation, credit and status samples, and the temporary framebuffer gate, but never samples or writes `0x0100b00c`/`0x0100b034`. The only historical host read of `0x0100b034` recorded by the crosswalk returned `0xffffffff` twice; the note explicitly says no validated address translation or target selection followed. So the BC handshake remains untried on the 4700S in the available records; the all-ones host read is not a failed handshake. The run/candidate-sample hashes and full limits are recorded in `logs/debian-4700s-disk-handshake-recheck-2026-12-15.md`. This was a file-only audit over the read-only disk: no live board access, target-register operation, firmware or boot change, BC-250 access, or Gemini-folder access.

### Follow-up — reconciled the old host read with the PMFW address windows

Cross-checking the exact board-stock 0.46.E.0 SMU and the saved local/global map shows that PMFW-local `0x0100b034` maps to global-SMN candidate `0x0900b034`; the generic Q3 helpers accept global addresses through a separate aperture. The old CPU/root-bridge read at `0x0100b034` is not shown to apply MP1's local-page translation, so its `0xffffffff` result does not test either the PMFW-local endpoint or a Q3 request for `0x0900b034`. In the board-stock PMFW body, the four direct-resolved `0x0100b034` uses only set bit 2 while performing indexed selector/data transfers; no direct access to the BC timing word or its bit-0/bit-1 handshake was found. This sharpens the address interpretation but still supplies no safe/validated way to reach the mapped global target. Detailed caveats: `logs/debian-4700s-disk-handshake-recheck-2026-12-15.md`; static map and board-body evidence in `logs/xtensa/mp1-local-to-global-smn-map-audit-2026-12-14.md` and `logs/board-046e-wake-sequence-crosscheck-2026-12-15.md`.

### Dec 15 — audited callers of the board-stock 046E bit-2 transfer path

Traced the local `0x0100b034` bit-2 helper through its only decoded direct caller: a float-driven settings updater that uses two lookup tables, cached-value comparisons and a command-9 semaphore-like transaction. An offline script checked direct `CALL8` sites and exact 32-bit pointer occurrences in the extracted 0.46.E.0 body: the updater at `0x297e0` has neither a direct caller nor an exact raw pointer occurrence, and it is not a direct queue handler. This means firmware presence and the helper's conditional execution path are established, but boot-time reachability and its hardware purpose are not. It may be a generic runtime parameter update, but calling it graphics initialization would exceed the evidence. The BC request/acknowledgement sequence remains distinct and absent from this path. Added reproducible check `scripts/audit_046e_bit2_updater_refs.py` and details/limits in `logs/xtensa/046e-bit2-updater-caller-audit-2026-12-15.md`. Static offline work only; no board or register access.

### Dec 15 — checked indirect PMFW callback dispatch for the 046E updater

Followed a remaining alternative to the no-direct-caller result. The 046E PMFW has a generic runtime callback slot: `0x29a8` stores an incoming callback pointer at a record's `+0x64`, and `0x29d0` loads and invokes that slot using `CALLX8`; a direct caller at `0x1e63` selects slot zero. Thus dynamic invocation of otherwise unreferenced functions is structurally possible, and raw pointer absence does not prove `0x297e0` is dead. No decoded call or static registration links `0x297e0` to that slot, so boot reachability and GPU meaning remain unknown. A fresh Ghidra 12.2 auto-analysis of the exact 046E body confirms the internal bit-2 helper calls and no reference to the updater; it cannot resolve the external mutable callback value. Expanded `scripts/audit_046e_bit2_updater_refs.py` and appended this distinction to `logs/xtensa/046e-bit2-updater-caller-audit-2026-12-15.md`. Offline only; no firmware or hardware was changed.

### Dec 15 — reassessed the 4700S GFX power hypothesis from actual PCB evidence

Reopened the 4700S photo essay and matched the NCP81022 marking in close-up photo 09 to the NCP81022N reported by the essay author. The archived datasheet specifies four CPU phases plus one North-Bridge phase; photo 10 shows populated ON 302045 stages and inductors. The owner's actual PCB photo labels separate `VDDCR_CORE_RUN_B` and `VDDCR_GFX_RUN_B` test points, and the historical owner note reports 0.7–0.8 V at the GFX-labelled point during a normal boot (but lacks a ground reference and boot-linked sample). This makes “no GFX-related power hardware at all” less likely than prior wording implied. It still does not map a VRM output to the GFX test point or die, establish current capacity, or show load behavior. The EletrônicaBR NCP81922 entry is now recorded as likely a transcription error, not a resolved fact. Updated `PCB_COMPARISON.md`, hypothesis G in `HYPOTHESES.md`, `SOURCES.md`, and added `logs/4700s-gfx-rail-evidence-reassessment-2026-12-15.md`. No physical measurement, injection, register access, or hardware change.

### Dec 15 — completed the pending C03 GFX PEI framebuffer-base helper trace

Inspected the standard C03 `AmdNbioGfxARIPei` startup branch and its generic indexed-register reader. The branch reads `0x6a15c` (MMHUB framebuffer offset) and `0x6a1b4` (framebuffer location TOP), but not `0x6a1b0` (location BASE); the full 6,720-byte TE body also contains no direct BASE selector/index encoding. The generic helper accepts a selector argument, so this bounds the standard caller and literal references rather than proving no dynamic or alternate-stage read exists. It identifies a possible future pre-OS diagnostic hook, but does not establish a dead GPU or the pre-Linux BASE value. Details and exact locations: `logs/c03-gfxpei-framebuffer-base-helper-trace-2026-12-15.md`. Static offline trace only; no hardware or firmware changed.

### Dec 15 — bounded the C03 GFX PEI reader's direct callers

Enumerated every direct call to the indexed read helper in the disassembly. The six setup-routine calls pass `0x378c`, `0x6a15c`, `0x6a1b4`, `0x6a140`, `0x6a144`, and (conditionally) `0xe370`; the remaining direct reference is the generic RMW wrapper forwarding its caller's selector. None of the observed direct setup callers supplies framebuffer BASE `0x6a1b0`. The module has indirect protocol/vtable calls, so the inventory does not rule out an external/dynamic route or a different firmware stage. Expanded limits in `logs/c03-gfxpei-framebuffer-base-helper-trace-2026-12-15.md`. Static inspection only.

### Dec 15 — verified the SVC4/SVC5 mapping helper in the older 4700S C03 ABL1

Extended the earlier C0A-only ABL helper trace to the extracted official C03 ABL1 body. The body is 91,104 bytes (SHA-256 `7fdb6a8d834224de2ca6854e953f8c43359987fbff3f01cf876351606b2314d4`); the runtime mapping audit derives code base `0x56100`. At `0x5c514` and `0x5c5e0`, C03 ABL1 contains generic mapped-read and mapped-write helpers: page-align the supplied address, invoke SVC4, access the returned mapping with the in-page offset, and SVC5-unmap. This is now direct evidence that even the older 4700S firmware has the mapping abstraction; it improves the PSP-stage software-route hypothesis but does not show the inherited ABL0 exception context supports SVC4 or that the GPU SMN page is permitted. Evidence/reproduction: `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`, `scripts/audit_4700s_c03_abl1_svc_map.py`. Static only; no payload execution or hardware/firmware changes.

### Dec 15 — found a four-byte pAMDora injection alignment mismatch against C03

Revisited the assumption that pAMDora's `ABL0_START=0x962d00`, `ABL0_SIZE=0x440` made its C02-named injector compatible with C03. The C03 `$PS1` ABL0 header records compressed=1, uncompressed size `0xf10`, zlib length `0x232`; the original stream starts at entry offset `0x100`, after four zero padding bytes at `0xfc`. The published Pico source starts substitution at `ABL0_START+0xfc`; its compressor emits zlib at byte 0 and pads the transfer to `0x234`. If the C03 loader consumes at the header-defined `+0x100`, this places the replacement zlib header four bytes early; local decode at `+0x100` works, and shifted data at `+0x104` fails with incorrect zlib header. Thus the published injector is not drop-in verified for C03 despite start/extent matching. Exact C02 layout is unavailable, so the precise original-target rationale is still open; a corrected payload can be modeled offline, but no build was flashed or used. Updated `EXPERIMENT_PLAN.md` and `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`.

### Dec 15 — added a reproducible check for pAMDora/C03 payload placement

Created `scripts/audit_pamdora_c03_abl0_placement.py` to read the pinned injector constants and exact archived C03 `$PS1` ABL0 header, then simulate placing a zlib stream at the injector's `+0xfc` point. Output confirms C03's declared `0x232`-byte stream decodes from `+0x100` to `0xf10` bytes, while a stream beginning at `+0xfc` leaves the loader's `+0x100` start four bytes into zlib and fails. This corrects the earlier address/extent-only compatibility assessment. Updated README, experiment plan and final report to keep the route's limits visible. Analysis artifact only; no payload was built or flashed.

### Dec 15 — cross-checked pAMDora ABL0 layout across all archived 4700S releases

Extended the C03 placement check to C03/C06/C07/C08/C09/C0A with `scripts/audit_4700s_abl0_ps1_layout.py`. All six `$PS1` entries place zlib at relative `+0x100`; C03–C08 have an identical decompressed `0xf10`-byte ABL0 body, and C09/C0A use `0x1f10`-byte bodies. Combined with the injector's `+0xfc` start, `0xf10` compressor target, and hard-coded C03 base/extent, the stock C02-named payload is not demonstrated as drop-in compatible with any of the archived C03–C0A packages. The true C02 target remains unavailable, so its original reason for using +0xfc is not established. Updated the ABL0 reachability log, README, experiment plan and final report. Static files only; no payload execution or hardware/firmware changes.

### Dec 15 — checked whether pAMDora's +0xfc write lands in authenticated C03 header bytes

Followed up the four-byte placement issue by reading the local PSPTool `HeaderFile` implementation and raw C03 `$PS1` header. C03 is signed (`0x30=1`, signature type `0x34=0`); PSPTool models signed input as the complete 0x100-byte header plus either decompressed or stored body, so the injector's `+0xfc..+0xff` replacement changes bytes within that modeled signed input. The older AMD-SP-Loader parser classifies `0xa4..0xff` as unknown, and C03 has zeros at `+0xfc..+0xff`; exact meaning is unresolved. This adds an authentication-integrity obstacle to the already confirmed zlib offset mismatch, but does not prove live PSP rejection because the target's authentication behavior under the SPI-read injection is untested. Extended and reran `scripts/audit_pamdora_c03_abl0_placement.py`; details in `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`. Offline only; no payload execution or hardware/firmware changes.

### Dec 15 — cryptographically verified C03 ABL0 tamper at the pAMDora injection point

Used the isolated research virtualenv to install the local PSPTool checkout and dependencies; no system packages changed. PSPTool on the complete official C03 ROM (`originals/4700s-c03.zip`, SHA-256 `a64569287b437b798700c3d53376d0749e655dd6b4c12952c0fa9ec206b7a923`) reports ABL0 `verified(C551), sha256_ok`. A reproducible offline script then flips only byte `0x962dfc` in a temporary copy; PSPTool reports `veri-failed(C551), sha256_ok`. This verifies the +0xfc byte is signature-covered in this official image, while the independent body hash stays valid. It is not evidence about PSP response to pAMDora's key-substitution transaction or whether the user's physical board runs this exact image. Added `scripts/verify_c03_abl0_header_tamper.py` and expanded the pAMDora log, README, experiment plan and final report. No hardware or firmware was touched.

### Dec 15 — separated the C03 signature failure from the BC dual-key exploit

Re-read the pinned Somnacin injector implementation: `main.c` arms a flash-address response replacement and `spihack.c` streams the C02 ABL0 payload bytes through its PIO injector. A targeted search of that injector and C02 ABL0 payload found no public-key/BL_PUBLIC_KEY/signature substitution implementation. The BC-250 dual-flash key-substitution report is a separate technique; whether it transfers to 4700S C03 or composes with Somnacin is unproven. So the verified C03 signature failure rules out a straightforward stock-signature read substitution, but it does not rule out a different trust-chain exploit. Added this distinction to `logs/pamdora-abl0-svc4-reachability-2026-12-15.md`; source commit `6b3ff856d10c6bd68ab67d71b61b88d45802b161`. Source inspection only.
### Dec 15 — independently rechecked the saved Debian handshake evidence

Recomputed SHA-256 for the five archived Debian capture/crosswalk files named in `logs/debian-4700s-disk-handshake-recheck-2026-12-15.md`; all matched the recorded hashes. Searched the captured run JSONL/TSV/text files themselves (excluding explanatory prose) for `0x0100b00c`, `0x0100b034`, global candidate `0x0900b034`, and magic value `0x75767570`: none occur in the run captures. The crosswalk separately records an older external host read of `0x0100b034` returning `0xffffffff` twice, which is not a request/acknowledgement attempt. So the preserved evidence still says the BC handshake was not issued on the 4700S. This is a checksum/content recheck of the existing read-only export, not a new experiment or a fresh remote login; the last documented remote read-only connection used Tailscale SSH proxying and found no evidence newer than Dec 11. Exact output: `logs/debian-handshake-evidence-recheck-2026-12-15.md`. No BC access, live board operation, register write, flash, or reboot.


### Dec 15 — located the SVC4 timing window in the pAMDora payload

Static trace of the pinned pAMDora source shows `init` calls the inherited SVC1 service, then `main` replaces the PSP SVC vector and invokes SVC `0xff`; the replacement handler is only `mov pc, r10`. Therefore an SVC4 probe added to the later C payload would not reach the stock map service unless the handler were chained. Any future harmless SVC4 service check must occur before vector replacement (or preserve/chain the old handler). The 4700S ABL1's existing SVC4/5 helpers make the service a plausible lead, but there is no evidence ABL0 accepts it and no proof of GPU-page permissions. Added `logs/pamdora-svc4-window-ordering-2026-12-15.md`. Source/disassembly analysis only; no payload built/run, no firmware, hardware, BC, or boot state changed.

### Dec 15 — checked SVC-context continuity across ABL0→ABL1

Traced C0A ABL0's SVC2 directory-load return at `0x54364` through its direct `BLX r5` into ABL1 entry `0x5d7b4`. The ABL0-to-ABL1 code contains no visible exception return, mode switch, or vector reinitialization. The complete rebased ABL0 and Thumb-seeded ABL1 instruction exports contain no decoded MCR/MRC/MSR/CPSID/CPSIE or VBAR/MVBAR instructions; ABL1 later calls its SVC4/5 mapping helper. This makes an inherited/shared SVC service context plausible for an ABL0 pre-vector-takeover call, but SVC2's hidden receiver could alter context and is not in the extracted ABL bodies. No proof ABL0 accepts SVC4, and no GFX target is cleared for access. Added `logs/abl-svc-context-across-abl0-abl1-2026-12-15.md`. Static-only; no payload or hardware operation.

C03 cross-check added: this is not just a later-C0A pattern. In the byte-identical C03/C06/C07/C08 4700S and BC P2/P3 ABL0 body, SVC2 at `0x54224` returns and a direct `BLX r5` at `0x54236` enters ABL1 at `0x5c69c`. The older C03 ABL1 binary also contains the same SVC4/5 mapping helper, now reproduced with `.venv-research/bin/python scripts/audit_4700s_c03_abl1_svc_map.py`. This makes early ABL0 service availability more plausible across firmware generations, but leaves the hidden SVC2 context-switch possibility unresolved. Details appended to `logs/abl-svc-context-across-abl0-abl1-2026-12-15.md`.

### Dec 15 — audited the Debian `c03-gfx-mode-request.bin` image

Copied from the Debian research SSD read-only and verified SHA-256 `77ee050ec5d9c2edda2348b5446e31d973faa5ada26119aef9cf645e945fcfae`. UEFIExtract NE alpha 76 parsed it and the Dec 11 readback as 16 MiB UEFI images with the same 243 FFS file records (same file structure/offsets/sizes/names after excluding CRCs). The 3,588 byte differences are entirely in the first 128 KiB NVAR store: the request image has erased dynamic NVRAM records where the readback has saved variables. APCB bytes, including the Dec 11 APCB state, are identical between them. So the unexplained image label does not indicate new GPU startup code; source intent and whether this image was ever programmed remain unknown. Evidence: `logs/debian-c03-gfx-mode-request-image-audit-2026-12-15.md`. Offline parsing/comparison only; no firmware or hardware was changed.

### Dec 15 — found the saved post-boot guard result for the graphics-mode experiment

Corrected the Btrfs path after inspecting the read-only SSD layout: user files are at the mount top level and Fedora root is under its `root/` subvolume. The armed experiment's `postboot.log` (Dec 13 20:07) reports PCI endpoint `1002:13fe`, Cyan Skillfish [BC-250], with amdgpu bound. Its probe expected 4700S ID `1002:13fd` and exited `STOP=unexpected_identity` before opening BAR5 or reading GPU registers. The service/probe code confirms subsequent actions were guarded, read-only BAR5 reads. This is a captured boot on a BC-250-identified endpoint, not evidence that the physical 4700S booted or initialized its GPU. Historical adjacent logs say the Dec 11 candidate was written and read back; those are prior records, not changes made in this turn. Exact evidence and limitations: `logs/debian-dec13-gfxmode-postboot-guard-audit-2026-12-15.md`. The SSD remained mounted read-only; no hardware or firmware modified.

### Dec 15 — cross-checked the Dec 11 gate capture against the missing handshake

Read the saved `combined-c03-gate-run.jsonl` and adjacent C03/BC reference captures on the read-only Debian SSD. The actual recorded sequence was mailbox Q0 message `0x2`, Q3 message `0x1b` (four prep-register changes), a temporary `0x387c` control value of `3`, then four all-ones GFX/status reads and restoration. The later credit candidates at BAR5 `0x9dcc/0x9dd4/0x9dd8` were read only and all returned `0xffffffff`; BC-250 reference values were read from a separate 13fe capture. No saved record shows the BC credit writes or the `0x0100b00c/0x0100b034` handshake. This narrows the claim: Dec 11 tested C03 prep plus aperture control, but did not test the BC wake sequence. It still cannot say whether an unlogged attempt occurred. Added evidence to `logs/debian-dec13-gfxmode-postboot-guard-audit-2026-12-15.md`; all remote reads remained on the RO mount.

### Dec 15 — decoded the 4800S SVC4 page-entry format

Followed the corrected-base 4800S SVC4 mapper through its PTE update helper. The requested SMN address contributes a 1 MiB frame number (`address[31:20]`) to a packed 16-bit slot entry; the mapper returns a PSP virtual pointer preserving the low 20-bit offset, then executes DSB/ISB. For candidate `0x0900b00c/0x0900b034`, the mapped frame is `0x090`; local aliases `0x0100b00c/0x0100b034` instead select frame `0x010`. With slot 8 the expected virtual offsets are `0x0180b00c/0x0180b034`, but live slot state is unknown. This adds a precise mapping-format result to the 4800S lead; it does not prove that 4700S has the same PSP ROM service or that the target interconnect responds. Static only; no service or hardware access. Details: `logs/psp-4800s-svc4-pte-encoding-review-2026-12-15.md`.

### Dec 15 — compared SVC4 address policy in public Cezanne PSP generations

Disassembled SVC4 table routes in two public Cezanne TypeId 0x73 Stage 2 binaries. The older 0.11.0.68 route goes directly to its slot mapper, with no range-validator call in that path. The newer 0.11.11.75 route aligns to 1 MiB, checks overflow and rejects three explicit windows; its validator allows the candidate `0x09000000–0x090fffff` global-SMN frame. This shows SVC4 map policy changed by PSP generation and that one newer related implementation does not exclude the 0x090 frame. It still cannot identify the 4700S receiver or establish physical target response. Reproduction: `scripts/audit_czn_svc4_policy.py`; disassembly and interpretation: `logs/czn-svc4-map-policy-cross-generation-2026-12-15.md`. Static only.
### Dec 15 — inspected the signed DEBUG_UNLOCK payloads (offline)

Split the official 4700S C03 and public BC-250 P5 TypeId `0x13` `$PS1` entries into signed wrapper metadata and ARM32 bodies. Both contain a real executable secure-debug negotiation workflow, including calls/log paths for retrieving unlock info, negotiation, secure unlock, success, and re-lock failure handling. Their versions, sizes, body hashes and signatures differ; common strings do not imply interchangeable behavior. Importantly, the module's presence does not establish automatic invocation, successful retail unlocking, or a method to inject the BC GPU wake sequence. Exact hashes, reproduction inputs and limits: `logs/debug-unlock-payload-review-2026-12-15.md`. Read-only/offline; neither payload was executed and no hardware/firmware was touched.

### Dec 15 — compared 4700S and BC-250 signed debug-unlock control flow

Extended the C03/BC P5 extraction to C06–C09 and C0A, hashing each `$PS1` body. Capstone Thumb disassembly shows the same broad SVC-driven secure-debug negotiation and cleanup pattern across C03, C06–C09, C0A and BC P5. The C0A and BC P5 bodies are both 8000 bytes and differ at 415 byte positions overall; in the inspected 186-byte main flow slice only the relative branch byte differs, and its C0A/BC targets both disassemble as return-false stubs. So these are closely related signed protocol implementations, not interchangeable images or a discovered retail bypass. No credential, automatic invocation, GPU wake call, or live test was established. Added reproducible disassembler `scripts/disasm_debug_unlock_flow.py`, output `disassembly/debug-unlock/svc-control-flow.txt`, body manifest `logs/debug-unlock-body-manifest.json`, and details in `logs/debug-unlock-payload-review-2026-12-15.md`. Read-only/offline; no flash or hardware operation.

### Dec 15 — cross-checked the secure-unlock interpretation against AMD release notes

Checked AMD's public Cezanne PSP release notes: AMD labels TypeId 0x13 as a production-signed “PSP secure unlock” payload and documents fixes for `SVC_SET_DEBUG_UNLOCK_INFO`, debug-unlock syscall memory corruption, and trusted-OS secure-debug policy. This independently supports interpreting the family as a privileged negotiated debug framework, not a plain graphics-enable field. It does not map our 4700S SVC numbers or establish that a token/credential is present. Added source provenance and cross-generation caveat in `SOURCES.md`. Source: https://github.com/amd/firmware_binaries/blob/main/cezanne/PSP/PSP_ReleaseNotes.txt .

### Dec 15 — checked complete 4700S/BC PSP directories for debug authorization entries

Re-parsed the full 4700S C03 updater ROM and BC-250 P5 ROM with PSPTool, enumerating all visible entries in every parsed PSP directory. Both include TypeId 0x09 secure-debug public-key material and a separately signed TypeId 0x13 DEBUG_UNLOCK program, but neither visible directory includes TypeId 0x22 TOKEN_UNLOCK or TypeId 0x21 WRAPPED_IKEK. The 4700S and BC TypeId 0x09 key entries have different hashes and PSPTool exports them as distinct RSA public keys; PSPTool's `no_key` status is a tool key-lookup result, not absence of the entries. I also preserved AMD's public Cezanne TypeId 0x09/0x13 references and its TypeId 0x22 4096-byte all-FF empty-token placeholder. That placeholder is not a credential and is not transplantable evidence. This narrows the secure-debug avenue: shared protocol code does not supply unlock authorization or a route to inject GPU wake writes. It does not prove that no service/manufacturing credential exists, nor does it establish GPU silicon state. Details and exact source artifacts: `logs/debug-unlock-directory-and-czn-reference-2026-12-15.md`; source links and hashes: `SOURCES.md` and `logs/SHA256SUMS`. All work was offline/read-only; no hardware, firmware or BIOS was modified.

**Correction and new static lead (Dec 15):** The coreboot PSP guide says TypeId 0x22 is only for optional time-bound Token Unlock, while TypeId 0x09 authenticates a message payload from an AMD server; TypeId 0x21 is a wrapped firmware-decryption key and unrelated to debug authorization. Therefore absence of 0x22 does **not** show all SDU is unavailable, and absence of 0x21 is not relevant. I withdraw the earlier implication that these absences themselves weaken every secure-debug path. Further disassembly of C0A/BC P5 TypeId 0x13 shows SVC 0x04/0x05 SMN map/unmap use, a direct bit-31 write to SMN `0x03010058`, and a separate bounded loop over runtime-provided register-page entries. This establishes that the SDU program contains some gated SMN operations, making it a real static avenue to trace further. It still does not establish that the authorized entries include the BC GPU handshake targets, that a valid server authorization can be obtained, or that the GPU wakes. See `logs/debug-unlock-directory-and-czn-reference-2026-12-15.md` and reproducible disassembly `scripts/audit_debug_unlock_smn_paths.py` → `disassembly/debug-unlock/smn-map-calls.txt`. No firmware or hardware was accessed or changed.

Exported both TypeId 0x09 entries with PSPTool `-k` and SHA-256 hashed the resulting RSA SubjectPublicKeyInfo DER. C03 and BC public-key fingerprints are respectively `7bfae2683cc243710c3300480addf1e0a77560d7db7f6b839636d6a834f45d62` and `892048fb8080de8e4adfdc9453548dad83f58f6f11ff8558ebd573b230b446f3`. This independently verifies that the target entries encode distinct public keys; it does not identify a usable signer or establish an accepted debug session. Reproduction: `logs/debug-unlock-key-export-check-2026-12-15.md`.

### Dec 15 — bounded the DEBUG_UNLOCK SMN write targets

Re-read the C0A TypeId 0x13 ARM/Thumb body rather than treating its SVC4 loop as generic GPU-register access. The loop at body offsets 0x1460–0x14bc takes 16-bit values from runtime pointer 0x55f90, forms SVC4 addresses as `0x09000808 | (entry << 12)`, then calls the module's body address 0x20. The ARM stub at 0x20 is a two-dword store (`stm r0!, {r1,r2}`), followed by SVC5 unmap. Therefore the in-page offsets written are fixed at 0x808 and 0x80c; this loop does not issue the BC handshake's 0x00c/0x034 offsets. The runtime list and actual write values remain unresolved. Also separated SVC4/5 SMN mapping from the distinct SVC F2/F3 MMIO services cited in pAMDora documentation. This narrows the DEBUG_UNLOCK lead but does not disprove other PSP SVC routes. Added `logs/debug-unlock-smn-write-semantics-2026-12-15.md`. Static offline analysis only; no payload execution, firmware modification, register access, or BC-250 interaction.

### Dec 15 — proved the DEBUG_UNLOCK page list is runtime-external

Used two internal Thumb function pointers in each signed C0A/BC P5 TypeId 0x13 body to independently infer relocation base `0x53600`. The SMN loop's table pointer resolves to body-relative `0x2990` (C0A) / `0x2986` (BC P5), past the `0x1f40`-byte signed bodies. Thus the page list is not embedded in DEBUG_UNLOCK; it lives in an external runtime address region whose producer and contents remain unresolved. Added reproducible hash-checked script `scripts/audit_debug_unlock_runtime_table.py` and expanded `logs/debug-unlock-smn-write-semantics-2026-12-15.md`. This explains why firmware-only constant scans cannot reveal the selected pages, while keeping the observed pair-write offsets (`0x808/0x80c`) distinct from the BC wake handshake (`0x00c/0x034`). Static offline analysis only.

### Dec 15 — retried read-only Debian reference access

Tailscale now pings the Debian reference (<TAILSCALE_IP>) successfully in 1 ms and lists it active/direct, but ordinary SSH still times out on port 22; the `tailscale ssh` wrapper rejects the host because no ED25519 host key is advertised. No remote command ran, so no remote notes were read or changed. The 4700S Tailscale peer (<TAILSCALE_IP>) is offline; the BC-250 was not contacted. Recorded exact result in `logs/debian-reference-recheck-2026-12-15.md`; continue using the preserved local Debian export until SSH is available. This is not evidence that no newer remote data exists.

### Dec 15 — cross-checked the secure-debug SMN writer against public Cezanne

Extracted AMD's public Cezanne TypeId 0x13 signed body and disassembled its separate secure-debug SMN loop. CZN maps frame 0x09000000 with SVC4, selects runtime 4 KiB subpages from a bounded table, and calls the same ARM two-dword store at body address 0x20. The address base is again 0x09000808, so writes land at offsets 0x808/0x80c rather than the BC wake offsets 0x00c/0x034. This cross-generation repetition supports interpreting the routine as generic secure-debug register programming, not a BC-specific GPU wake sequence. CZN's table data/runtime base remain unresolved. Added a hash-checked decoder and comparison log: `scripts/audit_czn_debug_unlock_smn_loop.py`, `disassembly/debug-unlock/czn-smn-loop.txt`, and `logs/czn-debug-unlock-smn-write-comparison-2026-12-15.md`. Static offline only.


### Dec 15 — DEBUG_UNLOCK page whitelist blocks the candidate GFX page on 4700S/BC

Hash-checked and disassembled the TypeId 0x13 paired-write path and its second page/permission helper in 4700S C03, the byte-identical C06–C09 payload family, C0A, and BC P5. The helper's accepted page cases are 0x0c, 0x0f, 0x10, and 0x22; page 0x0b follows a default-false return before SVC4. Since the BC wake candidates are on global SMN page 0x0900b000, this specific DEBUG_UNLOCK writer cannot reach them on any archived 4700S version or BC P5. Its fixed write offsets are independently 0x808/0x80c, not 0x00c/0x034. A related 4800S DEBUG_UNLOCK body does admit page 0x0b, gated by permission bit 0, but uses the same fixed 0x808/0x80c pair and is not portable evidence for 4700S. This closes the traced secure-debug paired-writer route to the wake page, not every possible PSP/SVC route and not the physical-GPU question. Added reproducible `scripts/audit_debug_unlock_page_gate.py`, extraction manifest `logs/4700s-debug-unlock-validator-manifest.json`, and output `disassembly/debug-unlock/page-gate-audit.txt`; analysis/limits: `logs/debug-unlock-gfx-page-gate-2026-12-15.md`. Offline disassembly only; no payload execution, register access, flashing, or BC-250 interaction.

### Dec 15 — Debian reference retry

Tailscale confirms Debian is online and responds to ping, but TCP port 22 times out again; `nc` is not installed. No SSH command ran and no remote notes were read or changed. Continue with the local SSD export unless SSH becomes available.

## 2026-12-15 — Fresh live BC-250 read-only snapshot

Verified this session is on the BC-250 (`AMD BC-250`, PCI GPU `1002:13fe` at `0000:01:00.0`) and captured the current boot's amdgpu initialization evidence. Linux identifies Cyan Skillfish, reports SMU 88.6.0 initialized, 24 active CUs, GFX/compute/SDMA rings, 512 MiB VRAM aperture, and 14,750 MiB GTT. This is a fresh reference snapshot only; it does not change the 4700S assessment. Details and limits are in `logs/live-bc250-snapshot-2026-12-15.md`. Read-only only.

Follow-up in the same read-only session: `vulkaninfo --summary` sees the BC-250 as `AMD BC-250 (RADV GFX1013)` on Mesa RADV 26.3.1. Vulkan reports a queue with compute capability and no presentation support, so headless Vulkan compute is exposed at the device-query level. Reported heaps are 4.97 GiB non-device-local and 9.94 GiB device-local, with lower dynamic budgets at query time; these figures are Vulkan allocation views, not installed-memory measurements. No compute workload was run. See the live snapshot log.

## 2026-12-15 — External pAMDora wording cross-check

Rechecked the live public 4700S journal against the archived official 39C3 transcript. The journal currently describes pAMDora as having achieved EL3 code execution on the 4700S PSP, but the speaker's transcript says the demonstrated secure-OS replacement gave EL1 code execution and explicitly says EL3 was not used. The official event page's broad abstract can be read as suggesting EL3, but the detailed transcript at 14:17–14:46 resolves the level. This does not change the GPU assessment: PSP exploit/EL1 execution does not constitute GPU wake or CU recovery. Details and sources: `logs/pamdora-talk-execution-level-and-gpu-relevance-2026-12-15.md`.

### Dec 15 — classified the 7,999-byte archived NVRAM delta

Reparsed saved `NOW1.ROM` and the four-byte APCB candidate `AFTER.ROM` with UEFIExtract, then compared entries marked `Full` and `Valid` by variable name/GUID. The AMI `Setup` variable body is identical. The meaningful active difference is `Boot0004`: NOW points to the ADATA recovery USB, while AFTER/read1 points to Fedora; six additional valid records are EFI Shell command history. So the 7,999-byte raw delta is variable-store record/history/free-space churn, not 7,999 BIOS-code changes or a GPU configuration patch. The archived AFU photo still has no independent post-write chip readback, so current flash contents remain unknown. Reproduction script and limits: `scripts/audit_recovery_nvar_delta.py`, `logs/recovery-nvar-delta-2026-12-15.md`. Offline image parsing only; no board, BC, flash, or register access.

### Dec 15 — cross-checked the newer Debian postboot GFX probe capture
Reached Debian over its Tailscale TCP proxy and inspected its separately mounted research SSD read-only (`/dev/sdc3`, Btrfs `ro,rescue=nologreplay`). The Dec 13 one-shot probe log identifies the active device as BC-250 `1002:13fe`, then exits at `STOP=unexpected_identity:1002:13fe:class_030000`. Code inspection confirms the exact `1002:13fd` identity guard occurs before BAR5 is opened or MMIO mapped; the empty `captured` marker is touched by the unit after the failed probe and is not register data. Thus this newest remote artifact documents the guard protecting the BC-250; it says nothing about 4700S GPU response. No BC register was accessed during this audit. Evidence, hashes, and correction to prior SSH-path notes: `logs/debian-gfxmode-postboot-crosscheck-2026-12-15.md`.

### Dec 15 — traced public Zen 2 PSP ROM branch handoff state

Followed the candidate ROM's indirect branch helper (`0xffff24b8`) and all four direct callers after the earlier vector audit. The helper masks asynchronous abort/IRQ/FIQ, preserves the current processor mode, clears SCTLR.V, executes barriers, then branches to its supplied target; it does not write VBAR/MVBAR. ARM documentation clarifies that SCTLR.V=0 selects normal exception vectors based at VBAR, not automatically address zero. Therefore the candidate ROM's high-vector SVC return stub does not identify which vector receives later ABL SVC calls; the active VBAR value/security bank remain unresolved, and the ROM is not authenticated as the exact 4700S stepping. This narrows the ROM/ABL service-context question but does not establish an SVC4 GPU route or change the recovery verdict. Static offline analysis only. Details: `logs/psp-rom-candidate-handoff-vector-state-2026-12-15.md`.

### Dec 15 — acquired and compared the repository's second public PSP ROM sample

Downloaded the 64 KiB Zen-labeled `125bef-zen-rom.bin` from the same pinned `anonpsp/bootroms` commit as the previously analyzed Zen 2 candidate; recorded its SHA-256 and source. Capstone decoding shows both candidates' SVC vector targets are one-instruction `MOVS pc,lr` stubs, not visible SVC4 dispatchers. A coarse aligned-word ARM/CP15 sweep found no c12/VBAR/MVBAR candidates in either file; it is bounded raw-image evidence, not a full disassembly and neither ROM is authenticated to the 4700S stepping. Ghidra was unavailable for this new image because Java is absent, so the isolated existing Capstone environment was used. Reproducer/output: `scripts/audit_public_psp_rom_vectors.py`, `disassembly/public-psp-bootroms/vector-comparison.txt`; interpretation and limits: `logs/public-psp-rom-candidate-comparison-2026-12-15.md`. Static/offline only.

Follow-up: fetched and verified an isolated Temurin JDK 25.0.5.1 archive against Adoptium's release checksum, then completed Ghidra 12.2 headless analysis of the Zen ROM. The full 87-function export confirms the vector stub and exposes the same generic handoff pattern previously decoded in the Zen 2 ROM: preserve current mode, mask A/I/F, clear SCTLR.V (thereby selecting VBAR-based normal vectors), barrier, indirect branch; no VBAR write in the analyzed helper. This confirms a cross-generation pattern, but still does not identify the active 4700S SVC4 receiver. Ghidra project and listing are preserved under `tools/ghidra-projects/psp-rom-125bef/` and `disassembly/public-psp-bootroms/125bef-ghidra-functions.txt`. Tool setup/hash and interpretation: `SOURCES.md` and `logs/public-psp-rom-candidate-comparison-2026-12-15.md`.

### Dec 15 — read the last action in the saved 4700S Codex session

Rechecked the live attached research SSD through Tailscale SSH and confirmed `/dev/sdc3` is still Btrfs read-only with `rescue=nologreplay`; the remote project has no artifact newer than Dec 11 21:35 EET. Parsed the tail of its newest Codex JSONL: after saying the Dec 11 GFX-mode candidate had been written and independently read back byte-for-byte, the agent announced a restart. No same-board post-restart result is saved. Also confirmed the archived generic `c03-gfx-mode-request.bin` (hash `77ee050e…`) is not the exact board image flashed on Dec 11 (hash `46156c30…`); both carry related APCB requests but different base/NVRAM data. This supports a temporal link between the experiment and subsequent reported boot trouble, not causation or current SPI state. No remote writes, board access, firmware changes, or Gemini-folder access. See `logs/debian-ssd-and-codex-currentness-2026-12-15.md`.

### Dec 15 — revalidated the Dec 11 APCB boot-path risk

Re-ran the offline APCB reconstruction against the preserved candidate and full-chip readback; both still match the exact reconstructed 11-byte image hash. The inserted selector `0x016A=1` leads ABL1 to phase-1 boot mode 6 and, on the applicable status path, an early ChangeGfxMode service call. Static ABL1 analysis shows a nonzero service result enters the known error handler and terminal loop across all examined builds. This is now a concrete possible pre-OS hang mechanism for the Dec 11 experiment, not evidence that the call ran or caused the owner’s current no-POST. Same-board post-write trace and current SPI contents remain missing. Full cross-check and limitations: `logs/dec11-apcb-mode6-boot-risk-crosscheck-2026-12-15.md`.

### Dec 15 — clarified the AFU `/D` screenshot against AMI command semantics

Rechecked the supplied EFI-shell photos and the AFU guide: `AfuEfix64.efi BEFORE.ROM /D` is a verification test of that input file without flashing; `/O` is the option that saves the current ROM to a file. The screen's FFS/layout/size/ROM-ID/verification output is therefore not a BIOS dump and does not prove that `BEFORE.ROM` byte-matches the archived `read1.bin`. The recovery notes say the USB copy came from `read1.bin`, but the physical file was not independently hashed. The later `/P /B /N /R /K` command is the actual programming run, and its displayed block-level verify remains evidence of AFU's internal write/verify only. Corrected the screenshot audit; recovery conclusion remains that current chip contents and post-flash POST are unknown. Evidence: `logs/uefi-shell-flash-screenshot-audit-2026-12-14.md`, AMI Aptio 5 AFU guide in `logs/afu-flash-option-meaning-2026-12-14.md`. No hardware or firmware was accessed or changed.

### Dec 15 — reviewed public RP Pico PSP ROM-dump interposer source

Archived `ProjectSomnacin/SomnacinDumper` at commit `6b3ff856d10c6bd68ab67d71b61b88d45802b161` and traced its source without building it. It is a Pico 2/RP2350 PIO SPI response interposer/reset design plus an ABL0 C02 payload that uses CCP pass-through to stage code and dump PSP ROM; the checked-in payload contains no GPU/SMU wake sequence. Its default ABL0 injection begins at flash `0x962dfc` (`0x962d00+0xfc`). The existing independent C03 check shows the compressed ABL0 body begins at `+0x100`, and changing the earlier byte breaks the offline PSP signature check. Therefore the source is not drop-in for this board's C0A firmware; exact layout and exploit trigger would need re-derivation. This is a practical RP2350 reference for a future *read-interposer/reset* recovery setup, not evidence for GPU recovery and not a clip-style flash programmer. Review: `logs/somnacin-dumper-review-2026-12-15.md`; source and hashes: `SOURCES.md`, `logs/SHA256SUMS`. No build, execution, board contact, firmware change, or Gemini-folder access.

### Dec 15 — checked whether Navi31 Wake and Break applies to 4700S

Reviewed the pinned public Wake and Break source and built a static scanner for its four firmware-specific Navi31 profiles. The exact bootloader preimages and cache/site/cave anchors have zero matches in the archived 4700S C0A full image, C0A TOS entry/body, and BC-250 P5 TOS body. Conclusion: the released exploit profiles are not drop-in for these artifacts; this bounded match test does not rule out a new 4700S-targeted PSP exploit. Reproducible script, raw output, source pin, hashes and limits are in `scripts/audit_wakebreak_c0a_profile_matches.py`, `logs/wake-and-break-profile-scan.txt`, and `logs/wake-and-break-portability-2026-12-15.md`. Offline only; no hardware, firmware, BC-250 or Gemini directory was touched.

Follow-up source trace: Wake and Break's bootstrap requires `Device["AMD"]` through tinygrad, PSP `LOAD_ASD`/`LOAD_TA`/`INVOKE_CMD`, a live SMU, and post-reset sOS version `0x00310036`; the README requires an addressable AMD card on PCIe or its USB bridge. This cannot bootstrap a GPU that is absent from PCI enumeration. It remains a Navi31 runtime firmware-signature-bypass reference only, with no demonstrated 4700S entry path. Exact source-level prerequisites and limits added to `logs/wake-and-break-portability-2026-12-15.md`; source itself was not executed.

### Dec 15 — rechecked AMD's live 4700S BIOS catalog

AMD's current 4700S support page still lists only C0A as the BIOS, dated 2022-05-20; its Previous Versions page lists chipset drivers, not older BIOS builds. The official C0A URL is present, but a fresh direct transfer stalled/reset, so no package was reacquired and no hash comparison was made. This finds no newer official firmware lead; it does not rule out unpublished engineering builds. Record: `logs/amd-4700s-support-current-2026-12-15.md`. No existing firmware or hardware was modified.

### Dec 15 — ruled out SMU_FW2 as the missing dispatcher in archived firmware

Audited all 19 extracted type-0x12 `$PS1` wrappers across the sampled 4700S and BC-250 BIOSes. Every body hash matches the digest embedded in its wrapper. The six unique 0x40000-byte bodies contain only duplicated version words, zeros, and the terminal `0x11223344` marker; all 4700S bodies have exactly 8 nonzero bytes. Therefore these packaged `SMU_OFF_CHIP_FW_2` entries cannot hold the missing message dispatcher or GFX wake sequence, contrary to a tentative placement in the community journal. This does not locate the dispatcher or exclude on-chip ROM/engineering firmware. Reproducer and raw table: `scripts/audit_smu_fw2_payloads.py`, `logs/smu-fw2-payload-audit.tsv`; method and caveats: `logs/smu-fw2-empty-body-crosscheck-2026-12-15.md`. Static offline only.

### 2026-12-15 — board-stock 046E Q3:0x22 static cross-check
- Confirmed from the saved queue table that board-stock 4700S SMU 0.46.E.0 has a valid Q3 message `0x22` entry at handler `0x1ba50`.
- Compared its disassembly with C03 and BC-250 BIOS3: 046E and C03 share the same invalid-selector error-path sequence at `0x1ba62` through return `0x1ba6a`; BC BIOS3's analogous path is at `0x1ba6e` through `0x1ba76`, with different selector checks and routine layout.
- This confirms only that a hook-shaped path exists statically in the board-stock firmware. Runtime write/execution, safe SRAM placement, and GPU wake remain unproven. No hardware commands or writes were performed.
- Detailed record: `logs/xtensa/board-stock-046e-q3-22-static-crosscheck-2026-12-15.md`.

### 2026-12-15 — board-original 046E Q2 overflow arithmetic
- Extended the Q2:0x23 static port check from C03 to the actual archived board-original 0.46.E.0 SMU: its bound, group-0 base, ring base, and independently traced transfer-table slot produce the same index 243 and candidate target `0x19400`.
- The counter-area arithmetic also aligns statically: 30 records per subqueue and 16 bytes each place the fourth-subqueue 31st append at offset `0x780`; a subsequent group-0 append using counter low byte 243 resolves to `0x19400`.
- Added `scripts/simulate_046e_q2_overflow_geometry.py` and its saved output. This is a pure offline model and does not prove runtime state, exploitability, SMU execution, or GPU recovery. No hardware/mailbox access or writes.
- Detail: `logs/xtensa/board-stock-046e-q2-overflow-static-geometry-2026-12-15.md`.

### 2026-12-15 — corrected and extended Q2 transfer-engine path comparison
- Audited Q2:0x0A/subcommand 0x23 in board-stock 4700S 0.46.E, C03, BC BIOS3 0.58.6, and BC P5 0.58.7.1 using archived bodies and Ghidra.
- Correction: BC BIOS3 0.58.6 also routes through return-3/no-op callbacks; do not describe that route as a working DMA implementation.
- BC P5 0.58.7.1 has a different path that builds/copies request records into an internal buffer. The actual DRAM-to-SMU hardware transfer and runtime meaning remain unproven. This is a transfer-path difference, not a GPU-wake finding.
- Wrote detailed cross-check and retained forced-disassembly/decompilation artifacts in `logs/xtensa/q2-transfer-subcommand-static-crosscheck-2026-12-15.md` and nearby `bcp5-q2-dma-*` logs.
- Fully offline. No BC mailbox/register access, flash, firmware write, reboot, or Gemini directory access.

### 2026-12-15 — identified the BC P5 subcommand 0x23 data path
- Followed the BC P5 Q2:0x0A/subcommand 0x23 case through its request builder, key-table allocator, and data-copy helper.
- In the public API's mode-0 payload, P5 creates/finds the keyed entry and copies `words × 4` bytes from the supplied DRAM-low address into it. The high-address word is not used in that branch; no 64-bit-source claim is warranted. This is an SMU-side copy, not a proven hardware DMA launch.
- The archived 4700S path's callbacks still show no corresponding copy/store. It suggests a firmware implementation gap, but does not establish relevance to GPU wake or absence of another 4700S API.
- Logged a cross-check discrepancy requiring follow-up: the unlock PoC README says BIOS3 only, whereas the archived BIOS3 subcommand path also appears stub-shaped.
- Details and Ghidra outputs are under `logs/xtensa/q2-transfer-subcommand-static-crosscheck-2026-12-15.md` and `bcp5-q2-dma-*.{c.txt,tsv}`.
- Offline static analysis only; no hardware, live BC mailbox, firmware writes, or Gemini folder access.

### 2026-12-15 — confirmed transfer callback pattern across five 4700S SMUs
- Wrote `scripts/audit_4700s_q2_transfer_stubs.py` to compare archived board 0.46.E, C03, C06, C07, and C0A Q2:0x0A/subcommand 0x23 paths from queue maps, body bytes, Ghidra function boundaries, and instruction listings.
- The 133-byte callback-loop body is byte-identical in all five (SHA-256 `30c6ecef…`). Each calls four tiny functions that only return status 3, then a no-op cleanup function.
- Output: `logs/xtensa/4700s-q2-transfer-stub-audit.tsv`; caveats and BC P5 comparison: `logs/xtensa/q2-transfer-subcommand-static-crosscheck-2026-12-15.md`.
- Static evidence only; no live mailbox, register, hardware, flash, or boot changes; Gemini directory untouched.

### 2026-12-15 — investigated the BIOS3 PoC / transfer-callback discrepancy
- Checked the actual local upstream PoC revision. Its README says BIOS3 only but leaves its writeup TODO; code calls the subcommand-0x23 transfer and checks the fake table readback before success, yet no success trace is archived locally.
- Parsed its `patches.hex`: none of the 60 patch records overlap the BIOS3 subcommand callback loop or its five stub-shaped callees. Its later RPC patch runs after `unlock.py` and cannot explain the initial transfer call.
- Official BC250 3.00 and two MeiMeiDXE v3 variants in this workspace have identical extracted SMU-body hashes, so those variants do not account for the difference.
- Conclusion: this is a real unresolved conflict between the public PoC claim and the archived BIOS3 static path. Potential runtime setup or a mistaken path interpretation still needs to be ruled out; do not claim the PoC was demonstrated on this exact image. Decisive hardware testing would mutate SMU state, so it was not run on the user's BC.
- Reproducer/output: `scripts/audit_bc3_unlock_patches_vs_transfer_route.py` → `logs/xtensa/bc3-unlock-patch-overlap.txt`; full analysis: `logs/xtensa/bc3-unlock-transfer-route-discrepancy-2026-12-15.md`. Gemini directory untouched.


### Dec 15 — corrected P5 subcommand indexing; withdrew claimed copy path
- Re-read the Xtensa indirect dispatch: `addx2` uses a two-byte table stride. P5 Q2:0x0A/subcommand 0x23 lands at `0x36cc0`, not the previously analyzed `0x36896` target.
- Traced `0x36cc0` → `0x349ac`: it iterates callbacks that each return status 3; cleanup returns without work. No visible copy/store exists in the correct route.
- Withdrew the earlier claim that BC P5 0.58.7.1 performs a DRAM-to-SMU copy through this subcommand. The specific 4700S-vs-P5 transfer gap is not established; PoC discrepancy remains unresolved.
- Correction record: `logs/xtensa/q2-transfer-index-correction-2026-12-15.md`. Corrected decode: `logs/xtensa/bcp5-q2-corrected-handler.tsv`; helper bytes: `logs/xtensa/bc250-smu0587-body.instructions.tsv`. Old `bcp5-q2-dma-*` trace is the wrong indexed case and must not be cited for subcommand 0x23.
- Offline static analysis only; BC-250 untouched; no firmware writes or boot changes; Gemini directory not accessed.


### Dec 15 — corrected the Xtensa transfer-dispatch correction; checked Debian research snapshot read-only

A second review caught that the prior “two-byte stride” correction was itself wrong: Xtensa `addx2 a8,a3,a3` computes `(a3 << 1)+a3`, or three times the selector. Restored the correct BC P5 Q2:0A/subcommand-23 static trace: table base `0x364f8`, slot `0x36561`, jump to `0x36896`, then keyed transfer setup and byte-copy helper `0x34bf8` for mode 0. This is a static SMU-side copy path, not a proven DMA launch or live success. The return-3 callback loop is selector 0x18 in P5, C03 and board-stock 046E; its all-five hash does not establish selector-0x23 behavior for C06/C07/C0A. Explicit superseding notes are now in `logs/xtensa/q2-transfer-index-correction-2026-12-15.md`, `logs/xtensa/q2-transfer-subcommand-static-crosscheck-2026-12-15.md`, and `SMU_PSP_ANALYSIS.md`.

Also inspected the Debian server's mounted 4700S research snapshot read-only and compared its saved logs with local notes. The historical combined C03 probe reports PCI `1002:13fd`, the expected prep/gate changes, but GC/GFXHUB register reads remain `0xffffffff`; the 4700S has no DRM render node in that saved status. It records no positive GPU response and is not a new live test. The snapshot contains logs through Dec 11; this does not establish the current board state. No BC-250 was accessed, no register/firmware/boot changes were made, and Gemini's directory was untouched.


### Dec 15 — traced selector-0x23 transfers in C06, C07 and C0A; corrected callback-loop attribution

Used the jump-table bases loaded by the actual Xtensa handlers, calculated `base + 3×0x23`, then forced Ghidra decode at the exact unaligned three-byte slots. C06 (base `0x31b58`, slot `0x31bc1`) jumps to `0x31ef6`; for selector `0x23`, that route branches to `0x32460` and calls `0x2e2e0` → keyed-entry helper `0x2e278` → conditional copy helpers `0x24ae8` or `0x30258`. C07 (base `0x31b50`, slot `0x31bb9`) jumps to `0x31eee` → `0x32458` → `0x2e2d8` → `0x2e270`, with corresponding helpers `0x24ae0` / `0x30250`. C0A (base `0x31e18`, slot `0x31e81`) jumps to `0x321b6` → `0x32720` → `0x2e5a0` → `0x2e538`, with corresponding helpers `0x24c48` / `0x30518`. The 0x30258/0x30250/0x30518 helpers are count-controlled byte-copy loops. This means the earlier blanket claim that all 4700S selector-0x23 paths are stubs is wrong. Board-original 046E still needs its indexed target traced semantically; C03 already has a separate selector-0x23 keyed path in the Dec 14 trace.

The 133-byte return-3/no-op function hash is still correct as a byte-pattern observation, but it does not identify the selector-0x23 path. I corrected the audit script/header and added explicit caveats. Detailed map and Ghidra outputs: `logs/xtensa/q2-transfer-4700s-selector-map-2026-12-15.md` and `.tsv`; disassemblies are the matching `c06/c07/c0a-q2-subcommand-23-*` and `q2-transfer-fanout` files. This is static code reachability only: no mailbox call, no runtime transfer evidence, and no implication for GPU wake. No BC interaction, firmware write, flash, boot change, or Gemini-folder access.

### Dec 15 — traced C06 selector-0x23 transfer submission below the keyed-entry helper
- Reopened the existing C06 Ghidra project and decompiled the selector path and its callees (`2e2e0`, `2e278`, `24ae8`, `3623c`, `34e28`, plus descriptor-build, wait, and cleanup helpers). Resolved the referenced literal words from the archived C06 SMU body.
- The static path has a branch to a software byte-copy helper and a separate descriptor path. The latter stages per-slot descriptor records at `0x19450 + slot*0x38`, submits via base `0x03270a00` (writes at `+0x304/+0x308/+0x30c`), and separately polls status at `0x0326fe00 + slot*8 + 0x300`; status 0xf is routed to an SMU error report. A first draft conflated these two address regions; corrected values are in the detailed trace.
- Mapped the selector caller's offsets against the public API payload `[0x23, high, low, words, 0, key]`: its mode byte is 0, which follows `2e2e0` → `2e278(...,1)` → `24ae8` descriptor submission in archived C06. That route uses `words*4`, carries both supplied address words into descriptor construction, and targets the key entry's internal data area. Mode 1 follows the software byte-copy path. Compared with BC P5's mode-0 byte loop, C06 has a separate descriptor submission path; this remains static code evidence, not a live transfer result.
- This establishes a nontrivial transfer-descriptor implementation and identifies the documented mode-0 route in the C06 binary, not a working live DMA claim. Physical identity of the command/status regions and runtime success remain unknown. It adds no GPU wake, CU-enable, or successful hardware-response evidence.
- Full decompilation and method limits: `logs/xtensa/c06-q2-subcommand-23-transfer-engine-deep-trace-2026-12-15.md`; outputs: `c06-q2-subcommand-23-entry-deep.c.txt` and `c06-q2-subcommand-23-deep.c.txt`.
- Ghidra/JDK headless analysis only. No BC-250 access, live register/mailbox access, flash, firmware write, boot change, or Gemini-folder access.

### Dec 15 — confirmed the same mode-0 descriptor route in board-original 046E
- Decompiling the physical-board firmware build's selector-0x23 route confirms its public payload offset mapping and mode handling match C06: mode 0 enters `2e1f0` → keyed helper `2e188(...,1)` → descriptor wrapper `24b10` → lower submit helper `3614c`; mode 1 uses software byte-copy helper `30168`.
- Board-original literal-resolved tables are at descriptor base `0x19440 + slot*0x38` and key metadata base `0x1324c + slot*0x14`. Command submission uses `0x03270a00` at `+0x304/+0x308/+0x30c`; completion polling uses the separate `0x0326fe00 + slot*8 + 0x300` status region. This matches the C06 command/status roots while table/function layout differs.
- This strengthens evidence for a transfer interface in the board's archived retail SMU; it still does not prove a live transaction, physical block identity, GPU wake, or CU activation.
- Trace, decompilation, hashes, and limits: `logs/xtensa/board-046e-q2-subcommand-23-transfer-deep-trace-2026-12-15.md`. No hardware or BC-250 access, no firmware/boot changes, Gemini directory untouched.

### Dec 15, 10:01 — refreshed Debian SSD and saved-session status read-only

Reconnected to `<TAILSCALE_IP>` over Tailscale SSH and verified the source SSD mount is still `/dev/sdc3` with `ro,rescue=nologreplay`. Its STATUS note still reports the Dec 11 C03 prep/gate test, all-ones graphics/aperture reads, no verified host path for the credit or wake handshake, and unknown compute-core condition. The remote research files top out at Dec 11 21:29; its newest saved Codex rollout JSONL is last modified Dec 11 08:50. This establishes that the local Dec 15 Q2 transfer traces are new offline work, not new live hardware results. This is a read-only freshness check, not a check of the present no-POST board state. Details: `logs/debian-ssd-currentness-check-2026-12-15-1000.md`. No remote files, board, BC-250, firmware, or Gemini directory were changed.

### Dec 15 — cross-referenced BC post-handshake snapshot registers against extracted UEFI modules

To check whether the missing BC restore context can be sourced from 4700S AGESA/UEFI defaults, built a 66-address set from the BC P5 snapshot table and its repeated credit loop. Scanned 440 module assembly listings and 520 extracted module binaries. No exact address operand occurs in the `.asm` listings. The raw binary scan's only apparent target, `0x01133000`, appears in nine duplicate C06 Setup/IFR containers at unaligned offsets; adjacent aligned values show it is a cross-boundary coincidence in an offset table, not a stored register dword. Thus this corpus supplies no direct UEFI literal source for the BC snapshot context. This is a bounded literal search; computed addresses, service calls, missing modules, and runtime-captured values remain outside its conclusion. Reproducer and raw hits: `scripts/audit_bc_snapshot_register_uefi_xrefs.py`, `logs/xtensa/bc-snapshot-uefi-binary-xref.tsv`; interpretation: `logs/xtensa/bc-snapshot-uefi-register-xref-2026-12-15.md`. Offline only; no hardware, BC-250, firmware writes, or Gemini-folder access.

### Dec 15 — traced context for a 4800S-only GPU-adjacent SMN address table

A byte scan of every extracted SMU body found global SMN `0x0900b00c` only in the 4800S 0.4D.D.0 body, at `0x106a4`, next to `0x0900b010` and `0x0900b018` in eight-byte slots. Ghidra shows the containing object begins at `0x10688` and is referenced by state/event code, but no direct references target these three table slots; decompiled callers show event/counter bookkeeping and do not prove the table is consumed. The table omits `0x0900b034` and the BC handshake value. None of the archived 4700S SMU bodies contain these three address literals. This is a new related-platform clue about SMN address knowledge, not evidence of an active wake routine or a recovery route. Reproduction: `scripts/audit_4800s_gfx_smn_address_literals.py`; interpretation and reference limits: `logs/xtensa/4800s-gfx-smn-literal-context-2026-12-15.md`. Offline only; no hardware, firmware, BC-250, or Gemini directory touched.

### Dec 15 — checked 4800S secondary-SMU inventory and address-table consumers

The full saved PSP directory inventory for both 4800S SPI captures contains one SMU type-0x08 object and no type-0x12 secondary SMU blob. Queried Ghidra references to the containing object `0x10688` and its `0x0900b00c/10/18` slots, then decompiled the referring functions. Their recovered context accesses are counters/state fields; the independently indexed array starts at `+0x34`, after the three address slots. No recovered function reads or writes those three entries. This supports treating the values as presently unexplained firmware data, not an active wake sequence. It does not rule out indirect or unrecognized use. Expanded note: `logs/xtensa/4800s-gfx-smn-literal-context-2026-12-15.md`. No hardware or firmware changed; BC-250 and Gemini folder untouched.

### Dec 15 — cross-checked target PSP mailbox helper against TOS SVC 0x7d mapping

Followed SVC `0x7d` from the saved 4700S C0A and BC P5 `DRIVER_ENTRIES` modules through three corresponding TOS builds. 4700S TOS 0.20.0.A (C06–C09) selects the mapper at `0x4d5a` (validator/map helper `0x2f24`); TOS 0.20.0.B/C0A selects `0x4e78` (`0x2fe4`); BC P5 selects `0x4e74` (`0x2fec`). All three validate the exact caller request `0x03b10700`, length `0x20`, and branch into the high-address mapping path rather than rejecting it. The returned pointer formula is `0x01000000 + (slot << 20) + 0x10700`; one 1 MiB aperture slot covers the mailbox. This closes a static plausibility gap in the previously decoded PSP mailbox helper: both examined 4700S TOS generations and BC P5 contain the matching mapper. A bounded reference check also found exactly three direct BL sites per DRIVER_ENTRIES helper and no exact Thumb function-pointer literal in either extracted body; computed or indirect references are not excluded. It does not prove runtime invocation or success, join ABL SVC `0x28` to this helper, or send graphics ID `0x0b`; direct recovered helper callers remain IDs `0x03` and `0x10`. Reproducer/output: `scripts/crosscheck_tos_map_range_vs_driver_helper.py` (3d917981…), `logs/driver-entries-analysis/tos-map-vs-driver-helper-crosscheck.txt` (db35c8dc…), detailed note `logs/driver-entries-analysis/target-pspsmc-mailbox-helper-2026-12-15.md`. Static/offline only; no board, BC-250, firmware, boot state, or Gemini directory touched.

### Dec 15 — checked whether 4700S Q2 subcommand 0x23 can inject missing SMU code

Re-reviewed the saved board-original 046E and C06 selector-0x23 traces specifically for an arbitrary destination or executable-code path. Mode 0 takes a caller-provided DRAM source span into a keyed-entry buffer selected/allocated by firmware; the descriptor's destination comes from that entry, while the source window is separately mapped. Mode 1 copies into an existing keyed entry. The traced path does not expose a caller-selected SMU code/SRAM destination, redirect execution into the received buffer, or include a GPU wake sequence. This closes one proposed route for delivering the missing BC routine, but only within this API and these archived binaries; it does not prove there is no other vulnerability or API. Full scope and supporting decompilation paths: `logs/xtensa/q2-23-code-injection-scope-2026-12-15.md`. Static/offline only; no hardware, BC-250, firmware, or Gemini directory touched.

### Dec 15 — checked whether TOS swaps its SVC callback to an ABL-specific handler

Queried Ghidra's references to the SVC callback cell at body offset `0x3cc` in read-only mode for 4700S TOS 0.20.0.A, 4700S TOS 0.20.0.B, and BC P5 TOS 0.1C.0.3. All three have exactly one static reference: the SVC vector's read at `0x284`; no direct static writer/replacement reference appears in the analyzed programs. This weakens a simple in-TOS callback-swap explanation for ABL's low-ID services. It does not exclude indirect writes, ROM/monitor code, a different vector/security context, or other service paths, and it does not identify the actual ABL SVC 0x28 receiver. Read-only query logs and limitations: `logs/psp-trusted-os-callback-pointer-static-audit-2026-12-15.md`. No service, hardware, BC-250, or firmware was touched.
### Dec 15 — refreshed the working BC-250 reference without changing it

Performed a fresh read-only capture on the current `bazzite` host. It is the BC-250 (`1002:13fe`) with amdgpu bound, a render node, 38 IP discovery records, SMU 88.6.0 / interface 8, 24 active CUs, and initialized GFX plus eight compute rings. The live GC discovery record says IP 10.1.3 and `harvest=0`, which coexists with the 24-CU active topology and must not be mistaken for a raw CU fuse read. Sysfs reports a 512 MiB VRAM/BAR aperture and about 14.4 GiB GTT; these are distinct driver accounting fields and must not be presented as the board's total physical GDDR6. Kernel/Mesa package versions and the SDMA/display warnings are recorded with their limits in `logs/live-bc250-readonly-2026-12-15.md`. This is a new current control snapshot, not a 4700S result or a compute benchmark. All commands were read-only; no BC settings, services, firmware, or hardware state were changed.

### Dec 15 — traced RADV's synthetic APU heap split against live BC-250 values

The earlier Vulkan capture showed heaps of 9.94 GiB device-local and 4.97 GiB non-local. I fetched and hash-checked the exact installed Mesa 26.3.1 RADV source. Its APU path explicitly combines GTT + visible VRAM, then exposes two-thirds as a visible/device-local heap and one-third as GTT; its budget path separately redistributes current budgets across those fake heaps. The live numbers match exactly: 15,466,496,000-byte GTT + 536,870,912-byte visible aperture = 16,003,366,912 total reported by RADV, split 2:1. Thus the reported 9.94 GiB “device-local” heap is not proof of a separate physical 9.94 GiB bank; the 2.63/1.32 GiB values are current budgets, not total installed capacity. This materially clarifies how to estimate Vulkan model memory on the BC-250. Local source SHA-256 `58801564475caf8fe6f2293fe35d4e2e7fbde2ed2f55de45bc0e063d0efb16a1`; full record in `LINUX_DRIVER_ANALYSIS.md` and the live BC log. The query also confirms a Vulkan compute queue with no presentation support on the working BC, but no compute dispatch or benchmark was run. No system changes were made.

### Dec 15 — rechecked current read-only access to the Debian 4700S research drive

Direct SSH to `<TAILSCALE_IP>:22` timed out, but the Tailscale SSH proxy (`tailscale nc`) worked with the `user` account. Read-only inspection confirmed `/dev/sdc3` is mounted at `/mnt/4700s-research-ro` with Btrfs read-only options (`ro,rescue=nologreplay`). The newest research/session artifacts on that drive remain dated Dec 11 21:35 EET; its `STATUS.md` records the earlier C03 graphics-gate experiment and does not supersede the later local offline analysis. This is a currentness check, not a new hardware test. No remote or local hardware state, remote files, firmware, or Gemini workspace were changed. Full method and artifact details: `logs/debian-ssd-and-codex-currentness-2026-12-15.md`.



### Dec 15 — archived and reconciled the complete public 4700S experiment journal

Found that the public bullo95 journal at pinned main commit `c079280d0e7c427dde3429bfa2f77e53dcccff0e` has 1,535 lines and includes October 4–6 live queue/SMN work omitted from the earlier project summary. Archived the complete raw Markdown (SHA-256 `a453d956b692813a10a5e8368d0b9449237797feb2e0bc996a3c5075a6602a9e`) and checked the branch still resolves to that commit. The author reports Q3:0x98 changed SMN `0x5a868` from `0x01` to `0xff`, host writes to `0x5a320–0x5a338` were ignored, and Q3:0x98 to a different target `0x0900b100` stalled the SMU. Our local disassembly independently confirms the message's fixed `0xff` write and discarded readback. This is a new attributed constrained-write datapoint, not a GFX wake or CU result. Corrected `SOURCES.md`, `logs/public-status-recheck-2026-12-15.md`, and `SMU_PSP_ANALYSIS.md`; detailed reconciliation: `logs/public-bullo95-full-journal-reconciliation-2026-12-15.md`. No board, SMN, SMU queue, flash, firmware, or Gemini directory was touched.

### Dec 15 — tied the verified Dec 11 flash to the physical 4700S; corrected reboot claim

Parsed the actual command/output records in the saved rollout JSONL (`af5df5eb…`). In the same session/boot, `lscpu` identifies “AMD 4700S 8-Core Processor Desktop Kit,” PCI `01:00.0` is `1002:13fd`, hostname is `4700s`, and boot ID is `[REDACTED_UUID]`. The `gfxmode-<boot-id>` path is derived from that boot ID, and the flashrom write/readback assertion executes against it. Thus the 11-byte APCB-context candidate was flashed to the 4700S itself, not the HP t630 that currently hosts the research SSD. Flashrom verified the write; the separate full-chip readback matched SHA-256 `46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547`.

Correction: I previously wrote that this JSONL records a `systemctl reboot` invocation. Re-reading command-bearing records shows no reboot command or completion; only the final assistant message says it is restarting the 4700S. A separate `sudo reboot` shell-history entry is not enough to link an actual reboot to that session/board. The Dec 13 capture is a BC-250 (`1002:13fe`) and is not the 4700S postboot. The owner's later no-display/max-fan report is consistent with a boot failure after the flash but does not establish cause. Updated `logs/debian-ssd-and-codex-currentness-2026-12-15.md`. Source SSD was mounted read-only; no hardware, remote files, firmware, BC-250, or Gemini directory was changed.

### Dec 15 — clarified ABL ChangeGfxMode error semantics

Reconciled the call-site and helper-level evidence after spotting ambiguous wording in `logs/abl/firmware-matrix.md`. The caller overwrites the helper's return register and does not branch on it, but the helper itself checks SVC status; nonzero enters an error path ending in a terminal loop in all nine audited ABL1 builds. Clarified the matrix: this is not unconditionally best-effort. If the APCB mode-6 selector reaches this path and the private SVC returns an error, ABL can stall before Linux; if the SVC returns success, that still does not establish GPU initialization. The actual receiver/status on the user's board remain unknown, and the saved Debian capture is not tied to that board. Cross-interface warning unchanged: SMU Q4 slot 0x0b is not proven to implement ABL's private PSPSMC message. Static code/doc correction only; no binaries, hardware, firmware, BC-250, Gemini folder, or remote files touched.

### Dec 15 — verified the GFX10 CU-mask initialization boundary

Compared the full pinned Linux v7.3.5 and v7.3.6 `gfx_v10_0.c` files; both have SHA-256 `3b2013dcb603845c3785fe02fc9aeee848b391f10d462e9384a1e4f370a4fb1b`. Traced `gfx_v10_0_hw_init()` call order: golden-register and cleaner-shader setup (and potentially SMU firmware/GPA steps), GRBM CAM check/configuration, then `gfx_v10_0_constants_init()` performs GC register setup and the USER WGP mask/CU topology read; RLC and CP resume come afterward as independent failure gates. This sharpens the partial-recovery verdict: the 2-CU WGP mask is a post-discovery control, so it cannot make a missing/nonresponsive PCI/GFX endpoint respond or serve as the first liveness probe. Added the exact source anchors and limits to `logs/linux-cu-mask-hwinit-order-2026-12-15.md` and `COMPUTE_MINIMUM.md`. Static source only; no tests, kernel build, hardware/register access, BC-250 changes, firmware/boot changes, or Gemini-folder access.

### Dec 15 — traced why the observed 13fd function reached AMDGPU but failed early

Cross-checked the pinned Linux v7.3.6 PCI table and discovery path against the captured probe. Although `13fd` is absent from the explicit Cyan ID list, the later generic AMD VGA-class entry selects `CHIP_IP_DISCOVERY`; the archived function class is `030000`, so an explicit ID-table entry was not required for the observed probe. The source then routes generic ASICs through `amdgpu_discovery_set_ip_blocks()` and rejects an invalid discovery signature/header before GPU IP blocks and CU topology setup. This provides a concrete explanation for the *driver stage* where probing stopped, without explaining why the discovery data was invalid or proving hardware damage. Recorded in `LINUX_DRIVER_ANALYSIS.md` and `logs/linux-13fd-generic-ip-discovery-path-2026-12-15.md`. Static source/log correlation only; no hardware or Gemini files touched.

### Dec 15 — reconfirmed Debian 4700S drive has no later board result

Retried the read-only Tailscale SSH path. Direct TCP/22 timed out; `tailscale nc` proxy succeeded after interactive authentication. At 12:09 EET the research SSD was still mounted Btrfs read-only, and no 4700S project artifact newer than Dec 11 was present. The newer shell-history timestamp includes a typed `sudo reboot` command but cannot establish command completion or which machine rebooted; no same-board POST or Linux result was found. Updated `logs/debian-ssd-and-codex-currentness-2026-12-15.md`. No remote file or hardware state was changed.

### Dec 15 — identified the current Tailscale host as an HP t630, not the 4700S

Read-only DMI/PCI inspection of `<TAILSCALE_IP>` identified hostname `debian`, HP t630 Thin Client (board 8158), Debian kernel `6.12.121+deb13-amd64`, and AMD Wani `1002:9874` graphics. The endpoint hosts the separately mounted `/dev/sdc3` 4700S research SSD; its live PCI topology and any reboot at that address are not 4700S observations. The saved files on that disk remain historical evidence whose original physical target must be established from their own logs, not inferred from the current host. Recorded this identity correction in `logs/debian-ssd-and-codex-currentness-2026-12-15.md`. Read-only SSH only; no remote files, hardware, firmware, BC-250, or Gemini directory changed.

Checked the actual 4700S Tailscale peer separately at 12:18 EET: `<TAILSCALE_IP>` is offline, last seen Dec 13 16:21:49 UTC, and ping timed out. This is not a POST diagnosis, but it confirms the reachable Debian/HP t630 is only a research-disk host and the physical 4700S is not presently available for live inspection. No hardware commands were sent to the offline peer.

### Dec 15 — corrected AFU versus Dec 11 SPI chronology

Reconciled the Dec 7 photo/file dates with the separately verified Dec 11 same-board flashrom session. The AFU write attempt preceded the Dec 11 APCB experiment; the Dec 11 full-chip post-write image is therefore later evidence than AFU. Earlier summary wording that implied AFU happened after the Dec 11 capture was wrong. The Dec 11 candidate/readback pair proves the chip contents at that post-write capture, but no later independent dump or same-board POST is documented, so present firmware contents and boot status remain unknown. Corrected `README.md`, `EXPERIMENT_PLAN.md`, `HYPOTHESES.md`, `FINAL_REPORT.md`, and added `logs/afu-dec7-dec11-chronology-correction-2026-12-15.md`. Photo-clock/mtime chronology is not cryptographic chain-of-custody proof. No files were moved or deleted; no hardware, firmware, BC-250, or Gemini directory was touched.

### Dec 15 — refreshed the research SHA-256 manifest after documentation corrections

The audit found one duplicate pathname and stale hashes for recently edited files. Rebuilt the manifest using one current SHA-256 per existing path, added the chronology-correction record, and verified all 1,107 entries with `sha256sum -c --quiet logs/SHA256SUMS`. Updated the README count and integrity audit. This validates only the listed files and does not expand the previously documented coverage. No original firmware or binary was altered.

### Dec 15 — rechecked public 4700S/BC-250 source revisions and Gemini audit read-only

Queried current GitHub revisions: the public 4700S journal remains at Oct 6 commit `c079280d…`, SomnacinDumper remains at pinned commit `6b3ff856…`, and the BC-250 guide matches the locally pinned Nov 25 revision `0a2557b0…`. No newer 4700S GPU-start success report appeared. Re-downloaded the official pAMDora English subtitle and confirmed its SHA-256 is identical to the already archived VTT; the transcript explicitly distinguishes EL1 code execution from the unused EL3 route and says the BootROM FIQ exploit was not achieved. Read the Gemini `FINAL_AUDIT.md` and `DEEP_AUDIT_PART2.md` without modifying that folder; its latest stated sync is Dec 14, while local Dec 15 selector-transfer/PSP-map audits are newer static analysis with no live GPU wake. A read-only Tailscale ping to the physical 4700S timed out repeatedly, so no current hardware result was obtained. Full source/provenance record: `logs/public-source-currentness-2026-12-15.md`. The duplicated VTT file is byte-identical to the existing transcript, retained for provenance; no files were moved or deleted, no hardware was touched.

Updated the manifest to include that source copy and its currentness log; 1,109 listed files now verify successfully.

### Dec 15 — revalidated recovery images and 4700S reachability

Recomputed SHA-256 for the archived Dec 7 16 MiB recovery images and confirmed NOW1/ NOW2 are identical; byte comparisons reproduce the existing four-byte `read1`/AFTER APCB delta and 7,999-position NOW1/AFTER NVRAM delta. This confirms the archive’s established distinction that AFTER is a constructed candidate, not an external post-write dump; it adds no cause for the reported no-POST. Tailscale currently reports physical peer `4700s` (`<TAILSCALE_IP>`) offline, last seen Dec 13 16:21:49 UTC, with ping timeouts. No SSH or board operation was attempted. Evidence: `logs/recovery-files-and-peer-recheck-2026-12-15-1049z.md`. No files were moved or deleted.

### Dec 15 — reconciled 4800S graphics-PEI recheck with existing analysis

A fresh pass over the retained `AmdNbioGfxPROXPei` disassembly reproduced—but did not extend—the already documented 4800S gate order: PCD `0xcb` controller gate, `0xe7` register batch, and `0xc2` CU/fuse helper. Cross-reading `GPU_INITIALIZATION.md` and the existing hierarchy/PCD/SMN logs showed that the fuller control-flow audit already existed. I corrected the new short verification note to cite those authoritative analyses and label itself as a recheck, avoiding any claim of a newly discovered 4700S route. No firmware/hardware or Gemini files were touched; no files were moved or deleted.


### Dec 15 — checked provenance of the reported 0.83 V GFX test-point reading

Traced the Bullo95 report's Badcaps attribution against its archived journal and targeted searches. The underlying forum post was not recoverable: the archived notes provide no permalink or measurement context, indexed queries returned only secondary repetitions, and direct Badcaps access returned HTTP 403. Reclassified the 0.83 V claim as a single second-hand attribution; it is not independent proof of GPU-die power or rail capacity. Electrical capability remains unresolved. No board probing or other hardware action was performed. Details: `logs/badcaps-gfx-rail-source-trace-2026-12-15.md`.

### Dec 15 — checked and corrected offline runtime-plan profile metadata

A read-only consistency pass over all six BC3/4700S dry-run profiles found C06/C07/C0A source-body hashes still marked `unverified` despite the extracted 256 KiB bodies being present, plus a BC3 hook-preimage typo. Recomputed those local hashes and corrected the BC3 three-byte preimage from `8d a2 22` to the actual archived span `ad 02 b2` (a two-byte MOV plus the next instruction's first byte). New audit script confirms hashes, hook spans, ring/table-pointer arithmetic, and gate/entry arithmetic for all six profiles. This is static local consistency only; runtime queue state, safe SRAM allocation, exploitability, and GPU wake remain unverified. No hardware/mailbox access or firmware changes. See `logs/runtime-plan-profile-integrity-2026-12-15.md`.

### Dec 15 — independently decoded both partial wake Intel HEX bundles

Rebuilt the C03 and board-stock 0.46.E offline bundles with their existing generators, then added an independent Intel HEX parser to verify record checksums, type-2 segment addressing, no overlaps, EOF, and exact agreement with the retained stub/payload/hook bytes. Both decode to only the declared three ranges (`0x12000`, `0x12100`, `0x1ba62`), 340 data bytes total. This validates packaging, not runtime writes or GPU response. No bundle was run/applied and no hardware or Gemini files were touched. Reproducer and limits: `scripts/audit_wake_ihex_bundles.py`, `logs/wake-bundle-ihex-independent-audit-2026-12-15.md`.

### Dec 15 — rechecked remote research-host reachability and local archive integrity

The Debian research-drive peer answers Tailscale ping, but a non-interactive SSH connection to port 22 timed out; bounded checks also found no TCP connection on 2222, SMB 445, or NFS 2049. No authentication or remote file access was attempted. The separate physical 4700S peer remains offline. Revalidated all 1,123 entries in the existing local SHA-256 manifest successfully. Details and limits: `logs/remote-research-host-reachability-2026-12-15.md`. No files were deleted or moved; no BC-250 hardware or Gemini files were accessed.

### Dec 15 — resolved GFX10 CU-mask granularity and rejected a register-name coincidence

Cross-read the 4800S `GfxCuDownConfig` instructions against Linux's GFX10 topology code and the exact pinned GFX10 register-offset header. Linux maps one WGP to two CUs and combines hardware inactive-WGP fuses with a software/VBIOS mask; the latter cannot re-enable hardware-inactive WGPs. The 4800S routine's SMN-indirect writes at `0x30800`/`0x89c0` looked like old CIK `GRBM_GFX_INDEX`/`GC_USER_SHADER_ARRAY_CONFIG`, but GFX10's actual index header defines those registers at `0x2200`/`0x1010`. This prevents an unsupported register-name inference and leaves the private 4800S write mapping unresolved. The result supports 2-CU-pair masking only after successful GFX initialization; it does not demonstrate 4700S wake or CUs. Added the exact upstream header at its pinned local path; SHA-256 `a0ad8bffb3c07ec3824d306aff49c77bc40057f8760aec7a76ee58a60cc8e6a2`. Full evidence and limits: `logs/4800s-cu-mask-register-namespace-crosscheck-2026-12-15.md`. No hardware or firmware was accessed or changed.

### Dec 15 — built a reversible AMDGPU discovery-file diagnostic candidate

Traced the Linux v7.3.6 `amdgpu.discovery=2` path. It reads early MEMSIZE/TMR data first and can return `-ENXIO` before the file override if MEMSIZE is all ones; if those checks pass, it loads `amdgpu/ip_discovery.bin` instead of the in-memory IPD blob. PSP inventories have no type-0x20 `HARDWARE_IP_CONFIG` in six sampled 4700S BIOS versions, while BC P5 has one. Built an offline candidate from its 1,100-byte declared binary and verified top-level/table checksums and all 38 IP records; it matches the retained known-working BC live-table prefix exactly. This offers a future one-boot live-USB discriminator for the previously observed 4700S bad IPD header, but cannot wake GFX or make BC topology correct for 4700S. No file was installed, no hardware or firmware was touched, and the physical 4700S remains unavailable. Artifact, hashes, source trace and limitations: `extracted/patch-candidates/driver-ipd-bc250-donor/`, `scripts/build_ip_discovery_donor.py`, and `logs/4700s-driver-ipd-donor-candidate-2026-12-15.md`.

### Dec 15 — traced the donor override's exact preflight and post-parse boundary

Read the pinned driver's call path: the file override is selected only after the MP0 status poll, `RCC_CONFIG_MEMSIZE`, and TMR location/size setup; it cannot bypass an all-ones MEMSIZE result. The historical C03 invalid-signature message establishes that that old run reached header validation, not that the current board or another kernel will. After donor parsing, Linux copies the supplied register bases and IP versions into software state, then subsequent ASIC/IP-block initialization can touch those addresses. Since they are BC P5 values and no 4700S-native IP map is available, a future one-boot test must stop on the first abnormal register/driver behavior; table acceptance is not proof of responding hardware. Added this boundary to the candidate audit and experiment plan. No hardware, firmware, boot media, or installed system was changed.

### Dec 15 — revalidated the archived 4700S SPI write chain on the read-only SSD

Reconnected to the Debian peer over Tailscale SSH, verified `/dev/sdc3` remains Btrfs-mounted read-only at `/mnt/4700s-research-ro`, and re-read the Dec 11 `gfxmode` archive. The two 16 MiB pre-write images have identical SHA-256 `da25648a…`; the full-chip candidate and post-write readback both hash to `46156c30…` and compare byte-for-byte. The archived flashrom log says it erased/wrote through `0xffffff` and verified the image. No later project files or post-write 4700S boot record appeared; this revalidates the historical chain but does not establish current flash contents, causation of the no-POST report, or GPU status. No remote file or hardware was changed. Detailed image/APCB analysis remains in `logs/gfxmode-apcb-flash-attribution-2026-12-14.md` and `logs/dec11-apcb-mode6-boot-risk-crosscheck-2026-12-15.md`.

### Dec 15 — refreshed the working BC-250 headless compute reference read-only

Confirmed this shell is the Bazzite BC-250 (`1002:13fe`), not the offline 4700S. Read-only PCI, kernel, KFD/sysfs, package, and Vulkan enumeration reports SMU 88.6.0/interface 8, 24 active CUs, 512 MiB VRAM aperture plus a 14.4 GiB GTT budget, and RADV GFX1013 queue 0 with compute capability and no presentation support. No dispatch or benchmark ran; the read confirms advertisement, not successful shader execution. `gpu_busy_percent` is unsupported, so no alternate metric was queried. No register, firmware, boot setting, service, or hardware state was changed. Details and limits: `logs/bc250-current-readonly-reference-2026-12-15.md`.


### Dec 15 — rechecked remote 4700S archive and saved-session timestamps

Direct SSH still timed out, but the established Tailscale TCP proxy reached the Debian research host at 13:42 EET. Its `/dev/sdc3` research SSD remains Btrfs read-only (`ro,rescue=nologreplay`). A metadata listing, pruning the Gemini research directory, found no project artifact or Codex session newer than the Dec 11 21:35 EET entries already analyzed. This is archive-currentness evidence only, not a current 4700S boot/SPI result and not proof no manual event occurred. Physical `4700s` peer remained offline. No remote or hardware state changed, and no files were deleted or moved. Details: `logs/remote-research-host-currentness-2026-12-15-1342eet.md`.


### Dec 15 — cross-checked Winbond flash variants and RP2040/RP2350 electrical limits

The user's “Winbond Q128” description is not enough to select voltage: Winbond's exact W25Q128JV SOIC-8 record specifies 2.7–3.6 V, while W25Q128JW specifies 1.7–1.95 V; the previously reviewed board close-up instead appears to show Macronix MX25U12873F (1.65–2.0 V), with the BIOS-chip identity still unresolved. The JV datasheet supplies the standard SOIC-8 pinout, conditional on confirming that exact part. Upstream RP2040/RP2350 serprog firmware is available, but its hardware notes warn against driving an unpowered flash and recommend in-circuit isolation. Therefore neither the RP boards nor an SOIC clip make external powering damage-free; under the user's zero-damage constraint, do not connect them until the actual flash, voltage and isolation are established. Updated the existing SPI recovery audit and source index. No hardware was connected, no firmware was written, and no files were deleted or moved.

### Dec 15 — corrected the owner-board SPI flash photo identification

Re-reviewed the owner's macro photograph and corrected the earlier visual identification: the visible logo/marking is consistent with the Winbond W25Q128JW family, not Macronix MX25U12873F. The family datasheet specifies 16 MiB and 1.7–1.95 V, but the exact suffix, BIOS-chip identity and connection to JSPI are still unconfirmed; archived `W25Q128.V` is only a generic flashrom family label. Updated the current SPI recovery notes and final-report experiment guidance; older contrary statements remain only as explicitly superseded audit history. No programmer was attached, no hardware or firmware was touched, and no files were deleted or moved. This corrects the conflicting Dec 15 entry immediately above; source-backed detail is in `logs/rp2040-spi-read-path-audit-2026-12-14.md`.

### Dec 15 — reconciled the integrity-manifest count after documentation edits

The root README said the manifest held 1,126 unique files, but inspection found 1,133 entries and 1,133 distinct paths. Updated the README count, refreshed hashes for all existing manifest paths, and ran `sha256sum -c --quiet logs/SHA256SUMS` successfully. **Integrity caveat:** because this rewrote all existing entries, that pass only validates the files against the hashes just regenerated; it does not independently validate them against the prior manifest. The last recorded independent pass was at 13:43 for 1,123 entries. No pre-refresh main manifest backup was found, so earlier hashes for later additions cannot be recovered from the local workspace. The updated manifest is a current snapshot for future integrity checks, not new evidence that all firmware was unchanged. No files were removed or relocated.

### Dec 15 — refreshed BC-250 read-only topology and Vulkan reference

On the working Bazzite BC-250, captured PCI topology and AMDGPU binding, KFD's 24-CU GFX1013 topology, VRAM/GTT allocator counters, and `vulkaninfo --summary` identifying RADV/Mesa 26.3.1 and Vulkan 1.4.363. This is enumeration and driver-advertised capability only; no shader dispatch or benchmark was run. `dmesg` and debugfs DRI data were inaccessible without privilege, and no escalation was attempted. No register, firmware, configuration, module, service, or hardware state was changed. Full evidence: `logs/bc250-current-readonly-reference-2026-12-15-1406eet.md`.

### Dec 15 — recovered an independent historical firmware checksum baseline

Verified the Debian SSD is still mounted Btrfs read-only, then read the remote project manifest's SHA-256 and copied the file without changing the source. Its 1,252,798-byte copy matches the remote hash `80c9b44a7c262e910cd0299dd9f86cac933b9f134f29d9dd1b806fc8ef67504b`. Compared the historical 9,044-row baseline directly against current files: among 822 overlapping paths, all 116 overlapping `originals/` firmware/download files still match; 64 of the common analysis scripts/docs changed since the old snapshot, and 311 current paths are absent from it. Added a reproducible comparison utility and audit. This restores independent byte-level confidence for the archived original files covered by both lists; the refreshed current manifest alone remains only a current-state consistency snapshot. Remote source remained read-only; Gemini files and all hardware were untouched. Details: `logs/historical-manifest-recovery-audit-2026-12-15.md`.

### Dec 15 — compared the separate Gemini audit without modifying it

Read the Gemini folder and confirmed its latest entries were timestamped Dec 14. Its 218-module/core PEI-DXE audit, C03 function scan, BC wake-sequence absence and 12-byte APCB comparison substantially overlap results already recorded in this project's scripts/logs. One statement goes beyond its attached evidence: `DEEP_AUDIT_PART2.md` says retail 4700S returns Q3 status `0xfd`, but the peer artifacts only show a static predicate and do not capture the internal status value or a live response. The main report now marks this runtime outcome unverified. The peer folder was read only and left untouched. Details: `logs/gemini-peer-audit-readonly-2026-12-15.md`.

### Dec 15 — independently cross-checked C03 feature callbacks for GC/RSMU literals

Using the local C03 body and retained 64-entry enable/disable pointer table, followed direct `call8` closures to depth four and scanned literal values in the precise target ranges `0x0100ae00–0x0100bfff` and `0x01130000–0x0114ffff`. Zero of 128 direction entries had a matching `l32r` literal in that bounded closure. This corroborates the peer audit's narrow absence result without treating indirect calls or computed addresses as covered. Reproducer and per-entry output: `scripts/audit_c03_feature_callback_gc_refs.py`, `logs/xtensa/c03-feature-callback-gc-ref-crosscheck.tsv`, and `logs/c03-feature-callback-gc-literal-crosscheck-2026-12-15.md`. No SMU command or hardware action occurred.

### Dec 15 — checked remote project currentness again

Reached the Debian research host over its established Tailscale SSH proxy. The `/dev/sdc3` research SSD remains Btrfs read-only; a project-tree listing newer than the 13:42 EET check returned no files and pruned the Gemini folder. The separate physical 4700S remains offline. This updates archive-currentness only and provides no new board, SPI, or boot evidence. No remote or hardware state changed, and no files were deleted or moved. Details: `logs/remote-project-currentness-2026-12-15-1426eet.md`.


### Dec 15 — added a file-only classifier for a future 4700S SPI read

Added `scripts/classify_spi_dump.py` to compare a supplied 16 MiB dump with the archived last-known-booting board image, Dec 6 readback/candidate, factory image, Dec 11 pre-write image, and Dec 11 post-write readback. It reports exact SHA-256 matches or byte-difference distance to the nearest reference and explicitly disclaims chip identity, POST, and flashability. Ran it on the archived Dec 11 readback; it correctly identified the exact hash match. This is offline tooling only and creates no fresh evidence about the physical board. No SPI interface or hardware was accessed; no files were deleted or moved. Audit: `logs/spi-dump-classifier-audit-2026-12-15.md`.


### Dec 15 — reconciled conflicting SPI-chip photo readings

The recent SPI photo trail had contradictory same-day claims: first Macronix, then Winbond JW, and then Winbond JV. Rechecked the actual owner macro and the separate public TechEnclave specimen photo. The owner macro supports only a blurry Winbond-like marking with JV appearing more plausible than JW; it does not establish a complete part number. The public TechEnclave specimen is independently identified as W25Q128JV, but that is not proof of the owner's fitted chip or the JSPI target. Therefore the exact owner-board flash remains unknown, and neither 1.8 V nor 3.3 V programmer signaling is authorized by these images. Added a correction note and marked the older SPI audit/location readings as superseded; no chip was connected or handled. Updated the manifest after finding six stale checksums and two new notes absent from its 1,144-row snapshot.

### Dec 15 — traced the Fedora live-USB failure to a known GRUB EFI allocation issue

Matched the photo's `kernel_alloc:159: can't allocate kernel` and subsequent `you need to load the kernel first` to Bazzite's documented GRUB out-of-memory case and Fedora Bugzilla #2263643. Bazzite says temporarily disabling TPM fixes this most of the time; Fedora reports confirm it as an empirical workaround, while bug discussion describes GRUB file-open/verification allocator exhaustion and does not prove TPM is the universal cause. The failure occurs in GRUB before Linux loads and therefore is not evidence by itself of bad CPU RAM, dead SSD, or GPU failure. Logged a controlled diagnostic option and clear limits. No BIOS setting was changed and no reboot occurred. Sources and case analysis: `logs/grub-live-usb-allocation-error-2026-12-15.md`.

### Dec 15 — found a newer Fedora live image likely to bypass the GRUB failure

Followed Bugzilla #2263643 to the fix status: Fedora maintainers report the GRUB EFI allocator fix merged for Fedora 45, with successful affected-system testing, and the package index lists Fedora 45 `grub2-efi-x64` 2.12-83.fc45 stable. The Fedora respins mirror lists a KDE live ISO dated 2026-12-01 and provides its SHA-512. This is now a better diagnostic than changing a BIOS setting; exact ISO package composition was not independently checked, so it remains a candidate. Added source, expected hash, and a verify-before-write instruction. No image was downloaded, no USB/SSD was written, and no setup change/reboot occurred. Details: `logs/grub-live-usb-allocation-error-2026-12-15.md`.

### Dec 15 — separated the reported GRUB fix from the saved GFX flash attempt

The owner says the live-USB GRUB problem is resolved; no resolution details were supplied. Rechecked the Debian server's read-only research SSD and saved Codex session. The recorded Dec 11 flashrom operation reports `Erase/write done` and `Verifying flash... VERIFIED`; a separate full-chip readback matched the candidate hash byte for byte. The candidate inserted APCB configuration data for selector `0x016A=1` (11 total byte differences including record lengths/checksum); it was not GPU firmware or new SMU code. The saved session ends with the agent announcing a restart, without a recorded reboot command or same-board post-restart result. There are no later project/session files on the server copy, so any separate Astra attempt is not represented there. This is a distinction between SPI write success and unknown boot/GPU outcome, not proof the GPU woke. Remote SSD was mounted read-only and Gemini was excluded; no files there or hardware were changed. Evidence: `logs/gfxmode-apcb-flash-attribution-2026-12-14.md`, `logs/debian-ssd-and-codex-currentness-2026-12-15.md`, and `logs/grub-live-usb-allocation-error-2026-12-15.md`.

Follow-up check: the Debian Codex SQLite snapshot also ends at the Dec 11 session. Its `gfxmode` directory contains `candidate.bin` and `after.bin`, both 16 MiB with SHA-256 `46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547`; byte comparison is identical. `write.log` says `Erase/write done` and `Verifying flash... VERIFIED`; `independent.log` is a full-chip read. `baseline.txt` is explicitly a read-only pre-experiment capture and its two GRBM reads are `0xffffffff`. No `postboot` result exists in this experiment directory, and the saved thread's final item is the restart announcement. A read-only search of project logs/session files found no distinct “gfx nm” flash failure; that separate report is not present in this Debian snapshot. Thus the APCB BIOS write itself did not fail, while whether the machine rebooted and whether graphics initialized remain unrecorded here. No server or board files were changed.

Further checked the Debian host's live `/home/user` (separate from the older `/home/user` Codex snapshot on the mounted research SSD). It has no `.codex` session store; OpenCode/Antigravity log and state directories inspected were empty, and recent shell history only shows archival investigation commands. No distinct later Astra/GFX-NM attempt is preserved there either. Added `logs/debian-live-home-session-search-2026-12-15.md`. This narrows where the attempt may be logged but does not establish that it never happened.

### Dec 15 — re-read the Toshiba Astra session endings over the Tailscale proxy

Direct TCP/22 timed out, but the established `tailscale nc` proxy reached Debian. Confirmed the Toshiba SSD remains mounted Btrfs read-only, recursively listed its archived sessions, and re-read the final visible assistant messages of all three Dec 10 Astra child rollouts. They are the ABL marker, SMU `0x5d7b4`, and BC unlock-tool analyses; none records the reported GFX/NM flash. The newest saved session metadata is Dec 11. This confirms the archive coverage gap without disproving an unsaved attempt. No remote files or hardware were changed, and Gemini's directory was not accessed. Exact capture: `logs/toshiba-session-proxy-recheck-2026-12-15.md`.

Refreshed the current manifest after the documentation update. The first check exposed five stale hashes for recently edited research documents/logs; recomputed those entries and verified all 1,157 listed paths successfully. This validates the current manifest snapshot only, not an earlier version of those files.

### Dec 15 — rechecked the Toshiba HDD archive and the Dec 2 graphics flash transcript

Reconnected to Debian over its Tailscale SSH proxy and reconfirmed `/dev/sdc` is the TOSHIBA MQ01ABD032V USB HDD; `/dev/sdc3` remains Btrfs read-only (`ro,rescue=nologreplay`). Corrected the path used for this check: the archived project is under `/mnt/4700s-research-ro/home/user/ai-projects/amd-4700s-research`. Its `STATUS.md` records that C03 prep and framebuffer-gate values changed as requested but sampled graphics and aperture registers stayed `0xffffffff`; this is archived evidence, not a new hardware read. Parsed the visible messages in the Dec 2 Codex rollout: it records a completed write and independent byte-identical readback of the 11-byte `0x016A=1` APCB image, followed by a restart announcement, with no captured post-reboot result. Neither this transcript nor the project status names Astra's separate “GFX NM” attempt. The Gemini investigation folder was read-only inspected and untouched. A raw JSONL substring search can match opaque/base64 payloads, so such hits are not treated as conversation evidence. Details and limits: `logs/toshiba-hdd-session-recheck-2026-12-15.md`. No remote files or hardware were changed.

Current reachability check: a bounded Tailscale ping to the previously recorded 4700S peer `<TAILSCALE_IP>` timed out repeatedly. This only establishes that the peer is unreachable from this workstation now; it does not distinguish power-off, no network boot, or Tailscale service failure and supplies no hardware diagnostic. No SSH, register access, boot, or write was attempted. Logged in `logs/4700s-peer-reachability-2026-12-15.md`.

Refreshed the purchase comparison against Dec 15 OLX pages: a seller-described 16 GB 4700S kit remains listed at 500 lei; an 8 GB RX 580 is listed at 325 lei, another RX 580 at 400 lei with seller-advertised warranty, and a local RX 6600 at 900 lei. These remain unverified asks. Corrected stale report language that said no physical 4700S had been acquired; the owner has reported acquisition, but exact price/SKU/condition are not evidenced. Added the current market assessment to `PERFORMANCE_ANALYSIS.md`, `FINAL_REPORT.md`, and `SOURCES.md`; detail: `logs/market-refresh-2026-12-15.md`. The conclusion is unchanged for GPU recovery: price the onboard GPU at zero until shader and GPU-memory access are demonstrated.

### Dec 15 — identified the Debian archive as a Toshiba HDD

The owner clarified that the 4700S project files are on a Toshiba HDD. Read-only `lsblk`, `findmnt`, and sysfs inspection confirm Debian sees `/dev/sdc` as a TOSHIBA MQ01ABD drive of 298.1 GiB, connected over USB; `/dev/sdc3` is the project partition mounted Btrfs read-only with `rescue=nologreplay`. Earlier notes calling `/dev/sdc3` an SSD were wrong about the archive medium; this is separate from the 4700S and its internal boot disk. The available archive still ends Dec 11 and has no separate Astra GFX/NM flash-attempt record. Added the drive-identification correction and updated current summary wording. No archive file was changed, and no board, BC-250, or Gemini folder was touched. Evidence: `logs/debian-toshiba-hdd-identification-2026-12-15.md`.
### Dec 15 — traced the indirect call edge in C03 feature callbacks

Extended the bounded feature-callback call-closure scan through `callx8` sites. Twenty-one callback-direction entries across 11 feature indices reach one shared dynamic dispatcher at C03 body `0x1b78`. It loads its target from context `0xaa90+0x14`, which is zero in the archived PMFW body; the four exact literal references to that context show a `+0x18` setter and `+0x58` setter but no exact-base `+0x14` store. This narrows the hidden-callback hypothesis without closing computed aliases, runtime-installed state, or host/PSP writers; no evidence connects the target to GFX or cold-start initialization. Added a reusable scan and TSV plus limits in `logs/xtensa/c03-indirect-feature-callback-dispatch-audit-2026-12-15.md`. Static offline analysis only; no board, firmware, register, BC-250, Toshiba archive, or Gemini workspace was changed.

### Dec 15 — cross-checked C03 indirect callback infrastructure against BC-250 and releases

Compared the shared dispatcher, its adjacent dispatch/setter/default-stub functions and context across 4700S C03, stock 0.46.E, C06, C07, C0A, and BC-250 P5. All five function byte ranges and the 0x5c-byte context match exactly after pointer relocation. Every image has a null `+0x14` target, the same `+0x18` return stub, and the same four exact `l32r` context references. This supports generic SMU worker infrastructure, not a 4700S-specific graphics initializer; runtime/host writes and computed aliases remain untested. Added a reproducible release comparator and TSV; details are appended to the indirect-dispatch audit. Offline only; no hardware, firmware, Toshiba archive, BC-250 or Gemini workspace was changed.

Dec 15 follow-up: the “no Astra attempt” wording above applies only to a saved GFX/NM flash attempt. A deeper read-only query of the archived Codex SQLite found three Astra subagent analyses (ABL literals, SMU field `0x5d7b4`, and BC unlock-tool register) and the separate archived 1,024-dword host-SMN comparison. These analyses do not identify a CU fuse mask or document a flash. The `0x5d7b4` field remains uninterpreted with respect to CUs; it was zero on both boards in the captured comparison. The drive is a Toshiba HDD, not an SSD. See `logs/toshiba-hdd-session-recheck-2026-12-15.md` for exact paths, IDs and limits. Read-only inspection only.

Directly rechecked the relevant directory on the Toshiba HDD over read-only SSH: its saved `flashrom` log identifies the Winbond W25Q128.V and records a full 16 MiB BIOS write as VERIFIED. The independently acquired after-image has the same SHA-256 as the candidate; the two pre-write images match each other. This candidate changed an APCB selector to request an early BIOS graphics-mode service; it was not a standalone GPU NVM flash. The saved files still contain no post-restart 4700S result, so the boot effect is unknown. Captured baseline already showed two candidate graphics status reads as `0xffffffff`. Details in `logs/toshiba-hdd-session-recheck-2026-12-15.md`. HDD remained mounted read-only; no hardware was operated.

Correction after inspecting the target root subvolume on the same Toshiba HDD: a post-boot service output does exist at `/root/var/lib/amd4700s-gfxmode-check/postboot.log`. Its Dec 13 boot identifies `01:00.0` as `1002:13fe` (BC-250), and the probe safely stops with `unexpected_identity` before MMIO. The log therefore is not a same-board result for the Dec 11 4700S flash. Corrected the recheck note; the 4700S post-flash boot/current SPI state remain unknown. Evidence hashes and service guard are recorded in `logs/toshiba-hdd-session-recheck-2026-12-15.md` and the existing Dec 13 attribution reports. Read-only inspection only.

Re-read the Toshiba root's systemd journal with privileged read-only `journalctl`: the Dec 11 4700S boot ID `babdbe73ba094ff88df87d6411b21f54` explicitly records `sudo /usr/sbin/systemctl reboot` at 21:35:11 EET and a complete orderly OS shutdown ending at 21:35:30. `--list-boots` then shows no same-board Linux boot after it; the next recorded boot is Dec 13 and DMI/CPU/PCI identify that as the BC-250. This corrects the earlier statement that the reboot itself was unrecorded: it is absent from the Codex transcript but present in the system journal. This still does not show whether the 4700S reached POST/UEFI, booted another OS/media, or failed because of the APCB edit. Current SPI contents remain unknown. Details and limits: `logs/dec11-4700s-reboot-journal-crosscheck-2026-12-15.md`; Toshiba archive stayed read-only.

Fresh read-only BC-250 state sample at 16:15 EET confirms the same `1002:13fe`/24-CU topology, SMU 88.6.0, RADV GFX1013 enumeration, 512 MiB VRAM aperture and 14,750 MiB GTT. Current clocks were 500 MHz SCLK and 450 MHz MCLK; the existing SMU-based Cyan Skillfish governor is active with configured 500–2,000 MHz bounds. At this sample, GTT usage was 11.64 GB and host memory availability about 2.0 GiB. Debugfs SMU/GPU info is permission-denied to this user, so no direct SMU sensor values were collected. No workload, register write, service/config change, package install, or reboot occurred. Full snapshot and limits: `logs/live-bc250-current-state-recheck-2026-12-15.md`.

Inspected the saved 4700S underside photo and the Toshiba flashrom identification to prepare a safer future SPI-backup path. The pictured device is Winbond-marked, 8-lead SOIC; `25Q128JV...` looks more likely than JW in this photo, but the suffix is not confirmed. The archive's `W25Q128.V` flashrom label does not distinguish them: Winbond lists JV at 2.7–3.6 V and JW at 1.7–1.95 V. RP2040 pins have a 3.63 V IOVDD absolute maximum and IOVDD+0.5 V pin limit. An RP2040 may act as a serprog interface only after verifying the exact part, wiring, signal level and in-circuit isolation; a read-only clip is not automatically harmless because of back-powering/contention. No reader was connected and no hardware was touched. Added sources and handling constraints to `EXPERIMENT_PLAN.md`, `SOURCES.md`, and `logs/rp2040-4700s-spi-electrical-check-2026-12-15.md`.

Follow-up on the owner's report that Astra tried a GFX/NM flash: checked Debian's current `/home/user/.bash_history` and the Codex session archive on the Toshiba HDD. Corrected the inventory: one 926,728,610-byte top-level rollout and 28 dated JSONL session files under `2026/`, newest modified Dec 11. The three Dec 10 Astra subagent replies are offline analyses of ABL literals, an SMU field, and BC unlock-tool registers; they do not report a flash. Flash-related text in their inherited history refers to the earlier C03 BIOS write. Neither the inspected Astra replies nor the host shell history contains the later GFX/NM flash result the owner reports, so this is a logging gap rather than evidence the attempt did not occur. Recorded the scope and limits in `logs/toshiba-hdd-session-recheck-2026-12-15.md`. All access was read-only; no board, firmware, BC-250, or Gemini workspace was changed.

Also searched Debian's system journal read-only with sudo for logged `flashrom`, BIOS/SPI flash, and GFX/NM commands from Dec 10 onward. No matching flash attempt was logged; one matching entry was an earlier read-only journal query. Because journald is not a guaranteed process audit trail, this remains a limited negative result and does not disprove the reported attempt. Added the scope and caveat to the Toshiba recheck log. No hardware or firmware was touched.

Verified the local 16 MiB Dec 11 pre-write, candidate, and readback SHA-256 values, then added `scripts/compare_4700s_spi_dump.py` for future file-only comparison of a newly acquired full SPI dump against the saved pre-write board image, candidate/readback, older board dump, and public C03 updater image. Reproduced that the archived `after.bin` exactly matches both the candidate and independent readback, differs from pre-write at exactly 11 APCB-area bytes, and differs from the older dump/public updater in thousands/millions of bytes, reinforcing that those images are not interchangeable. Added exact results and limits to `logs/4700s-spi-readback-comparator-2026-12-15.md` and documented the command in `EXPERIMENT_PLAN.md`. The utility reads files only and writes no output; it does not identify current SPI contents or authorize a flash. No hardware, firmware, BC-250, or Gemini folder was touched.

Clarified the recovery distinction in `EXPERIMENT_PLAN.md`: the Dec 11 pre-write dump is the strongest known board-specific rollback reference because it was independently read twice immediately before the experiment, but it contains prior PEI edits/NVRAM and is not factory stock or proven as a restored recovery. The current SPI contents still need two fresh independent reads before any future restoration decision. No firmware or hardware was changed.

Correction to the previous entry: this is the Dec 7 AFU operation, not a post-Dec 11 write. The recovery record attributes USB `BEFORE.ROM` to Dec 6 `read1.bin` (SHA-256 `4b7f4ab7a8c415c78593e197e97de276fdc48096ffad577b2302b662cda454a3`), a board-specific prewrite capture reported to have booted Fedora; the USB copy was not itself hashed, and the image is not factory firmware. AFU reported completing erase/update/verify for Boot, Main, NVRAM and NCB. Dec 11's independent full-chip readback postdates and supersedes that AFU event as latest verified SPI state. No same-board post-Dec-11 boot result or newer readback is established. See the corrected AFU section in `logs/toshiba-hdd-session-recheck-2026-12-15.md` and the existing chronology audit.

Compared the board's Dec 6/7 `read1.bin` against the independently saved Dec 11 pre-write 4700S image. PSP inventory shows `read1` is SMU 0.46.E.0 / ABL 21.5.26.0, while Dec 11 pre-write is 0.46.D.0 / 21.4.7.0 and nearly matches the public C03 update; the 16 MiB files differ at 2,687,635 byte positions. The Dec 11 pre-write image is tied to a live 4700S Linux boot, so the C03-like version did boot before the later 11-byte APCB write. The Dec 7 AFU screen's `BEFORE.ROM` is attributed to `read1.bin`, but the USB file was never hashed and no post-AFU dump exists. The record therefore leaves an unexplained E-to-D firmware-generation change (or incomplete file attribution) before Dec 11; it does not identify which change caused the later boot issue. Added `logs/read1-to-dec11-firmware-generation-gap-2026-12-15.md` and a summary in `FINAL_REPORT.md`. Offline file/log review only; Tailscale ping to Debian succeeded, but OpenSSH TCP/22 timed out and Tailscale SSH stopped at host-key verification, so no new remote records were added. No board, flash, BC-250 or Gemini workspace was accessed or changed.

Captured a fresh read-only BC-250 reference sample at 17:44 EET. The system remains on `1002:13fe`/`amdgpu`, VBIOS `113-AMDRBN-003`, SMU initializes, and the kernel reports 24 active CUs across the 2×2×10 topology. Sysfs reports 512 MiB VRAM and 14,750 MiB GTT; selected SCLK is 500 MHz, MCLK 450 MHz, with about 1.79 GB host memory available. Mesa is 26.3.1 and kernel 7.3.6-ogc4.1. `gpu_busy_percent` is unsupported. No workload, register access, package/config/service change, reboot, or privileged read occurred. Appended the timestamped sample to `logs/live-bc250-current-state-recheck-2026-12-15.md`.
### Dec 15 — checked Debian agent-session locations for the reported GFX/NM flash

Read-only inspection of the Debian host's active `/home/user` found no Codex session directory; its `.opencode`, `.local/share`, and `.cache` yielded no conversation/session/log artifacts at the searched depth. The targeted shell-history matches for `flashrom` were prior inspection-script lines, not a graphics flash command. Reconfirmed that the Toshiba HDD is mounted read-only and its latest relevant project artifact remains the 16 MiB `c03-gfx-mode-request.bin` (SHA-256 `77ee050ec5d9c2edda2348b5446e31d973faa5ada26119aef9cf645e945fcfae`), already byte-audited as a BIOS/APCB request image rather than standalone GPU NVM. No record of Astra's separately reported GFX/NM attempt was found in the additional locations checked; this remains a logging gap, not evidence that the attempt did not occur. Exact scope and limitations: `logs/debian-agent-session-presence-check-2026-12-15.md`. The Toshiba archive and Gemini folder were not modified; no firmware or hardware was accessed for writing.

### Dec 15 — rechecked the local Codex session index for an Astra flash record

The local session index lists 14 saved rollouts, newest indexed Dec 13; targeted inspection of the active thread-history database finds the user's report that Astra tried and failed a GFX/NM flash but no distinct Astra command, output, or error. Debian is currently online on Tailscale, but a fresh key-only SSH check was denied, so this pass did not read remote data or retry a password. The earlier authenticated Debian/Toshiba read-only audits remain the available remote evidence. This corroborates the session-record gap without disproving the reported attempt; the Dec 11 BIOS/APCB flash remains a separate verified operation. Details: `logs/local-codex-session-index-recheck-2026-12-15.md`. No firmware, hardware, BC-250, or Gemini files were modified.

### Dec 15 — checked for later writes to the SMU secure-command gate

Enumerated all decoded `s32i` operations at displacement `0x64` in the five saved 4700S primary SMU listings, then resolved the relevant nearby literal bases against the matching binaries. The startup security sample writes the version-specific Q3 gate field at `0x1b059`; no second directly resolved absolute writer to that field appeared. Other `+0x64` stores resolve to different fixed objects, stack slots, or runtime pointers. No direct call to startup routine `0x1b024` appeared in the listings, but indirect dispatch and dynamic-pointer aliasing remain outside this check. This makes an immediate ordinary rewrite after a successful runtime zero somewhat less likely, without proving persistence or unlock. Exact scope and limitations: `logs/xtensa/q3-permission-field-rewrite-crosscheck-2026-12-15.md`. Static files only; no Ghidra (Java unavailable), mailbox, register, hardware, firmware, or Gemini access.

### Dec 15 — independently cross-checked Q3 gate references in Ghidra

Installed the isolated Temurin JDK 25 archive after verifying its published SHA-256, then queried the existing Ghidra databases in `-readOnly -noanalysis` mode. Across the board SMU and four 4700S update builds, Ghidra records one direct startup write at `0x1b059` and one dispatcher read at `0x0f02` for the version-specific `+0x64` Q3 context field. C03 decompilation shows initialization samples bit 19 from an SMN-backed word and the Q3 dispatcher uses the saved field in its command permission filter. This confirms the field is a secure-Q3 authorization gate, not a graphics power or CU mask, and independently supports the bounded direct-writer scan. Computed aliases, indirect calls and runtime changes remain outside the reference query; no live queue, hardware or firmware operation occurred. Logs and decompilation: `logs/xtensa/q3-gate-ghidra-crossrelease-2026-12-15.md`.

- 2026-12-15: Followed up the Toshiba transcript audit against this host's saved Dec 12–13 Codex rollouts. The Codex TUI session-list endpoint was unavailable; visible saved user/assistant text in those rollouts had no GFX/NM or GPU-flash mention. This remains a transcript-search limit, not proof no unsaved attempt occurred. Details: `logs/local-codex-session-followup-2026-12-15.md`.


### Dec 15 — fresh read-only BC-250 reference capture

Verified this Bazzite shell is the working BC-250 (`1002:13fe`) and collected PCI/sysfs, current kernel-log, driver, and Vulkan-enumeration evidence. AMDGPU reports 24 active CUs across 40 nominal positions and SMU firmware 88.6.0; Mesa 26.3.1 RADV enumerates `GFX1013` with `DISPLAY` unset. The capture records a 512 MiB VRAM aperture and about 14.4 GiB GTT, which are not bandwidth or large-allocation measurements. No compute workload, AMD-SMI query, register operation, firmware action, boot change, or reboot occurred. The current report supersedes the earlier note that no more live BC-250 queries were planned. Full details and caveats: `logs/bc250-reference-readonly-capture-2026-12-15.md`.

### Dec 15 — live Debian/Toshiba session inventory recheck

Reconnected to Debian through Tailscale's TCP proxy after direct port 22 timed out. The live host has no `/home/user/.codex/sessions`; the Toshiba Btrfs session archive remains mounted read-only and its latest rollout is still the Dec 2 project session modified Dec 11 21:35 EET, followed by the three Dec 10 Astra analyses. No persisted session for the reported GFX/NM attempt appeared. The 4700S Tailscale peer remains offline, so no current boot/SPI status is available. Remote operations were limited to `find`/`findmnt`; no hardware, firmware, or Gemini files were touched. Details and limits: `logs/live-debian-session-recheck-2026-12-15.md`.

Follow-up to the live Debian session check: searched the Toshiba archive's `ai-projects/amd-4700s-research` tree for files modified after Dec 11 21:35 EET; none were present. This found no alternate later flash-attempt note in that archived project tree, while leaving unsaved or elsewhere-stored evidence possible. Added scope to `logs/live-debian-session-recheck-2026-12-15.md`.

Repeated the saved-session check against the Debian host over the authorized Tailscale TCP proxy at 18:52 EET. The Toshiba archive still has no saved rollout newer than Dec 11 21:35 EET; the latest Astra child sessions are still Dec 10 static analyses and do not document the reported GFX/NM flash. The 4700S Tailscale peer is currently offline (last seen Dec 13 16:21 EET). Direct SSH times out, while proxy SSH works. Toshiba archive remained mounted read-only; Gemini's workspace and all hardware/firmware were left untouched. Details: `logs/toshiba-session-proxy-recheck-2026-12-15.md`.

Followed the secure-debug PSP service lead through the C0A literal pool. The DEBUG_UNLOCK F2/F3 calls in the inspected code read/write PSP-side `0x03xxxxxx` addresses (`0x032001d4`, `0x03010058`, `0x03200010`, `0x03200070`); the page-list pointer is a distinct runtime address `0x00055f90`, and the audited call sequence provides no evidence that F2/F3 fills that table. Community BC-250 PSP research describes F2/F3 as MMIO write/read helpers limited to `0x3*` addresses, while PSPReverse documents SVC4/5 separately as SMN map/unmap and leaves SVC1F undocumented. This narrows the speculative route but does not prove global PSP access impossible or resolve register meanings/table provenance. Static offline analysis only; no firmware or hardware touched. Details and cited sources: `logs/debug-unlock-psp-mmio-service-audit-2026-12-15.md`.

Reviewed a recent Linux CCP/PSP driver proposal after seeing that the live BC-250 capture has its PSP PCI function `1022:143e` unbound with memory decode disabled. The patch author reports PSP platform mailbox access works on BC-250, but TEE ring initialization times out and CCP version offset `0x100` reads all ones (no CCP engine). Current upstream source still lacks the proposed PCI ID. This is a potential future route for standard PSP mailbox inspection, not arbitrary PSP execution or a GPU wake method; no driver or BC-250 settings were changed. Evidence and scope: `logs/bc250-psp-linux-support-2026-12-15.md`, `LINUX_DRIVER_ANALYSIS.md`, and `SOURCES.md`.

Refined the open DEBUG_UNLOCK table-producer question: C0A calls undocumented PSP SVC `0x1f` with `r0=sp`, `r1=0x56488`, `r2=0x440`, after initializing global context at `0x55ff4` with a base pointer `0x56040`. The separate page-list pointer is `0x55f90` (0xb0 bytes before that base). The signed body does not populate that table before the service call, but SVC `0x1f` or earlier PSP runtime setup still could; the public SVC table gives no semantics. This is now the strongest remaining concrete lead for tracing provenance. No code ran and no hardware changed. Details: `logs/debug-unlock-psp-mmio-service-audit-2026-12-15.md`.

Cross-checked DEBUG_UNLOCK SVC `0x1f` callers in 4700S C0A, BC-250 P5, and the 4800S reference. All submit a 0x440-sized service request, a pointer derived at context base +0x448, and a stack output block; runtime page-list pointers differ (`0x55f90`, `0x55f86`, and `0x16e94` respectively) and are not serialized inside the signed body. This confirms a shared request shape but not service semantics or table provenance. The 4800S-only `0x0b` page gate maps through `0x09000000` and stores at `0x808/0x80c`, so it is not evidence that the `0x0100b00c/0x0100b034` BC wake pair is reachable. See `logs/debug-unlock-psp-mmio-service-audit-2026-12-15.md` and `disassembly/debug-unlock/page-gate-audit.txt`. Static analysis only.

### Dec 15 — session search correction: recovered the Dec 11 GFX-mode BIOS transaction

A broader search of tool events in the archived Dec 2 project rollout found the Dec 11 GFX-mode experiment. The prior broad wording that sessions had no GFX-related flash was incorrect: the transcript shows APCB key `0x016A=1`, a full 16 MiB flashrom write reported `VERIFIED`, and an independent full-chip readback byte-matched the candidate before a planned 4700S restart. This is a BIOS/APCB GFX-mode request, not a standalone GPU NVM flash. No same-board post-write boot result is preserved; the later Dec 13 postboot is identified as BC-250 and stopped at the probe identity guard. A distinct Astra “GFX/NM” attempt remains unlocated. Exact transcript/session and file evidence are documented in `logs/toshiba-session-proxy-recheck-2026-12-15.md` and `logs/gfxmode-apcb-flash-attribution-2026-12-14.md`. All new access was read-only; the Toshiba archive and Gemini workspace were not modified.

### Dec 15 — parsed all local saved Codex rollouts for the GFX/NM attempt

Parsed the 56 locally saved rollout JSONLs and searched only visible user/assistant messages for the reported GFX/NM flash, GPU NVM, and failure wording. The only hit is the AMD 4700S thread repeating the user's report and previous assistant summaries; no Astra command, target image, failure output, or readback appears. This corroborates the Toshiba archive gap but cannot rule out an unsaved or separately stored session. The live TUI listing endpoint still fails to connect. Search details and limits: `logs/codex-rollout-flash-search-2026-12-15.md`. Read-only transcript inspection only.

### Dec 15 — fresh Debian archive and peer-status recheck

Reconnected to Debian over Tailscale and re-listed the Toshiba session files. The archive remains Btrfs read-only, the newest project rollout remains modified Dec 11 21:35 EET, and the three Astra static-analysis rollouts remain Dec 10. Tailscale reports Debian online and the 4700S offline since Dec 13 16:21:49 UTC. The public community journal's separate Q3 `0x98` to `0x0900B100` SMU hang is explicitly attributed to that author, not to Astra's unrecorded attempt. Details: `logs/live-session-and-peer-recheck-2026-12-15.md`. Read-only inspection; no hardware or firmware changes.

### 2026-12-15 — PSP mapper candidate-page cross-check

- Rechecked the Toshiba/debian saved Codex session archive: no new saved GFX/NM flash result was present beyond the already logged Astra reports. The 4700S host was offline in the last remote check; no drive or session files were changed.
- Static-only follow-up on PSP TOS SVC 0x7d: the C0A range validator's visible exclusions do not reject small requests at candidate `0x0100b000` or `0x0900b000`; the mapper programs ARM page-table entries and invalidates the TLB. This is only a permissive-range observation. It does not prove correct GPU alias, MMIO attributes, caller availability, or that access wakes GC. The discovered DRIVER_ENTRIES caller remains fixed to the SMU mailbox and known IDs 0x03/0x10.
- Details and limits appended to `logs/driver-entries-analysis/target-pspsmc-mailbox-helper-2026-12-15.md`. No live hardware, register, BIOS, or Gemini directory touched.
- Attribute decoding refinement: TOS SVC 0x7d selects descriptor value 0x47f or 0xb3 based on its third argument. Under ARM short-descriptor rules, their effective memory types depend on inherited SCTLR.TRE and PRRR/NMRR state; this TOS listing does not establish those values. Thus candidate-page address translation is not evidence of a safe/usable GPU MMIO mapping. Added this caveat and the Arm architecture reference to the mapper analysis log.
- Broadened the signed `DRIVER_ENTRIES` SVC 0x7d census: 19 calls in 4700S C0A and 23 in BC P5, including independent dynamic/resource mappings and one fixed 0x1c400 mapping with stores through the returned VA. This shows more than the mailbox helper uses the generic mapper, but no external caller, GPU mapping or wake route was established. Added a literal-only scan utility/report for extracted PSP artifacts; its sole 4800S `0x0900b00c` hit is in an unclassified data region, not a resolved Ghidra instruction. Details: `logs/driver-entries-analysis/mapper-caller-census-2026-12-15.md`.
- Re-resolved the orphan 4800S SMU helper `0x27e58`: `0x177` is a timer wait, not a command; literals show the path conditionally reads state at `0x01108008` and unconditionally toggles local `0x0100b008`, then updates `0x01109dd8`. The function remains unreferenced and does not implement the BC `0x0100b00c/0x0100b034` handshake. Details appended to `logs/xtensa/4800s-smu-gfx-path-comparison-2026-12-14.md`.
- Traced SVC `0x1f` from AMD's public Cezanne TypeId `0x13` early-unlock payload through two Cezanne A/B Stage 2 dispatchers. Both versions accept the ID and validate/copy a 0x38-byte request block plus at most 0x440 bytes into PSP-resident destinations. The matching request shape in 4700S C0A supports a secure-debug plumbing interpretation; it provides no evidence that 4700S SVC `0x1f` is a GPU MMIO/wake primitive or produces the runtime page list. Stage-specific ABI differences remain unresolved. Route output and analysis: `logs/abl/czn-stage2-075-svc1f-route.json`, `logs/abl/czn-stage2-068-svc1f-route.json`, and `logs/abl/czn-stage2-svc1f-debugunlock-crosscheck-2026-12-15.md`. Static/offline only.

### Dec 15 — evening session inventory recheck

Rechecked local Codex rollout inventory and the Debian/Toshiba archive over the Tailscale proxy. The remote archive is still mounted Btrfs read-only and its latest session remains the Dec 2 project rollout modified Dec 11 21:35 EET, followed by three Dec 10 Astra analyses. No saved record for the separately reported GFX/NM attempt appeared. Local index still ends Dec 13; the active long-running 4700S thread uses a Nov 26 rollout filename, so its current file mtime must not be mistaken for a newly created session. The 4700S peer remains offline since Dec 13. Details: `logs/session-inventory-recheck-2026-12-15-evening.md`. Read-only inspection only; Gemini folder untouched.

### Dec 15 — traced Cezanne Stage 2 SVC 0x20

Decoded the `0x20` SVC used at the end of the Cezanne and 4700S C0A DEBUG_UNLOCK paths. The two public Cezanne Stage 2 versions validate a fixed `0x38` or historical `0x30` byte caller record and copy it to PSP-resident `0x11dc0`; both callers pass a stack-frame pointer near function exit. C0A has a similar final call shape, but its SVC handler/ABI remains unknown. This does not populate or explain the separate C0A page-list pointer `0x55f90` and provides no evidence of an SMN/GPU wake primitive. Exact static trace and limits: `logs/abl/czn-stage2-svc20-debugunlock-crosscheck-2026-12-15.md`. Offline analysis only; no hardware or firmware modified.

### Dec 15 — separated SVC 0x39 nonce from the DEBUG_UNLOCK page list

Static C0A tracing shows SVC `0x39` receives a stack buffer and length 4; successful output is stored at `0x55ff8`, immediately after context base `0x55ff4`. PSPReverse documents this interface as CCP TRNG random-byte generation, so a four-byte nonce is the best interpretation, not a returned pointer. Separately, the later loop reads 50 16-bit entries from `0x55f90` through `0x55ff3`, exactly adjacent to that context. The SVC39 output does not write those entries, and the C0A signed body shows no direct page-list stores before SVC `0x1f`. Two public Cezanne Stage 2 versions route SVC39 to unsupported status 9, underscoring that handler behavior is stage-specific and cannot be assumed for C0A. This narrows but does not resolve the table producer; SVC1f or earlier PSP/runtime setup remains open. Details: `logs/abl/debug-unlock-runtime-page-list-layout-svc39-2026-12-15.md`. Offline static analysis only.

### Dec 15 — located the DEBUG_UNLOCK page list inside the rebased ABL0 image

Mapped the C09/C0A/BC P5 page-list VAs through the independently derived ABL0 base `0x54100`. Their 7,952-byte ABL0 bodies map through `0x56010`; C0A and BC P5 are byte-identical. All 50 entries at each version's list address are `0xffff`, which the TypeId `0x13` list validator rejects and skips. These are empty lists if those image bytes persist until the routine runs; C0A/P5 DEBUG_UNLOCK and ABL0 code ranges overlap, so loader order and memory retention remain open. A second permission helper excludes page `0x0b` even if runtime code populates the list, so this signed paired-write path cannot reach the candidate GFX wake page. Reproducer and limits: `scripts/audit_debug_unlock_abl0_overlap.py`, `logs/debug-unlock-abl0-runtime-overlap-2026-12-15.md`. Offline files only; no payload execution or hardware/firmware changes.

### Dec 15 — ABL0 padding comparison across nine images

Correction to the page-list interpretation. The longest continuous FF runs in extracted/psp/abl0-matrix/*.bin occupy [0x2f4,0xf04) for C03/C06/C07/C08 and P2/P3, [0x308,0x1f00) for C09, and [0x43c,0x1f00) for C0A and P5. The first group shares an identical complete ABL0 across platforms, as does the last pair. Each run extends to a short zero trailer. Treat the overlap as padding in a separate image. No runtime permission list was observed. This pattern cannot distinguish working graphics from disabled graphics. Prioritize differences in normal GPU initialization over this shared feature.

### ABL1 memory configuration diagnostics

Across extracted/psp/abl-full the BC P2, P3 and P5 bodies each contain 42 [MEM_CONF] markers. All six 4700S bodies lack that prefix. The UMA framebuffer size diagnostic starts at body offset 0x7f5d in P2/P3 and 0x8101 in P5. The same group covers clock and timing overrides. Both C0A and P5 ABL3 contain a UMA size diagnostic. The ABL1 difference may reflect board settings or logging. It does not establish missing UMA support or GPU activation. See logs/abl/memory-config-strings.tsv. Next compare the source of the logged size with the ABL3 allocation input.

### BC P5 memory settings trace

See GPU_STARTUP_PLAN.md for the staged investigation and disassembly. The UMA halfword ends a 22-byte checksummed record. A halfword-aligned scan of all ten extracted/psp/abl-all-full bodies found zero direct Thumb LDRH.W immediate +0x52a encodings (Bn F8 2A x5). Copies, shifted base pointers, other access widths and indirect consumers remain unresolved.

ABL3 follow-up in GPU_STARTUP_PLAN.md and logs/abl/uma-override-trace.txt resolves BC P5 size reread, bounds, alignment and copy direction. C0A lacks the corresponding inline override. Actual reservation remains open. Offline only.

## UMA sizing and the observed driver failure

The [ABL3 trace](logs/abl/uma-override-trace.txt) shows matching logic in C0A and P5. Structure byte +0x0f chooses the path at 0xd524 / 0xe27c. The high path halves the unsigned 64-bit candidate until it is at most the r11:r10 limit. The low path halves while the candidate is greater than or equal to r6:r5. Equality therefore behaves differently. Both paths compare the selected bytes with the +0x18 request shifted left 20 at 0xd588 / 0xe2e0. The source of those limits and final publication of the map still need tracing.

The [512 MiB snapshot](logs/ssd-evidence/uma512-postboot-live-snapshot-2026-12-06.txt) independently records a reserved interval of 0x450000000 through 0x46fffffff, PCI 1002:13fd and the AMDGPU invalid IP discovery binary signature in one boot. The [experiment report](logs/ssd-evidence/uma512-experiment-result-and-restore-2026-12-06.md) records 256 MiB before and after at 0x460000000 through the same endpoint. The restore snapshot was unavailable locally in this pass. These measurements do not identify the exact running ABL3 build. Both reported sizes leave the top address unchanged, so any lookup at a fixed distance below that endpoint samples the same address. Actual driver source selection must be checked separately. Increasing the reservation alone has already failed to advance discovery. Prioritize the discovery data source and GPU hub readiness before CU masks.

## C03 discovery and headless descriptor audit

[Trace reconstruction](logs/abl/discovery-read-reconstruction.txt) via scripts/trace_discovery_reads.py. Two archived C03 reads each returned 10,240 bytes of FF. The selector capture covers all 2,560 consecutive dwords starting at GPU offset 0x0fff0000 for 256 MiB. The read-only event capture agrees on data but contains no selectors. The 512 MiB snapshot lacks this trace. The Dec 5 UEFI report records first word 0x62bd4735 at physical 0x46fff0000. Separate boots and access paths preclude equating those addresses or inferring defective RAM. A bad signature alone cannot establish what the 512 MiB read returned.

The archived bc250-headless-ipd.bin and bc250-reference-ipd.bin differ only at offsets 8 and 14 decimal (checksums) and 0x143 (DMU harvest flag 1 versus 0). Both parse with 38 records, IPDS version 2 and GC 10.1.3. In sources/linux-6.19.10/amdgpu_discovery.c lines 1584–1599, this combination enters the older branch. Only selected revisions of 731e, 7340 and 7360 call the per-IP harvest reader. With 13fd or 13fe the branch skips both readers. The quirk at line 386 requires GC 10.3.2. Consequently the changed flag alone cannot set the DMU harvest mask through that function. Do not treat the filename as proof display was suppressed. This conclusion is conditional on the archived source and IDs. A custom driver may differ. The original C03 stock failure occurs before this decision.

Next compare the archived experimental driver source and actual probe logs for independent display suppression and the first subsequent hardware failure. No live operations.

## Driver checkpoint after supplying a GPU profile

The [December 6 Cyan2 journal](logs/physical-comparison-dec08/cyan2-headless-retry-kernel-2026-12-06.txt) lists seven blocks at lines 9–15 with no display or virtual display block. The archive does not establish which switch suppressed display. In 6.19.10, amdgpu_discovery_set_display_ip_blocks checks virtual display first and amdgpu_device_has_dc_support next. DC build settings, the dc parameter and the harvest mask matter. The journal alone cannot assign causality to the donor DMU bit.

The first fatal failure in this probe was GMC software setup. Line 19 gives 256 MiB at 0xffffff000000 through 0x100000effffff. The write-combining reservation failed and GMC returned -22. The [separate legacy probe](logs/physical-comparison-dec08/cyan-legacy-gmc-preflight-result-2026-12-06.md) reported the same interval and aperture base 0xffffffff000000. Its deliberate stop was -ENODEV. Keep these probes separate.

The archived upstream 6.19.10 gmc_v10_0.c lines 670–684 and 713–722 and gfxhub_v2_0.c lines 105–118 distinguish three quantities.

* NBIO reports capacity. Correct capacity alone says nothing about address translation.
* GPU VRAM location uses the masked FB_LOCATION_BASE shifted left 24 plus a node offset. Assuming zero node offset, the observed base implies 0xffffff after masking. Upper raw bits cannot be recovered.
* On the x86 APU path without passthrough the CPU aperture replaces the initial BAR0 resource address with FB_OFFSET shifted left 24. The legacy aperture implies 0xffffffff. Enlarging BAR0 alone cannot correct this selected value.

The [probe order audit](logs/debian-ssd-export-2026-12-15/live-bios/cyan2-probe-init-order.txt) places this failure before GMC hardware setup and the later graphics engine callbacks. A meaningful improvement requires plausible independent location and offset readings, successful memory manager setup and an actual completed GPU command. Neither profile measured shader health.

## Distinguishing CPU reservation, GPU mapping and discovery data

[Reconstruction](logs/abl/hub-window-comparison.txt) from scripts/compare_hub_windows.py uses the BC segment 0 dword base and GC 10.1 offsets. Independent BC ATOM slot 22 references the same base/top dwords. The three resulting byte offsets agree with the archived BC MMHUB values. This supports the BC interpretation but leaves the 4700S segment assumption open.

The paired snapshot puts the physical end exclusive at 0x470000000 on both boards using offset plus capacity. BC's base through top spans 512 MiB. On 4700S the nominal base through top spans 18176 MiB, exactly 71 times the reported 256 MiB. Only offset through top spans 256 MiB. This is consistent with a physical reservation and incomplete GPU mapping. The 18176 MiB figure is a failed consistency check, never usable memory. ATOM slot 22 applied to 256 MiB predicts a different top. There is no evidence this table ran on 4700S.

Under logs/debian-ssd-export-2026-12-15/live-bios the C03 post-preparation discovery span records 3215 non-FF CPU bytes and zero non-FF PCI bytes. The PCI hash matches both reconstructed driver streams. All FF is common and cannot identify a boot. The separate direct-header-pair JSONL lacks a boot ID. Its middle sample has ATOM bytes 00 04 01 0b but discovery bytes 3f ff ff ff, inconsistent with the reference signature. The GFXHUB comparison with boot ID 64d5f970-cede-4794-8b95-3bb60bc580e7 independently shows that same ATOM transition while both candidate GC fields stay all ones. These two observations establish separate failure criteria. Readable framebuffer data does not establish a valid discovery descriptor or functioning graphics registers. No indexed read during that middle state is established.

## Pending user result and startup milestones

The user reports a proposed method based on BC-250 reference work. It has not been tried on the 4700S. No change in firmware behavior, hardware access or CU availability is established. Keep any future result separate from the archived December probes.

Correction to checkpoint 6 based on sources/linux-v7.3.6/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c. This reference describes a possible later path. The historical 6.19.10 probes stopped earlier.

1. Hardware initialization at line 7491 calls constants initialization before RLC and command processor resume. At 5350 Linux collects CU topology. Each active WGP contributes two CU bits in the helper preceding 10121. A reported pair does not establish that either CU works.
2. Command processor resume at 7237 brings up the kernel interface queue and compute queues, then graphics rings. It checks configured graphics rings before compute rings. A graphics ring failure can interrupt this path even without a monitor.
3. The ring check at 4033 observes a scratch register change. The indirect buffer check at 4071 submits WRITE_DATA, waits on a fence and checks memory. Neither dispatches a compute shader.
4. The archived live-bc250-2026-11-27/vulkan-radv.txt identifies BC-250 RADV GFX1013 at line 145 and one graphics/compute queue with presentation unavailable at 1083–1086. For a future 4700S result, associate the queue with its physical device and require verified shader output before claiming compute recovery. A single correct dispatch cannot certify every reported CU.

## BC-250 firmware and queue baseline

The [AMD SMI capture](logs/live-bc250-2026-11-27-refresh/amd-smi-firmware.txt) reports CE 37, PFP 148, ME 99, MEC1 and MEC2 144, RLC 13, SDMA0 and SDMA1 52 and PM 00.88.06.00. The [kernel capture](logs/live-bc250-2026-11-27-refresh/kernel-gpu.txt) reports matching SMU interface versions 8, firmware 88.6.0 and successful SMU initialization. Two SDMA0 fence fallback messages precede assignments for one graphics ring, eight compute rings, one kernel interface queue and two SDMA rings. A fallback warning alone is insufficient to identify a terminal failure. Eight driver compute rings are distinct from the single compute-capable queue exposed in the archived RADV capture.

An ordering correction matters for interpreting the 4700S probe. Linux 6.19.10 amdgpu_device.c invokes early_init callbacks at 2895 via the call at 4739, before ip_init at 4887. The v7.3.6 gfx_v10_0.c early callback returns init_microcode at 7867. On the ordinary physical path at 4205–4288, PFP, ME, CE, RLC and MEC request errors propagate. MEC2 request failure is explicitly cleared. This distinguishes required files from the six declared dependencies. Acquiring firmware files can precede GMC failure. Actual execution of that microcode and successful GPU commands require separate evidence. Exact experimental module behavior remains unverified. These BC versions are comparison values, never a compatibility requirement for the 4700S.
