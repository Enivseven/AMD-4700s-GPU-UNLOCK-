# Round 104 · SE0 SA0 CU0 request and gating observations

Use [Round 102](ROUND102.md) as the baseline. [Round 103](ROUND103.md) is a separate, unrun no-store experiment. [Round 104](round104.patch) retains all four stores, disjoint outputs and the midpoint fence. It requests SE0=1 SE1=0 in the diagnostic queue descriptor and in each dispatch. Reject completed outputs reporting another SE, SA, WGP or SIMD above 1. This is a conservative placement check. Individual CU affinity is experimental because amdkfd/kfd_mqd_manager.c:105–107 normally allocates GC10 CUs in pairs. COMPUTE_PGM_RSRC1=0xc0000 leaves WGP_MODE (0x20000000) clear. A launch failure with an odd mask could reflect unsupported selection.

## Read-only gating observations

Source references are relative to the Round 102 amd driver tree. See include/asic_reg/gc/gc_10_1_0_offset.h and gc_10_1_0_sh_mask.h.

- SPI_PG_ENABLE_STATIC_WGP_MASK is segment 0 offset 0x1277, low 16 bits (mask header line 8680). Sample views SE0 SA0, SE0 SA1, SE1 SA0, SE1 SA1 under grbm_idx_mutex. Restore the prior selector. Identical values do not prove banking. The mask alone does not establish active gating.
- RLC_PG_CNTL offset 0x4c43. At 0x800000 the global, dynamic WGP, static WGP and pipeline enable bits 0, 2, 3 and 4 are clear. Bit 23 is in a reserved header field but amdgpu/gfx_v10_0.c:5590–5609 explicitly uses it to suppress RLC–SMU handshakes and disable GFXOFF.
- RLC_CGTT_MGCG_OVERRIDE offset 0x4c48. The disable path sets override bits and the enable path clears them (gfx_v10_0.c:11524–11563). An all-ones value has those bits set but may also indicate an unavailable register. No blind write. No matching BC-250 snapshot was found in the local reference text files.

Previous values were early init samples. Capture baseline and post-dispatch samples, supply no gating writes and correlate with HW_ID and fence results. If the first dispatch fails, compare SE0=3 SE1=0 before inferring CU damage. If two dispatches report the same placement and complete, extend repeatability testing. A later timeout leaves unknown placement for the failed wave. Compare the independent no-store control and then cache maintenance or gating in separate trials. Stop on unconfirmed queue shutdown.

## Hardware result

[Round 104](round104-run.log) on boot [REDACTED_UUID]. Both jobs completed in seven polls. The second returned 0x47009700 through 0x4700971f. XOR with expected values gives HW_ID1 0x200, corresponding to SE0 SA0 WGP0 SIMD2. All 32 were consistent. The validator excluded SIMD2, producing outside=32 and -5. KCQ unmap and KIQ shutdown completed, CPC idle and TCC restored. This was a placement validation failure, not a hardware timeout.

At baseline and after each job, RLC_PG_CNTL=0x800000, MGCG=0xffffffff, SPI static masks=0xffff across the four views. No change was observed. Static WGP gating enable was clear. This cannot exclude transient state changes. A single physical CU lock is unverified.
