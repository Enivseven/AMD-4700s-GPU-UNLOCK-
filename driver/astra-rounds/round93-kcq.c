static bool prime_kcq_trial;
module_param_named(prime_kcq_trial, prime_kcq_trial, bool, 0444);
MODULE_PARM_DESC(prime_kcq_trial, "13fd dual MEC trial: map one KCQ, test scratch and writeback, then unmap");

static int gfx10_kcq93_state(struct amdgpu_ring *q, const char *phase, bool mapped)
{
	struct amdgpu_device *adev = q->adev;
	u32 active, rp, wp, db, err, fault, vmid;
	u64 base;

	mutex_lock(&adev->srbm_mutex);
	nv_grbm_select(adev, q->me, q->pipe, q->queue, 0);
	active = RREG32_SOC15(GC, 0, mmCP_HQD_ACTIVE);
	rp = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_RPTR);
	wp = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_WPTR_LO);
	db = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_DOORBELL_CONTROL);
	err = RREG32_SOC15(GC, 0, mmCP_HQD_ERROR);
	vmid = RREG32_SOC15(GC, 0, mmCP_HQD_VMID);
	base = RREG32_SOC15(GC, 0, mmCP_HQD_PQ_BASE);
	base |= (u64)RREG32_SOC15(GC, 0, mmCP_HQD_PQ_BASE_HI) << 32;
	nv_grbm_select(adev, 0, 0, 0, 0);
	mutex_unlock(&adev->srbm_mutex);
	fault = RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS);
	dev_info(adev->dev, "4700S prime: kcq93 %s queue=%u.%u.%u active=%#x base=%#llx vmid=%#x db=%#x rptr=%#x wptr=%#x sw=%#llx err=%#x fault=%#x\n",
		 phase, q->me, q->pipe, q->queue, active, base, vmid, db, rp, wp,
		 (u64)q->wptr, err, fault);
	if (active == U32_MAX || fault || err ||
	    !!(active & CP_HQD_ACTIVE__ACTIVE_MASK) != mapped)
		return -EIO;
	if (mapped && (base != (q->gpu_addr >> 8) || vmid || db == U32_MAX ||
	    !(db & CP_HQD_PQ_DOORBELL_CONTROL__DOORBELL_EN_MASK) ||
	    REG_GET_FIELD(db, CP_HQD_PQ_DOORBELL_CONTROL, DOORBELL_OFFSET) !=
	    q->doorbell_index))
		return -EIO;
	return 0;
}

static int gfx10_kcq93_map(struct amdgpu_ring *q, bool map, bool *issued)
{
	struct amdgpu_kiq *kiq = &q->adev->gfx.kiq[0];
	struct amdgpu_ring *k = &kiq->ring;
	int r;

	/* ME1 pipe 0 queue 0 is resource bit zero, verified by the caller. */
	spin_lock(&kiq->ring_lock);
	r = amdgpu_ring_alloc(k, map ? kiq->pmf->set_resources_size +
			      kiq->pmf->map_queues_size : kiq->pmf->unmap_queues_size);
	if (!r) {
		if (map) {
			kiq->pmf->kiq_set_resources(k, BIT_ULL(0));
			kiq->pmf->kiq_map_queues(k, q);
		} else {
			kiq->pmf->kiq_unmap_queues(k, q, RESET_QUEUES, 0, 0);
		}
		amdgpu_ring_commit(k);
		*issued = true;
		r = amdgpu_ring_test_ring(k);
	}
	spin_unlock(&kiq->ring_lock);
	return r;
}

