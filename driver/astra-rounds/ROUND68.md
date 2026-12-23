# Round 68 · MMHUB framebuffer range

[Paired reads](round68-local.txt) · [Context reads](round68-contexts.txt) · [Reader](round68-contexts.py) · [Patch against Round 67](round68.patch) · [Harness](round68-test.py) · [Results](round68-tests.txt) · [Build](round68-build.log) · [Hashes](round68.sha256)

The GPU is still unbound on boot afdcb1f3. Three samples each of two passive captures agree on the MMHUB registers. The second capture also shows all 16 MMVM context control registers at 0x007ffe80 with enable bit 0 clear. GFXHUB controls returned all ones in both captures. No register was changed.

| Absolute dword | Register | Live 13fd | Working 13fe archive |
|---|---|---|---|
| 0x1a857 | MMHUB FB offset | 0x460 | 0x450 |
| 0x1a86c | MMHUB FB base | 0 | 0xf400 |
| 0x1a86d | MMHUB FB top | 0x46f | 0xf41f |

Reference data comes from logs/live-bios/paired-mmhub-gfxhub-fb-readonly.json in the research tree. That capture has matching base, top and offset across hubs on 13fe. In [ATOM slot 22](round55-atom.tsv), +0xa688–0xa698 sets the same base at GC and MMHUB and +0xa6ab–0xa6b8 mirrors the top. The BC GPU-visible base differs from its physical offset. The 4700S driver uses an identity mapping for its 256 MiB carveout.

Under the 16 MiB FB unit interpretation the live MMHUB range is 0–0x46fffffff. It includes the driver's GART interval 0–0x1fffffff. This shows an address range overlap in the unbound state. No capture establishes decoder priority or whether the same values persist on a powered run. The issue could affect MMHUB clients. It cannot explain the earlier failure to read GC by itself.

## Driver change

gmc_v10_0.c selects mmhub_v2_0 for 2.0.3 and verifies the GART root before calling the GFXHUB and MMHUB enable callbacks in order. mmhub_v2_0.c previously set the system aperture but left the framebuffer base untouched. The optional mmhub_13fd_sync_fb parameter defaults off. The new helper requires a physical 13fd, the expected IP versions and offsets, the verified UMA and GART geometry, matching GFXHUB base/top/offset, matching MMHUB top/offset and an MMHUB base of zero. It checks all 16 disabled contexts and rechecks both bases before one base write and readback. A matching base needs no write. A mismatch stops MMHUB initialization. No aperture, offset or top changes were added. There is no automatic rollback after a successful base write. A failed readback aborts without another write.

The compiled C harness used actual header offsets and the saved context sample. It tested both disabled and invalid states, all 16 active and all 16 unavailable contexts individually, failed readback and repeat execution. The patch recreated the build input and the module linked for 6.19.10-300.fc44.x86_64. The build had a compiler version warning and skipped BTF without vmlinux. The new module has not been loaded. The current hardware state fails the prerequisite for the change.

## Earlier initialization

gfx_v10_0_early_init and sdma_v5_0_early_init request host firmware and set driver callbacks. The 10.1.3 branch in nv.c:871–876 clears both power and clock gating capability masks. gfx_v10_0_set_powergating_state has no 10.1.3 case and cyan_skillfish_ppt.c lacks a mapped GFXOFF request. This source audit gives no evidence that simply enabling those two early callbacks would power the core. The immediately preceding diagnostic module stays loaded with zero bindings.
