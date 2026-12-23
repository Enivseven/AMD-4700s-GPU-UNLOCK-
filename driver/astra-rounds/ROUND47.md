# Round 47 · Who starts graphics on the BC-250?

**The working reference uses a driver-initiated PSP path.** The 4700S PRIME timeout belongs to the direct loader. The highest-value unresolved question is whether the physical 4700S makes the PSP graphics service available to Linux. No pre-bind GC snapshot was found. The logs cannot establish who first programmed fabric credits or whether PFP was running before Linux.

## Evidence by stage

The research archive's logs/live-bc250-2026-11-27-refresh/kernel-gpu.txt lines 11–24 show 13fe, PSP 11.0.8, SMU, GFX, and an ATOM BIOS from ACPI VFCT. Lines 37–40 show GART, a 4 MiB PSP TMR reservation and SMU 0x00580600. Lines 112–127 show 24 active CUs, rings and DRM registration. The independent logs/live-bios/same-fedora-board-driver-comparison.txt lines 1–17 show the same PSP block and TMR on Fedora 6.19.10. Identify the board by CPU and PCI ID. The 13fd boot at lines 18 onward fails discovery. The VFCT establishes a firmware handoff. The TMR is a driver reservation. Neither timestamps a CP fetch. The zero SOS version in logs/live-bios/bc250-amdgpu-firmware-info-live-2026-12-06.txt does not establish an absent Trusted OS.

Source locations refer to the local compile-check/source/drivers/gpu/drm/amd/amdgpu tree. The saved journals are observations and the call sequence below is inferred from this source, without a per-command trace on the working machine.

| Stage | Source and conclusion |
|---|---|
| Path selection | amdgpu_drv.c:164,2187 and amdgpu_device.c:2100–2104,2176 classify 13fe as Cyan2. amdgpu_ucode.c:563–574 selects PSP with the default nonzero parameter. amdgpu_discovery.c:3207–3227 registers PSP under that condition. The 13fd experimental profile sets a flag later at 2975–2985 under IP discovery. It does not turn the PCI device into 13fe. |
| Host firmware | gfx_v10_0.c:4225–4230 requests the PFP blob. amdgpu_gfx.c:1410–1416 registers the image for PSP loading. |
| PSP readiness | amdgpu_psp.c:235–243 selects 11.0.8 for Cyan2 with autoload_supported and boot_time_tmr false. psp_v11_0_8.c:97–104 waits for Trusted OS readiness before normal ring creation. amdgpu_psp.h:55–56 and psp_gfx_if.h:29–32,84 give the predicate (C2PMSG_64 & 0x8000ffff) == 0x80000000. Interpret only at that wait on verified MP0 mapping. An all-ones value fails this predicate. |
| Command submission | amdgpu_psp.c:3202–3226 → 3111–3135 → 2488–2588 and 3046–3095. After ring startup the driver iterates eligible images. Lines 2682–2684, 2911–2938 and 3002–3028 map CP_PFP to GFX_FW_TYPE_CP_PFP and submit LOAD_IP_FW for a populated eligible image. No special PFP exclusion appears. PSP autoload being false still permits individual commands. |
| Direct path | gfx_v10_0.c:8857–8866 → 7819–7830 → 7523 onward leads to the local PRIME diagnostic at 7315. This timeout cannot be counted as a rejected PSP command. A PSP initialization error changes load_type to DIRECT **and returns -EINVAL** at amdgpu_psp.c:3222–3226. There is no successful retry in that function. |

The earlier 4700S PSP-profile retry stopped inside GMC software initialization with an invalid aperture (logs/live-bios/cyan2-headless-retry-result-2026-12-06.md). That run proves neither success nor failure of the readiness check. The profile's MP0 version came from the donor table.

## Version-matched firmware check

[Checked offsets and hashes](round47-reference.tsv) · [Offline verifier](round47-check.py). Run python3 ~/4700s-astra-brief/round47-check.py from the research root. It validates four component extents against each image, locates a unique queue-table candidate and checks target entry prologues. The P2 and P3 type-8 files are byte-identical. Their 0.58.6.0 matches the reported version, which does not identify a unique BIOS. P5 is 0.58.7.1.

| PMFW body | Queue table | Q0 0x0e | Q0 0x18 | Q0 0x1e | Q2 5 |
|---|---|---|---|---|---|
| BC P2/P3 | 0x7a8c | 0x2b0c0 | 0x2b1d0 | 0x2b350 | 0x1da78 |
| BC P5 | 0x7a94 | 0x2b400 | 0x2b510 | 0x2b690 | 0x1dc58 |
| Physical 4700S | See Round 46 | null | null | null | 0x1d408 |

This confirms the slot difference across both BC versions. P5 semantics were analyzed separately. A nonzero entry does not prove a call at boot. SMU Q0 and PSP LOAD_IP_FW are separate interfaces.

The [directory inventory](round46-directory.tsv) shows C03 lacks primary types 2 and 0x28. Physical stock, C06, C07 and C0A contain both Trusted OS and DRIVER_ENTRIES. Physical versions are 0.20.0.9, P2/P3 0.1C.0.2. Presence alone does not establish service readiness. The P5 type-0x20 entry starts at SPI 0x981900 and the payload at 0x981a00.

## Next decision

1. Recover or capture the earliest normal driver log with the initial load type, actual IP provenance and first failed stage. Stop at invalid geometry or inaccessible MP0. A borrowed IP version is insufficient to validate register addressing.
2. If DIRECT was selected, the test gives no PSP service verdict. If PSP was selected but GMC failed first, resolve that earlier failure before interpreting readiness.
3. At a genuine PSP startup, distinguish the existing Trusted OS wait, ring completion, TMR setup and the first failed firmware command. A timeout before ring creation gives no evidence about PFP acceptance. A command failure needs its image ID and returned status. A successful PFP submission followed by stalled CP shifts attention to actual fetch and memory readiness.
4. Only a separate pre-bind reference capture can establish early GC state. Preserve the running board. No BIOS edit, cross-board component swap or signing conclusion follows from this evidence.
