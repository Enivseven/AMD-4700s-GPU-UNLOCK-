from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
a=s.index('static int gfx_v10_0_cp_gfx_start(struct amdgpu_device *adev)\n{')
s=s[:a]+'''static bool prime_scratch_first;
module_param_named(prime_scratch_first, prime_scratch_first, bool, 0444);
MODULE_PARM_DESC(prime_scratch_first, "4700S: add scratch packet before the graphics clear-state stream");

static void gfx10_13fd_ring_snapshot(struct amdgpu_device *adev, const char *phase, int rc)
{
	struct amdgpu_ring *ring = &adev->gfx.gfx_ring[0];

	dev_info(adev->dev, "4700S prime: ring77 %s rc=%d scratch=%#x sw=%#llx hw=%#x/%#x cp=%#x cpf=%#x pc=%#x/%#x/%#x ic=%#x/%#x/%#x fault=%#x\\n",
		 phase, rc, RREG32_SOC15(GC, 0, mmSCRATCH_REG0),
		 (unsigned long long)ring->wptr,
		 RREG32_SOC15(GC, 0, mmCP_RB0_WPTR), RREG32_SOC15(GC, 0, mmCP_RB0_RPTR),
		 RREG32_SOC15(GC, 0, mmCP_STAT), RREG32_SOC15(GC, 0, mmCP_CPF_STATUS),
		 RREG32_SOC15(GC, 0, mmCP_PFP_INSTR_PNTR), RREG32_SOC15(GC, 0, mmCP_ME_INSTR_PNTR),
		 RREG32_SOC15(GC, 0, mmCP_CE_INSTR_PNTR), RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL),
		 RREG32_SOC15(GC, 0, mmCP_ME_IC_OP_CNTL), RREG32_SOC15(GC, 0, mmCP_CE_IC_OP_CNTL),
		 RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS));
}

'''+s[a:]
a=s.index('	r = amdgpu_ring_alloc(ring, gfx_v10_0_get_csb_size',a)
s=s[:a]+'''	if (prime_scratch_first && prime_ring_trial && atom75_enabled() &&
	    gfx10_atom_trace_enabled(adev) && gfx10_4700s_tcc_profile(adev)) {
		gfx10_13fd_ring_snapshot(adev, "before-first", 0);
		if (ring->wptr || RREG32_SOC15(GC, 0, mmCP_RB0_WPTR) ||
		    RREG32_SOC15(GC, 0, mmCP_RB0_RPTR) ||
		    RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE) != 0xff00)
			return -EBUSY;
		r = amdgpu_ring_test_ring(ring);
		gfx10_13fd_ring_snapshot(adev, "after-first", r);
		if (r || RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS))
			return r ? r : -EIO;
	}

'''+s[a:]
a=s.index('		/* The earlier CP snapshot precedes the test packet submission. */')
s=s[:a]+'''		if (prime_scratch_first && prime_ring_trial && atom75_enabled())
			gfx10_13fd_ring_snapshot(adev, "after-clear-state-test", r);
'''+s[a:]
p.write_text(s)
