static bool prime_shader_trial;
module_param_named(prime_shader_trial, prime_shader_trial, bool, 0444);
MODULE_PARM_DESC(prime_shader_trial, "13fd KCQ trial: VMID0 indirect u32 vector addition");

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
/* Shader literal 0x41000 separates output and input pairs. */
#define GFX113_HALF 0x41000U
#define GFX102_STRIDE (2 * GFX113_HALF)
#define GFX112_IB_START (PAGE_SIZE + GFX102_TRIALS * GFX102_STRIDE)
#define GFX102_BYTES (GFX112_IB_START + GFX102_TRIALS * PAGE_SIZE)

static int gfx10_shader98_once(struct amdgpu_ring *q, struct gfx10_shader94 *s,
			      u32 trial, struct drm_sched_entity *entity)
{
	/* Each lane loads A,B and stores A+B modulo 2^32 plus HW_ID1. */
	static const u32 code[] = {
		0xb903f817, 0x8702ff02, 0x000003ff, 0x8f028502,
		0x4a020002, 0x360202ff, 0x00007fff, 0x34040283,
		0x4a0604ff, 0x00041000, 0xdc348000, 0x04000003,
		0xbf8c3f70, 0x4a080b04, 0x7e0a0203, 0xdc748000,
		0x00000402, 0xbf810000,
	};
	static const u32 groups[GFX102_TRIALS] = { 16, 64, 256, 1024 };
	u32 lanes;
	const u32 bytes = GFX102_BYTES;
	u32 masks[2][2] = {}, group_id = 0, inconsistent = 0, missing = 0, outside = 0;
	struct amdgpu_device *adev = q->adev;
	struct dma_fence *done;
	struct amdgpu_job *job;
	u32 start = q->fence_drv.sync_seq, completed, mapping = 0;
	bool mapped = false;
	long waited;
	u32 *mem, *out, *in, i, t, good = 0, guards = 0;
	struct amdgpu_ib ib = {};
	u32 ib_offset, wrong = 0;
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
	in = out + GFX113_HALF / sizeof(*out);
	if (trial == 1) {
		for (i = 0; i < PAGE_SIZE / sizeof(*mem); i++)
			mem[i] = i < ARRAY_SIZE(code) ? code[i] : 0xbf9f0000;
		for (; i < bytes / sizeof(*mem); i++)
			mem[i] = 0xcafedead;
		for (t = 0; t < GFX102_TRIALS; t++) {
			u32 *v = in + t * (GFX102_STRIDE / sizeof(*in));

			for (i = 0; i < groups[t] * 32; i++) {
				v[2 * i] = 0x9e3779b9U * (i + 1) ^ (t + 1);
				v[2 * i + 1] = 0x7f4a7c15U * (i ^ 0x1357U) + t;
			}
		}
		dma_wmb();
		amdgpu_device_flush_hdp(adev, NULL);
		amdgpu_gmc_flush_gpu_tlb(adev, 0, AMDGPU_GFXHUB(0), 0);
	}
	for (i = 0; i < GFX113_HALF / sizeof(*out); i++)
		if (READ_ONCE(out[i]) != 0xcafedead)
			return -EIO;
	if (!q->sched.ready || atomic_read(&q->fence_drv.last_seq) != start)
		return -EIO;
	dma_wmb();
	if (RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS) ||
	    RREG32_SOC15(GC, 0, mmCP_MEC_CNTL) ||
	    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000)
		return -EIO;
	dev_info(adev->dev, "4700S prime: shader118 code=%#llx output=%#llx lanes=%u\n",
		 s->gpu, dst, lanes);
	if (!q->funcs || !q->funcs->emit_ib)
		return -EINVAL;
	ib_offset = GFX112_IB_START + (trial - 1) * PAGE_SIZE;
	ib.gpu_addr = s->gpu + ib_offset;
	ib.ptr = mem + ib_offset / sizeof(*mem);
