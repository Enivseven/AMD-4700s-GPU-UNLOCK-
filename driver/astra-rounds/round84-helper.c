static bool prime_rb_rearm;
module_param_named(prime_rb_rearm, prime_rb_rearm, bool, 0444);
MODULE_PARM_DESC(prime_rb_rearm, "13fd: re-arm inactive or empty legacy RB0 during halted direct WPTR trial");

/* Called with srbm_mutex held, on pipe 0. Never discard an occupied queue. */
static int gfx10_rb84_prepare(struct amdgpu_device *adev)
{
	u32 active, status, i, rb, hqd;

	if (!prime_queue_trace || !prime_ring_trial || !prime_scratch_first ||
	    !prime_ring_perf || !prime_fetch_detail || prime_rb_mode != 2 ||
	    prime_aux_ic != 2 || amdgpu_async_gfx_ring || !atom75_enabled() ||
	    !gfx10_atom_trace_enabled(adev) || !gfx10_4700s_tcc_profile(adev) ||
	    adev->gfx.num_gfx_rings != 1 || adev->gfx.gfx_ring[0].sched.ready ||
	    adev->gfx.kiq[0].ring.sched.ready || adev->gfx.gfx_ring[0].use_doorbell ||
	    adev->firmware.load_type != AMDGPU_FW_LOAD_DIRECT)
		return -EINVAL;
	active = RREG32_SOC15(GC, 0, mmCP_RB_ACTIVE);
	status = RREG32_SOC15(GC, 0, mmCP_GFX_HQD_HQ_STATUS0);
	if (active > 1 || status != CP_GFX_HQD_HQ_STATUS0__QUEUE_IDLE_MASK ||
	    RREG32_SOC15(GC, 0, mmGRBM_GFX_CNTL) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_QUEUE_INDEX) ||
	    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000 ||
	    RREG32_SOC15(GC, 0, mmCP_STAT) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_ACTIVE) != active ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_MAPPED) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_DEQUEUE_REQUEST) ||
	    RREG32_SOC15(GC, 0, mmCP_RB0_WPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_RB0_WPTR_HI) ||
	    RREG32_SOC15(GC, 0, mmCP_RB0_RPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_WPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_WPTR_HI) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_RPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_CSMD_RPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_CE_WPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_CE_WPTR_HI) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_CE_RPTR) ||
	    RREG32_SOC15(GC, 0, mmCP_GFX_HQD_CE_CSMD_RPTR) ||
	    RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS))
		return -EBUSY;
	if (active)
		WREG32_SOC15(GC, 0, mmCP_RB_ACTIVE, 0);
	for (i = 0; i < 1000; i++) {
		rb = RREG32_SOC15(GC, 0, mmCP_RB_ACTIVE);
		hqd = RREG32_SOC15(GC, 0, mmCP_GFX_HQD_ACTIVE);
		if ((!rb && !hqd) || rb > 1 || hqd > 1)
			break;
		udelay(1);
	}
	dev_info(adev->dev, "4700S prime: ring84 initial=%#x cleared=%#x/%#x polls=%u\n",
		 active, rb, hqd, i);
	if (rb || hqd || RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000 ||
	    RREG32_SOC15(GC, 0, mmCP_STAT))
		return -EIO;
	return 0;
}

