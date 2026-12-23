# Round 48 · 4700S PSP readiness

Two 13fd probes reached the Trusted OS readiness wait. Both timed out with a final read of 0xffffffff. The probe with verified framebuffer geometry stopped before that wait. There is no captured run combining verified geometry, a populated PSP firmware buffer and a successful readiness check.

[Kernel excerpts](round48-journal.txt) · [Journal filter](round48-journal.py) · [Diagnostic patch](round48.patch) · [Build log](round48-build.log)

## Probe history

The journal query covered 66 retained boots. The filter groups records between modesetting and probe completion, requires the 13fd identity plus the PSP block label, and preserves selected lines only. Times are seconds since boot. The December 6 report used in Round 47 concerned a separate boot.

| Boot prefix and time | Memory layout | Last established stage |
|---|---|---|
| 703b2bc8 at 135.58 | VRAM starts at zero | GMC software initialization failed |
| 703b2bc8 at 467.14 | GART table 0xfe00000 | MP0 wait timed out before ring creation |
| 1ea8f9c7 at 1352.23 | GART table 0xfe00000 | Same timeout |
| b3d57298 at 2591.28 | Verified FB 0x460–0x46f, GART table 0x46fe00000 | GFX and SDMA disabled. Firmware buffer absent, probe returned -12 |

The second timeout in each older attempt is cleanup. psp_v11_0_8.c:132–144 calls ring_stop from ring_destroy. Count two failed readiness attempts. The source checks readiness before passing the ring address, so the old GART placement complicates comparisons but cannot directly explain an address rejection at this wait. The old logger at amdgpu_psp.c:580–609 reports only the last sample. Neither attempt proves a PSP command rejection.

## What -12 means here

amdgpu_device.c:3260 calls amdgpu_ucode_create_bo before firmware loading. amdgpu_ucode.c:1114–1131 ignores the allocator return and maps a missing object to -ENOMEM. amdgpu_object.c:247–250 and 337–352 return success with no object for zero bytes. GFX and SDMA normally contribute aligned bytes through amdgpu_gfx.c:1410–1416 and amdgpu_sdma.c:272–297. Cyan's table in ../pm/swsmu/smu11/cyan_skillfish_ppt.c:576–599 omits init_microcode, which ../pm/swsmu/smu_internal.h:30–33 treats as success. A zero-byte request is the leading explanation. The historical log lacks the size and actual allocator return.

## Address validation

../include/cyan_skillfish_ip_offset.h:423 and logs/live-bios/bc250-ipd-cyan-legacy-base-comparison-2026-12-05.tsv agree on MP0 segment zero 0x16000. ../include/asic_reg/mp/mp_11_0_8_offset.h:92–93 adds 0x80 dwords, giving 0x16080 or BAR5 byte 0x58200. Both maps are Cyan references. The 4700S archive logs/live-bios/cyan-tmr-scratch-live-read-2026-12-05.md reports 0x80000000 at byte 0x58184 on a separate boot. That was discovery mailbox 33. Its response cannot establish graphics mailbox 64 readiness.

## Decision tree

- Zero size, ret=0, present=0 confirms the empty staging path. Use the normal graphics firmware registration path for a meaningful loader comparison. A dummy buffer would obscure missing firmware.
- Nonzero size and negative ret localizes the failure to allocation. Capture the underlying errno before attributing it to PSP.
- With a populated buffer check pfp=1, no_hw_access=0 and the register index. The wait immediately after before-ready is the readiness test. Later waits on the same register include ring response and cleanup.
- If ones equals polls, the entire sampled wait returned all ones. Establish address validity and same-stage MP0 accessibility before inferring firmware policy. Mixed values indicate a transition. A stable readable value failing the mask is a separate branch.
- If readiness matches, require successful ring completion and a PFP fence before evaluating firmware status. A timeout leaves response bytes unreliable. Some bare-metal firmware statuses are warnings per amdgpu_psp.c:739–766. No successful submission alone proves CU execution.

The patch logs existing reads and results on 13fd. It adds no MMIO operations or firmware commands and preserves the existing return paths. Apply relative to the amdgpu source directory. The isolated build uses the cached Round 44 driver including its existing experimental behavior. Loading it would perform the driver's normal and experimental writes. No module insert, firmware change or board test was performed.