static int gfx10_kcq93_trial(struct amdgpu_device *adev, bool *clean)
{
	struct amdgpu_kiq *kiq = &adev->gfx.kiq[0];
	struct amdgpu_ring *q = &adev->gfx.compute_ring[0];
	const u32 cookie = 0x9300cafe;
	bool issued = false, unmap = false;
	u32 slot, i, value = 0, scratch;
	u64 addr;
	int r, check, unload;

	if (!prime_kiq_both || !adev->gfx.num_compute_rings || !adev->wb.wb ||
	    !kiq->pmf || !kiq->pmf->kiq_set_resources || !kiq->pmf->kiq_map_queues ||
	    !kiq->pmf->kiq_unmap_queues || kiq->ring.me != 2 || !q->funcs ||
	    q->funcs->type != AMDGPU_RING_TYPE_COMPUTE || !q->funcs->test_ring ||
	    !q->funcs->emit_fence || !q->ring || !q->mqd_obj || !q->mqd_ptr ||
	    !q->wptr_cpu_addr || !q->rptr_cpu_addr || !q->use_doorbell ||
	    q->sched.ready || q->wptr || q->me != 1 || q->pipe || q->queue ||
	    !amdgpu_gfx_is_mec_queue_enabled(adev, 0, 0, 0, 0))
		return -EINVAL;
	r = gfx10_kcq93_state(q, "pre", false);
	if (r)
		return r;
	r = amdgpu_device_wb_get(adev, &slot);
	if (r)
		return r;
	addr = adev->wb.gpu_addr + (u64)slot * 4;
	if (!IS_ALIGNED(addr, 4) || addr < adev->gmc.gart_start ||
	    addr > adev->gmc.gart_end - 3) {
		r = -ERANGE;
		goto free_slot;
	}
	WRITE_ONCE(adev->wb.wb[slot], cpu_to_le32(~cookie));
	r = gfx_v10_0_kcq_init_queue(q, false);
	if (r)
		goto free_slot;
	dma_wmb();
	amdgpu_device_flush_hdp(adev, NULL);
	r = gfx10_kcq93_map(q, true, &issued);
	dev_info(adev->dev, "4700S prime: kcq93 map=%d issued=%u\n", r, issued);
	if (!issued)
		goto free_slot;
	*clean = false;
	check = gfx10_kcq93_state(q, "mapped", true);
	if (r)
		return r; /* No further packets on an unresponsive KIQ. */
	if (check) {
		r = check;
		goto unmap_queue;
	}
	r = amdgpu_ring_test_ring(q);
	scratch = RREG32_SOC15(GC, 0, mmSCRATCH_REG0);
	check = gfx10_kcq93_state(q, "after-scratch", true);
	dev_info(adev->dev, "4700S prime: kcq93 scratch=%#x test=%d check=%d\n",
		 scratch, r, check);
	if (!r && (check || scratch != 0xdeadbeef ||
		   le32_to_cpu(READ_ONCE(adev->wb.wb[slot])) != ~cookie))
		r = -EIO;
	if (r)
		goto unmap_queue;
	r = amdgpu_ring_alloc(q, 8);
	if (r)
		goto unmap_queue;
	amdgpu_ring_emit_fence(q, addr, cookie, 0);
	amdgpu_ring_commit(q);
	for (i = 0; i < adev->usec_timeout; i++) {
		value = le32_to_cpu(READ_ONCE(adev->wb.wb[slot]));
		if (value == cookie)
			break;
		udelay(1);
	}
	r = gfx10_kcq93_state(q, "after-fence", true);
	if (value != cookie)
		r = -ETIMEDOUT;
	dev_info(adev->dev, "4700S prime: kcq93 fence=%#x expected=%#x polls=%u rc=%d\n",
		 value, cookie, i, r);
unmap_queue:
	unload = gfx10_kcq93_map(q, false, &unmap);
	check = gfx10_kcq93_state(q, "unmapped", false);
	dev_info(adev->dev, "4700S prime: kcq93 unmap=%d issued=%u check=%d result=%d\n",
		 unload, unmap, check, r);
	if (!unmap || unload || check)
		return -EIO;
	*clean = true;
free_slot:
	amdgpu_device_wb_free(adev, slot);
	return r;
}

