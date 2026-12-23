static bool prime_shader_trial;
module_param_named(prime_shader_trial, prime_shader_trial, bool, 0444);
MODULE_PARM_DESC(prime_shader_trial, "13fd KCQ trial: Selected engines and arrays with SIMD IDs recorded");

static unsigned int prime_shader_se = 2;
module_param_named(prime_shader_se, prime_shader_se, uint, 0444);
MODULE_PARM_DESC(prime_shader_se, "13fd diagnostic SE mask (1 SE0, 2 SE1, 3 both)");

static unsigned int prime_shader_sa = 1;
module_param_named(prime_shader_sa, prime_shader_sa, uint, 0444);
MODULE_PARM_DESC(prime_shader_sa, "13fd diagnostic array mask (1 SA0, 2 SA1, 3 both)");

static u32 gfx10_array110(u32 se)
{
	if (!(prime_shader_se & BIT(se)))
		return 0;
	return (prime_shader_sa & 1) | ((prime_shader_sa & 2) << 15);
}

struct gfx10_shader94 {
	struct amdgpu_bo *bo;
	void *cpu;
	u64 gpu;
};

#define GFX102_TRIALS 4
#define GFX102_STRIDE (32768 * sizeof(u32) + PAGE_SIZE)
#define GFX102_BYTES (PAGE_SIZE + GFX102_TRIALS * GFX102_STRIDE)

static int gfx10_shader98_once(struct amdgpu_ring *q, struct gfx10_shader94 *s,
			      u32 slot, u64 fence, u32 trial)
{
	/* 16, 64, 256, then 1024 wave32 groups. Store (0x47009500 + lane index) XOR HW_ID1.
	 * The shader masks the index to the allocated 32768-word output.
	 */
	static const u32 code[] = {
		0xb903f817, 0x8702ff02, 0x000003ff, 0x8f028502,
		0x4a020002, 0x360202ff, 0x00007fff, 0x34040282,
		0x4a0202ff, 0x47009500, 0x3a020203, 0xdc708000,
		0x00000102, 0xbf810000
	};
	static const u32 groups[GFX102_TRIALS] = { 16, 64, 256, 1024 };
	u32 lanes;
	const u32 bytes = GFX102_BYTES;
	u32 masks[2][2] = {}, group_id = 0, inconsistent = 0, missing = 0, outside = 0;
	struct amdgpu_device *adev = q->adev;
	const u32 cookie = 0xaa00cafe + trial;
	u32 *mem, *out, i, polls, good = 0, guards = 0, value = 0;
	u64 dst;
	int r;

	if (!trial || trial > GFX102_TRIALS || !s->cpu ||
	    !IS_ALIGNED(s->gpu, PAGE_SIZE) || !s->gpu ||
	    s->gpu < adev->gmc.gart_start || s->gpu > adev->gmc.gart_end ||
	    adev->gmc.gart_end - s->gpu < bytes - 1 || s->gpu > U32_MAX - bytes)
		return -ERANGE;
	lanes = groups[trial - 1] * 32;
	mem = s->cpu;
	dst = s->gpu + PAGE_SIZE + (trial - 1) * GFX102_STRIDE;
	out = mem + (dst - s->gpu) / sizeof(*mem);
	if (trial == 1) {
		for (i = 0; i < PAGE_SIZE / sizeof(*mem); i++)
			mem[i] = i < ARRAY_SIZE(code) ? code[i] : 0xbf9f0000;
		for (; i < bytes / sizeof(*mem); i++)
			mem[i] = 0xcafedead;
		dma_wmb();
		amdgpu_device_flush_hdp(adev, NULL);
		amdgpu_gmc_flush_gpu_tlb(adev, 0, AMDGPU_GFXHUB(0), 0);
	}
	for (i = 0; i < GFX102_STRIDE / sizeof(*out); i++)
		if (READ_ONCE(out[i]) != 0xcafedead)
			return -EIO;
	WRITE_ONCE(adev->wb.wb[slot], cpu_to_le32(~cookie));
	dma_wmb();
	if (RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS) ||
	    RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) ||
	    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000)
		return -EIO;
	dev_info(adev->dev, "4700S prime: shader110 code=%#llx output=%#llx fence=%#llx lanes=%u\n",
		 s->gpu, dst, fence, lanes);
	r = amdgpu_ring_alloc(q, 48);
	if (r)
		return r;