#define IB112(x) do { \
	if (ib.length_dw >= PAGE_SIZE / sizeof(*mem)) \
		return -EOVERFLOW; \
	ib.ptr[ib.length_dw++] = (x); \
} while (0)
#define SH94(reg, count) do { \
	IB112(PACKET3_COMPUTE(PACKET3_SET_SH_REG, count)); \
	IB112(SOC15_REG_OFFSET(GC, 0, mm##reg) - PACKET3_SET_SH_REG_START); \
} while (0)
	SH94(COMPUTE_START_X, 6);
	IB112(0);
	IB112(0);
	IB112(0);
	IB112(32);
	IB112(1);
	IB112(1);
	SH94(COMPUTE_PGM_LO, 2);
	IB112(lower_32_bits(s->gpu >> 8));
	IB112(upper_32_bits(s->gpu >> 8));
	SH94(COMPUTE_PGM_RSRC1, 2);
	IB112(0x000c0000);
	IB112((2 << COMPUTE_PGM_RSRC2__USER_SGPR__SHIFT) |
			  COMPUTE_PGM_RSRC2__TGID_X_EN_MASK);
	SH94(COMPUTE_PGM_RSRC3, 1);
	IB112(0);
	SH94(COMPUTE_RESOURCE_LIMITS, 1);
	IB112(0);
	SH94(COMPUTE_USER_DATA_0, 2);
	IB112(lower_32_bits(dst));
	IB112(upper_32_bits(dst));
	/* Mirror the diagnostic MQD limits in the dispatch context. */
	SH94(COMPUTE_STATIC_THREAD_MGMT_SE0, 2);
	IB112(gfx10_array110(0));
	IB112(gfx10_array110(1));
#undef SH94
	IB112(PACKET3_COMPUTE(PACKET3_DISPATCH_DIRECT, 3));
	IB112(lanes / 32);
	IB112(1);
	IB112(1);
	IB112(COMPUTE_DISPATCH_INITIATOR__COMPUTE_SHADER_EN_MASK |
			  COMPUTE_DISPATCH_INITIATOR__FORCE_START_AT_000_MASK |
			  COMPUTE_DISPATCH_INITIATOR__CS_W32_EN_MASK);
	if (ib.length_dw != 35)
		return -EINVAL;
	/* One NOP packet pads the stream to the compute ring alignment. */
	IB112(PACKET3(PACKET3_NOP, 219));
	while (ib.length_dw < 256)
		IB112(0);
#undef IB112
	dma_wmb();
	amdgpu_device_flush_hdp(adev, NULL);
	dev_info(adev->dev, "4700S prime: shader118 ib=%#llx dw=%u trial=%u\n",
		 ib.gpu_addr, ib.length_dw, trial);
	/* The pinned diagnostic BO owns the IB through queue shutdown. */
	r = amdgpu_job_alloc(adev, NULL, entity, AMDGPU_FENCE_OWNER_UNDEFINED,
			     1, &job, 0);
	if (r)
		return r;
	job->num_ibs = 1;
	job->ibs[0] = ib;
	done = amdgpu_job_submit(job);
	waited = dma_fence_wait_timeout(done, false, msecs_to_jiffies(500));
	r = waited > 0 ? dma_fence_get_status(done) :
		(waited < 0 ? (int)waited : -ETIMEDOUT);
	dma_fence_put(done);
	completed = atomic_read(&q->fence_drv.last_seq);
	/* amdgpu_vm_flush may emit a VMID0 PASID mapping fence before
	 * the job fence. Account for it only on this ring and sequence.
	 */
	if (r > 0 && completed == start + 2) {
		struct amdgpu_vmid_mgr *mgr = &adev->vm_manager.id_mgr[q->vm_hub];
		struct dma_fence *f;

		mutex_lock(&mgr->lock);
		f = mgr->ids[0].pasid_mapping;
		if (f && f->context == adev->fence_context + q->idx &&
		    dma_fence_get_status(f) > 0) {
			mapping = (u32)f->seqno;
			mapped = mapping == start + 1;
		}
		mutex_unlock(&mgr->lock);
	}
	dev_info(adev->dev, "4700S prime: sched118 trial=%u start=%u emitted=%u completed=%u status=%d mapping=%u verified=%u\n",
		 trial, start, q->fence_drv.sync_seq, completed, r, mapping, mapped);
	if (r <= 0 || q->fence_drv.sync_seq != completed ||
	    completed != start + 1 + mapped)
		return r < 0 ? r : -EIO;
	dma_rmb();
	for (i = 0; i < lanes; i++) {
		u32 sum = READ_ONCE(out[2 * i]);
		u32 id = READ_ONCE(out[2 * i + 1]);
		u32 x = 0x9e3779b9U * (i + 1) ^ trial;
		u32 y = 0x7f4a7c15U * (i ^ 0x1357U) + (trial - 1);
		u32 se = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SE_ID);
		u32 sa = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SA_ID);
		u32 wgp = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, WGP_ID);
		u32 simd = REG_GET_FIELD(id, SQ_WAVE_HW_ID1, SIMD_ID);

		if (id == 0xcafedead) {
			missing++;
			continue;
		}
		if (sum != x + y || READ_ONCE(in[2 * i]) != x ||
		    READ_ONCE(in[2 * i + 1]) != y) {
			wrong++;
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
	for (i = 2 * lanes; i < GFX113_HALF / sizeof(*out); i++) {
		guards += READ_ONCE(out[i]) != 0xcafedead;
		guards += READ_ONCE(in[i]) != 0xcafedead;
	}
	r = gfx10_kcq93_state(q, "after-dispatch", true);
	dev_info(adev->dev, "4700S prime: shader118 trial=%u valid=%u/%u missing=%u inconsistent=%u guard_changes=%u outside=%u masks=%#x/%#x/%#x/%#x first=%#x last=%#x seq=%u check=%d wrong=%u\n",
		 trial, good, lanes, missing, inconsistent, guards, outside, masks[0][0], masks[0][1], masks[1][0],
		 masks[1][1], READ_ONCE(out[0]), READ_ONCE(out[2 * (lanes - 1)]), completed, r, wrong);
	return r || good != lanes || guards ? -EIO : 0;
}

static int gfx10_midpoint100(struct amdgpu_ring *q, u32 slot, u64 fence)
{
	struct amdgpu_device *adev = q->adev;
	const u32 tag = 0xb0f0cafe;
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
	dev_info(adev->dev, "4700S prime: shader118 midpoint=%#x expected=%#x polls=%u check=%d\n",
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
	dev_info(adev->dev, "4700S prime: shader118 gates trial=%u pg=%#x mgcg=%#x index=%#x spi_static=%#x/%#x/%#x/%#x\n",
		 trial, pg, mgcg, saved, spi[0], spi[1], spi[2], spi[3]);
}

static int gfx10_shader94_run(struct amdgpu_ring *q, struct gfx10_shader94 *s,
			      u32 slot, u64 fence, struct drm_sched_entity *entity)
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
		r = gfx10_shader98_once(q, s, trial, entity);
		gfx10_gates104(adev, trial);
		dev_info(adev->dev, "4700S prime: shader118 status trial=%u rc=%d cpc=%#x grbm=%#x se0=%#x se1=%#x spi_wf=%#x\n",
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


