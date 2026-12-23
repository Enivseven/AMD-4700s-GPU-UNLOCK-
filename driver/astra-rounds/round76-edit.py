from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round75-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
def sub(a,c):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,c)
sub('static bool atom75_enabled(void)', '''static bool prime_ring_trial;
module_param_named(prime_ring_trial, prime_ring_trial, bool, 0444);
MODULE_PARM_DESC(prime_ring_trial, "4700S: keep TCC enabled through one graphics ring and writeback test");
static bool atom75_enabled(void)''')
sub('	user_after = RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE);\n	WREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE, hw);','''	user_after = RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE);
	/* Round 75 deliberately returns -ECANCELED on successful PRIME.
	 * Require hardware completion too. The outer trial owns restoration. */
	if (prime_ring_trial && atom75_enabled() && run && prime_rc == -ECANCELED &&
	    after == target && !user_after) {
		u32 op = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);

		if (op != U32_MAX && (op & CP_PFP_IC_OP_CNTL__ICACHE_PRIMED_MASK)) {
			dev_info(adev->dev, "4700S prime: ring76 PRIME confirmed op=%#x tcc=%#x\\n", op, after);
			return 0;
		}
	}
	WREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE, hw);''')
sub('static void gfx_v10_0_cp_enable(struct amdgpu_device *adev, bool enable)\n{', (b/'round76-wrapper.c').read_text()+'static void gfx_v10_0_cp_enable(struct amdgpu_device *adev, bool enable)\n{')
sub('	r = gfx_v10_0_cp_resume(adev);\n	if (r)', '''	if (prime_ring_trial && adev->pdev->device == 0x13fd)
		return gfx10_13fd_ring_trial(adev);
	r = gfx_v10_0_cp_resume(adev);
	if (r)''')
sub('	WREG32(scratch, 0xCAFEDEAD);\n	r = amdgpu_ring_alloc(ring, 3);','''	WREG32(scratch, 0xCAFEDEAD);
	if (adev->pdev->device == 0x13fd && RREG32(scratch) != 0xCAFEDEAD)
		return -EIO;
	r = amdgpu_ring_alloc(ring, 3);''')
Path('gfx_v10_0.c').write_text(s)