#define SH94(reg, count) do { \
	amdgpu_ring_write(q, PACKET3_COMPUTE(PACKET3_SET_SH_REG, count)); \
	amdgpu_ring_write(q, SOC15_REG_OFFSET(GC, 0, mm##reg) - PACKET3_SET_SH_REG_START); \
} while (0)
	SH94(COMPUTE_START_X, 6);
	amdgpu_ring_write(q, 0);
	amdgpu_ring_write(q, 0);
	amdgpu_ring_write(q, 0);
	amdgpu_ring_write(q, 32);
	amdgpu_ring_write(q, 1);
	amdgpu_ring_write(q, 1);
	SH94(COMPUTE_PGM_LO, 2);
	amdgpu_ring_write(q, lower_32_bits(s->gpu >> 8));
	amdgpu_ring_write(q, upper_32_bits(s->gpu >> 8));
	SH94(COMPUTE_PGM_RSRC1, 2);
	amdgpu_ring_write(q, 0x000c0000);
	amdgpu_ring_write(q, (2 << COMPUTE_PGM_RSRC2__USER_SGPR__SHIFT) |
			  COMPUTE_PGM_RSRC2__TGID_X_EN_MASK);
	SH94(COMPUTE_PGM_RSRC3, 1);
	amdgpu_ring_write(q, 0);
	SH94(COMPUTE_RESOURCE_LIMITS, 1);
	amdgpu_ring_write(q, 0);
	SH94(COMPUTE_USER_DATA_0, 2);
	amdgpu_ring_write(q, lower_32_bits(dst));
	amdgpu_ring_write(q, upper_32_bits(dst));
	/* Mirror the diagnostic MQD limits in the dispatch context. */
	SH94(COMPUTE_STATIC_THREAD_MGMT_SE0, 2);
	amdgpu_ring_write(q, gfx10_array110(0));
	amdgpu_ring_write(q, gfx10_array110(1));
#undef SH94
	amdgpu_ring_write(q, PACKET3_COMPUTE(PACKET3_DISPATCH_DIRECT, 3));
	amdgpu_ring_write(q, lanes / 32);
	amdgpu_ring_write(q, 1);
	amdgpu_ring_write(q, 1);
	amdgpu_ring_write(q, COMPUTE_DISPATCH_INITIATOR__COMPUTE_SHADER_EN_MASK |
			  COMPUTE_DISPATCH_INITIATOR__FORCE_START_AT_000_MASK |
			  COMPUTE_DISPATCH_INITIATOR__CS_W32_EN_MASK);
	amdgpu_ring_emit_fence(q, fence, cookie, 0);
	amdgpu_ring_commit(q);
	for (polls = 0; polls < adev->usec_timeout; polls++) {
		value = le32_to_cpu(READ_ONCE(adev->wb.wb[slot]));
		if (value == cookie)
			break;
		udelay(1);
	}
	dma_rmb();
	for (i = 0; i < lanes; i++) {
		u32 id = READ_ONCE(out[i]) ^ (0x47009500 + i);
		u32 se = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SE_ID);
		u32 sa = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SA_ID);
		u32 wgp = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, WGP_ID);
		u32 simd = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SIMD_ID);

		if (id == (0xcafedead ^ (0x47009500 + i))) {
			missing++;
			continue;
		}
		if (!(i & 31))
			group_id = id;
		if (id != group_id) {
			inconsistent++;
			continue;
		}
		if (se >= 2 || !(prime_shader_se & BIT(se)) ||
		    !(prime_shader_sa & BIT(sa)) || wgp) {
			outside++;
			continue;
		}
		if ((id & ~(SQ_WAVE_HW_ID1__SE_ID_MASK | SQ_WAVE_HW_ID1__SA_ID_MASK |
			    SQ_WAVE_HW_ID1__WGP_ID_MASK | SQ_WAVE_HW_ID1__SIMD_ID_MASK |
			    SQ_WAVE_HW_ID1__WAVE_ID_MASK)))
			continue;
		masks[se][sa] |= BIT(wgp * 4 + simd);
		good++;
	}
	for (; i < GFX102_STRIDE / sizeof(*out); i++)
		guards += READ_ONCE(out[i]) != 0xcafedead;
	r = gfx10_kcq93_state(q, "after-dispatch", true);
	dev_info(adev->dev, "4700S prime: shader110 trial=%u valid=%u/%u missing=%u inconsistent=%u guard_changes=%u outside=%u masks=%#x/%#x/%#x/%#x first=%#x last=%#x fence=%#x polls=%u check=%d\n",
		 trial, good, lanes, missing, inconsistent, guards, outside, masks[0][0], masks[0][1], masks[1][0],
		 masks[1][1], READ_ONCE(out[0]), READ_ONCE(out[lanes - 1]), value, polls, r);
	if (value != cookie)
		return -ETIMEDOUT;
	return r || good != lanes || guards ? -EIO : 0;
}

