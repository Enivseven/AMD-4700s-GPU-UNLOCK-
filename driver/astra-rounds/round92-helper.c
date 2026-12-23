/* Diagnostic only. Select the KIQ bank only for the duration of MMIO. */
static int gfx10_kiq89_state(struct amdgpu_ring *ring, const char *phase,
			     bool configured, bool submitted)
{
	struct amdgpu_device *adev = ring->adev;
	u32 active, rp, wp, wh, db, pq, vmid, fault, cpc;
	u64 base;

	mutex_lock(&adev->srbm_mutex);
	nv_grbm_select(adev, ring->me, ring->pipe, ring->queue, 0);
	active = RREG32_SOC15(GC, 0, mmCP_HQD_ACTIVE);
	rp = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_RPTR);
	wp = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_WPTR_LO);
	wh = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_WPTR_HI);
	base = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_BASE);
	base |= (u64)RREG32_SOC15(GC, 0, mmCP_HQD_PQ_BASE_HI) << 32;
	db = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_DOORBELL_CONTROL);
	pq = RREG32_SOC15(GC, 0, mmCP_PQ_STATUS);
	vmid = RREG32_SOC15(GC, 0, mmCP_HQD_VMID);
	cpc = RREG32_SOC15(GC, 0, mmCP_CPC_STATUS);
	fault = RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS);
	dev_info(adev->dev, "4700S prime: kiq89 %s me=%u pipe=%u q=%u mec=%#x cpc=%#x cpf=%#x pc=%#x/%#x ic=%#x active=%#x base=%#llx vmid=%#x rptr=%#x wptr=%#x:%#x sw=%#llx db=%#x pq=%#x scratch=%#x fault=%#x\n",
		 phase, ring->me, ring->pipe, ring->queue,
		 RREG32_SOC15(GC, 0, mmCP_MEC_CNTL), cpc,
		 RREG32_SOC15(GC, 0, mmCP_CPF_STATUS),
		 RREG32_SOC15(GC, 0, mmCP_MEC1_INSTR_PNTR),
		 RREG32_SOC15(GC, 0, mmCP_MEC2_INSTR_PNTR),
		 RREG32_SOC15(GC, 0, mmCP_CPC_IC_OP_CNTL), active, base,
		 vmid, rp, wh, wp, (u64)ring->wptr, db, pq,
		 RREG32_SOC15(GC, 0, mmSCRATCH_REG0), fault);
	dev_info(adev->dev, "4700S prime: kiq92 %s both=%u busy=%#x/%#x stalled=%#x cpf_busy=%#x cpf_stalled=%#x hq=%#x/%#x error=%#x dequeue=%#x power=%#x\n",
		 phase, prime_kiq_both, RREG32_SOC15(GC, 0, mmCP_CPC_BUSY_STAT),
		 RREG32_SOC15(GC, 0, mmCP_CPC_BUSY_STAT2),
		 RREG32_SOC15(GC, 0, mmCP_CPC_STALLED_STAT1),
		 RREG32_SOC15(GC, 0, mmCP_CPF_BUSY_STAT),
		 RREG32_SOC15(GC, 0, mmCP_CPF_STALLED_STAT1),
		 RREG32_SOC15(GC, 0, mmCP_HQD_HQ_STATUS0),
		 RREG32_SOC15(GC, 0, mmCP_HQD_HQ_STATUS1),
		 RREG32_SOC15(GC, 0, mmCP_HQD_ERROR),
		 RREG32_SOC15(GC, 0, mmCP_HQD_DEQUEUE_STATUS),
		 RREG32_SOC15(GC, 0, mmCP_PWR_CNTL));
	nv_grbm_select(adev, 0, 0, 0, 0);
	mutex_unlock(&adev->srbm_mutex);

	if (active == U32_MAX || cpc == U32_MAX || fault ||
	    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000)
		return -EIO;
	if (!configured)
		return active & CP_HQD_ACTIVE__ACTIVE_MASK ? -EBUSY : 0;
	if (!(active & CP_HQD_ACTIVE__ACTIVE_MASK) || vmid ||
	    base != (ring->gpu_addr >> 8) || db == U32_MAX || pq == U32_MAX ||
	    !(pq & CP_PQ_STATUS__DOORBELL_ENABLE_MASK) ||
	    !(db & CP_HQD_PQ_DOORBELL_CONTROL__DOORBELL_EN_MASK) ||
	    REG_GET_FIELD(db, CP_HQD_PQ_DOORBELL_CONTROL, DOORBELL_OFFSET) !=
	    ring->doorbell_index || (!submitted && (rp || wp || wh)))
		return -EIO;
	return 0;
}

