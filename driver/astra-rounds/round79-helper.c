static bool prime_ring_perf;
module_param_named(prime_ring_perf, prime_ring_perf, bool, 0444);
MODULE_PARM_DESC(prime_ring_perf, "13fd: measure the first graphics scratch submission");

static int gfx10_first_ring_perf(struct amdgpu_ring *ring)
{
	static const struct gfx10_prime_counter counters[] = {
		PRIME_COUNTER(CPF_PERFCOUNTER0, CPF_PERF_SEL_TCIU_READ_REQUEST_SENT),
		PRIME_COUNTER(CPF_PERFCOUNTER1, CPF_PERF_SEL_GUS_READ_REQUEST_SEND),
		PRIME_COUNTER(CPG_PERFCOUNTER0, CPG_PERF_SEL_TCIU_READ_REQUEST_SENT),
		PRIME_COUNTER(CPG_PERFCOUNTER1, CPG_PERF_SEL_GUS_READ_REQUEST_SENT),
	};
	struct amdgpu_device *adev = ring->adev;
	u32 base = adev->reg_offset[GC_HWIP][0][mmCP_PERFMON_CNTL_BASE_IDX];
	u32 saved[4], index, ctl, j, lo, hi;
	u64 count[3][4] = {};
	int r = -EIO;

	lo = RREG32_SOC15(GC, 0, mmCP_RB0_BASE);
	hi = RREG32_SOC15(GC, 0, mmCP_RB0_BASE_HI);
	dev_info(adev->dev, "4700S prime: ring79 addr=%#llx hw=%#x:%#x cntl=%#x vmid=%#x active=%#x\n",
		 (unsigned long long)ring->gpu_addr, hi, lo, RREG32_SOC15(GC, 0, mmCP_RB0_CNTL),
		 RREG32_SOC15(GC, 0, mmCP_RB_VMID), RREG32_SOC15(GC, 0, mmCP_RB_ACTIVE));
	if ((((u64)hi << 32) | lo) != (ring->gpu_addr >> 8) || !ring->ring)
		return -EINVAL;
	mutex_lock(&adev->grbm_idx_mutex);
	index = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
	ctl = RREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL);
	if (index == U32_MAX || (ctl & (CP_PERFMON_CNTL__PERFMON_STATE_MASK |
				      CP_PERFMON_CNTL__SPM_PERFMON_STATE_MASK |
				      CP_PERFMON_CNTL__PERFMON_SAMPLE_ENABLE_MASK))) {
		mutex_unlock(&adev->grbm_idx_mutex);
		return -EBUSY;
	}
	gfx_v10_0_select_se_sh(adev, 0, 0, 0, 0);
	for (j = 0; j < ARRAY_SIZE(counters); j++) {
		saved[j] = RREG32(base + counters[j].select);
		if (saved[j] == U32_MAX)
			goto restore_index;
	}
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_DISABLE_AND_RESET);
	for (j = 0; j < ARRAY_SIZE(counters); j++)
		WREG32(base + counters[j].select, 0);
	gfx10_vm_wait(adev, 1000);
	for (j = 0; j < ARRAY_SIZE(counters); j++)
		count[0][j] = gfx10_vm_read(adev, base, &counters[j]);
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_DISABLE_AND_RESET);
	for (j = 0; j < ARRAY_SIZE(counters); j++) {
		WREG32(base + counters[j].select, counters[j].event);
		if (RREG32(base + counters[j].select) != counters[j].event)
			goto restore;
	}
	gfx10_vm_wait(adev, 1000);
	for (j = 0; j < ARRAY_SIZE(counters); j++)
		count[1][j] = gfx10_vm_read(adev, base, &counters[j]);
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_DISABLE_AND_RESET);
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_START_COUNTING);
	WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, index);
	mutex_unlock(&adev->grbm_idx_mutex);
	/* Early init, before scheduler registration. Keep ring callbacks outside the lock. */
	r = amdgpu_ring_test_ring(ring);
	mutex_lock(&adev->grbm_idx_mutex);
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_STOP_COUNTING |
			    CP_PERFMON_CNTL__PERFMON_SAMPLE_ENABLE_MASK);
	for (j = 0; j < ARRAY_SIZE(counters); j++)
		count[2][j] = gfx10_vm_read(adev, base, &counters[j]);
	dev_info(adev->dev, "4700S perf: ring79 control=%llu,%llu,%llu,%llu idle=%llu,%llu,%llu,%llu cpf_tciu=%llu cpf_gus=%llu cpg_tciu=%llu cpg_gus=%llu\n",
		 count[0][0], count[0][1], count[0][2], count[0][3],
		 count[1][0], count[1][1], count[1][2], count[1][3],
		 count[2][0], count[2][1], count[2][2], count[2][3]);
	dev_info(adev->dev, "4700S prime: ring79 words=%#x,%#x,%#x,%#x cpf=%#x\n",
		 READ_ONCE(ring->ring[0]), READ_ONCE(ring->ring[1]), READ_ONCE(ring->ring[2]),
		 READ_ONCE(ring->ring[3]), RREG32_SOC15(GC, 0, mmCP_CPF_STATUS));
restore:
	gfx10_prime_monitor(adev, CP_PERFMON_STATE_DISABLE_AND_RESET);
	for (j = 0; j < ARRAY_SIZE(counters); j++)
		WREG32(base + counters[j].select, saved[j]);
	gfx10_prime_monitor(adev, ctl);
restore_index:
	WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, index);
	mutex_unlock(&adev->grbm_idx_mutex);
	return r;
}