static int gfx10_midpoint100(struct amdgpu_ring *q, u32 slot, u64 fence)
{
	struct amdgpu_device *adev = q->adev;
	const u32 tag = 0xaaf0cafe;
	u32 value = 0, polls;
	int r;

	WRITE_ONCE(adev->wb.wb[slot], cpu_to_le32(~tag));
	dma_wmb();
	r = amdgpu_ring_alloc(q, 8);
	if (r)
		return r;
	amdgpu_ring_emit_fence(q, fence, tag, 0);
	amdgpu_ring_commit(q);
	for (polls = 0; polls < adev->usec_timeout; polls++) {
		value = le32_to_cpu(READ_ONCE(adev->wb.wb[slot]));
		if (value == tag)
			break;
		udelay(1);
	}
	dma_rmb();
	r = gfx10_kcq93_state(q, "midpoint", true);
	dev_info(adev->dev, "4700S prime: shader110 midpoint=%#x expected=%#x polls=%u check=%d\n",
		 value, tag, polls, r);
	return value == tag ? r : -ETIMEDOUT;
}

static void gfx10_gates104(struct amdgpu_device *adev, u32 trial)
{
	u32 saved, i, spi[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };
	u32 pg = RREG32_SOC15(GC, 0, mmRLC_PG_CNTL);
	u32 mgcg = RREG32_SOC15(GC, 0, mmRLC_CGTT_MGCG_OVERRIDE);

	mutex_lock(&adev->grbm_idx_mutex);
	saved = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
	if (saved != U32_MAX) {
		for (i = 0; i < 4; i++) {
			gfx_v10_0_select_se_sh(adev, i / 2, i % 2, U32_MAX, 0);
			spi[i] = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);
		}
		WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved);
	}
	mutex_unlock(&adev->grbm_idx_mutex);
	dev_info(adev->dev, "4700S prime: shader110 gates trial=%u pg=%#x mgcg=%#x index=%#x spi_static=%#x/%#x/%#x/%#x\n",
		 trial, pg, mgcg, saved, spi[0], spi[1], spi[2], spi[3]);
}

static int gfx10_shader94_run(struct amdgpu_ring *q, struct gfx10_shader94 *s,
			      u32 slot, u64 fence)
{
	struct amdgpu_device *adev = q->adev;
	const u32 bytes = GFX102_BYTES;
	u32 trial;
	int r;

	r = amdgpu_bo_create_kernel(adev, bytes, PAGE_SIZE,
				    AMDGPU_GEM_DOMAIN_GTT, &s->bo, &s->gpu, &s->cpu);
	if (r)
		return r;
	/* Each job has its own output region and guard page. */
	gfx10_gates104(adev, 0);
	for (trial = 1; trial <= GFX102_TRIALS; trial++) {
		if (trial == 3) {
			r = gfx10_midpoint100(q, slot, fence);
			if (r)
				return r;
		}
		r = gfx10_shader98_once(q, s, slot, fence, trial);
		gfx10_gates104(adev, trial);
		dev_info(adev->dev, "4700S prime: shader110 status trial=%u rc=%d cpc=%#x grbm=%#x se0=%#x se1=%#x spi_wf=%#x\n",
			 trial, r, RREG32_SOC15(GC, 0, mmCP_CPC_STATUS),
			 RREG32_SOC15(GC, 0, mmGRBM_STATUS),
			 RREG32_SOC15(GC, 0, mmGRBM_STATUS_SE0),
			 RREG32_SOC15(GC, 0, mmGRBM_STATUS_SE1),
			 RREG32_SOC15(GC, 0, mmSPI_CSQ_WF_ACTIVE_STATUS));
		if (r)
			return r;
	}
	return 0;
}

/* Keep failed-dispatch memory pinned until normal device hardware teardown.
 * The GFX software finalizer runs before the GTT manager is destroyed.
 */