static int gfx10_kiq89_stop(struct amdgpu_ring *ring)
{
	struct amdgpu_device *adev = ring->adev;
	u32 active, i, mec, cpc;

	mutex_lock(&adev->srbm_mutex);
	nv_grbm_select(adev, ring->me, ring->pipe, ring->queue, 0);
	active = RREG32_SOC15(GC, 0, mmCP_HQD_ACTIVE);
	if (active != U32_MAX && (active & CP_HQD_ACTIVE__ACTIVE_MASK)) {
		WREG32_SOC15(GC, 0, mmCP_HQD_DEQUEUE_REQUEST, 1);
		for (i = 0; i < adev->usec_timeout; i++) {
			active = RREG32_SOC15(GC, 0, mmCP_HQD_ACTIVE);
			if (active == U32_MAX || !(active & CP_HQD_ACTIVE__ACTIVE_MASK))
				break;
			udelay(1);
		}
		if (!(active & CP_HQD_ACTIVE__ACTIVE_MASK))
			WREG32_SOC15(GC, 0, mmCP_HQD_DEQUEUE_REQUEST, 0);
	}
	nv_grbm_select(adev, 0, 0, 0, 0);
	mutex_unlock(&adev->srbm_mutex);
	gfx_v10_0_cp_compute_enable(adev, false);
	mec = RREG32_SOC15(GC, 0, mmCP_MEC_CNTL);
	cpc = RREG32_SOC15(GC, 0, mmCP_CPC_STATUS);
	dev_info(adev->dev, "4700S prime: kiq89 stop active=%#x mec=%#x cpc=%#x\n",
		 active, mec, cpc);
	return (active & CP_HQD_ACTIVE__ACTIVE_MASK) || mec != 0x50000000 ||
		cpc || RREG32_SOC15(GC, 0, mmCP_STAT) ? -EIO : 0;
}

static int gfx10_kiq89_trial(struct amdgpu_device *adev)
{
	struct amdgpu_ring *ring = &adev->gfx.kiq[0].ring;
	u32 ctl, op, run, saved, scratch;
	int r, check;

	if (!prime_ring_trial || !prime_tcc_window || !gfx10_aux_ic_trial(adev) ||
	    prime_aux_ic != 2 || prime_rb_mode || prime_rb_rearm || prime_rb_avail ||
	    prime_jt_check || !amdgpu_async_gfx_ring || adev->enable_mes_kiq ||
	    adev->firmware.load_type != AMDGPU_FW_LOAD_DIRECT ||
	    amdgpu_in_reset(adev) || adev->in_suspend || !ring->funcs ||
	    ring->funcs->type != AMDGPU_RING_TYPE_KIQ || !ring->funcs->test_ring ||
	    ring->sched.ready || !ring->ring || !ring->mqd_ptr || !ring->use_doorbell ||
	    !ring->wptr_cpu_addr || !ring->rptr_cpu_addr || ring->wptr ||
	    (ring->me != 1 && ring->me != 2) || ring->queue ||
	    ((ring->me == 2 || prime_kiq_both) && !adev->gfx.mec2_fw) ||
	    !adev->gfx.mec_fw || !adev->gfx.mec.mec_fw_obj)
		return -EINVAL;
	saved = RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE);
	if (saved != 0xffffff00 || RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE) ||
	    RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) != 0x50000000)
		return -EBUSY;

	/* Reuse the proven TCC window and direct uploads. Leave GFX halted. */
	r = gfx_v10_0_cp_gfx_load_microcode(adev);
	if (r)
		return r;
	r = gfx_v10_0_cp_compute_load_microcode(adev);
	if (r)
		goto out;
	ctl = RREG32_SOC15(GC, 0, mmCP_CPC_IC_BASE_CNTL);
	dev_info(adev->dev, "4700S prime: kiq89 owner=%u.%u.%u ctl=%#x version=%#x\n",
		 ring->me, ring->pipe, ring->queue, ctl, adev->gfx.mec_fw_version);
	if (ctl != CP_CPC_IC_BASE_CNTL__ADDRESS_CLAMP_MASK ||
	    RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) != 0x50000000) {
		r = -EIO;
		goto out;
	}
	r = gfx10_mec90_check(adev, "MEC1", adev->gfx.mec_fw, adev->gfx.mec_fw_version,
			     SOC15_REG_OFFSET(GC, 0, mmCP_MEC_ME1_UCODE_ADDR),
			     SOC15_REG_OFFSET(GC, 0, mmCP_MEC_ME1_UCODE_DATA));
	if ((r == 0 || r == -ENODATA) && (ring->me == 2 || prime_kiq_both)) {
		check = gfx10_mec90_check(adev, "MEC2", adev->gfx.mec2_fw, adev->gfx.mec2_fw_version,
				     SOC15_REG_OFFSET(GC, 0, mmCP_MEC_ME2_UCODE_ADDR),
				     SOC15_REG_OFFSET(GC, 0, mmCP_MEC_ME2_UCODE_DATA));
		if (check)
			r = check;
	}
	if (r && r != -ENODATA)
		goto out;
	check = r;
	r = gfx10_aux_ic_prime(adev, "CPC",
			SOC15_REG_OFFSET(GC, 0, mmCP_CPC_IC_OP_CNTL),
			SOC15_REG_OFFSET(GC, 0, mmCP_CPC_IC_BASE_LO),
			SOC15_REG_OFFSET(GC, 0, mmCP_CPC_IC_BASE_HI),
			adev->gfx.mec.mec_fw_gpu_addr);
	op = RREG32_SOC15(GC, 0, mmCP_CPC_IC_OP_CNTL);
	dev_info(adev->dev, "4700S prime: kiq89 CPC op=%#x rc=%d\n", op, r);
	if (r || op != 0x22) {
		r = r ? r : -EIO;
		goto out;
	}
	/* A mismatch still permits a halted cache probe, never queue activation. */
	if (check) {
		r = check;
		goto out;
	}
	r = gfx10_kiq89_state(ring, "pre", false, false);
	if (r)
		goto out;
	r = gfx_v10_0_kiq_resume(adev);
	if (!r)
		r = gfx10_kiq89_state(ring, "configured", true, false);
	if (r)
		goto stop;
	/* Normal 13fd enable invalidates the primed cache. Preserve the primed cache. */
	run = ring->me == 1 ? CP_MEC_CNTL__MEC_ME2_HALT_MASK :
			      CP_MEC_CNTL__MEC_ME1_HALT_MASK;
	if (prime_kiq_both)
		run = 0;
	WREG32_SOC15(GC, 0, mmCP_MEC_CNTL, run);
	udelay(50);
	r = gfx10_kiq89_state(ring, "running", true, false);
	if (r || RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) != run ||
	    RREG32_SOC15(GC, 0, mmCP_CPC_IC_OP_CNTL) != 0x22 ||
	    RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE) != 0xff00) {
		r = -EIO;
		goto stop;
	}
	r = amdgpu_ring_test_ring(ring);
	check = gfx10_kiq89_state(ring, "after", true, true);
	scratch = RREG32_SOC15(GC, 0, mmSCRATCH_REG0);
	dev_info(adev->dev, "4700S prime: kiq89 test=%d check=%d scratch=%#x\n",
		 r, check, scratch);
	if (!r && (check || scratch != 0xdeadbeef))
		r = -EIO;
stop:
	if (gfx10_kiq89_stop(ring)) {
		dev_err(adev->dev, "4700S prime: kiq89 stop unconfirmed, leaving TCC unchanged\n");
		return -EIO;
	}
out:
	if (RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000 ||
	    RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) != 0x50000000 ||
	    RREG32_SOC15(GC, 0, mmCP_CPC_STATUS) || RREG32_SOC15(GC, 0, mmCP_STAT) ||
	    RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE) != 0xff00)
		return -EIO;
	WREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE, saved);
	usleep_range(1000, 1200);
	adev->gfx.config.tcc_disabled_mask = gfx10_4700s_tcc_read(adev, false);
	if (RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE) != saved)
		return -EIO;
	dev_info(adev->dev, "4700S prime: kiq89 restored=%#x result=%d diagnostic stop\n", saved, r);
	return r ? r : -ECANCELED;
}

