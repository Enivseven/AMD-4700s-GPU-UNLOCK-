/* Single diagnostic owner. The IRQ callback never dereferences this pointer. */
static DEFINE_MUTEX(gfx114_mutex);
static struct amdgpu_ring *gfx114_owner;
static DECLARE_COMPLETION(gfx114_done);

static int gfx10_irq114(struct amdgpu_ring *q, u32 slot, u64 addr,
			struct gfx10_shader94 *shader)
{
	struct amdgpu_device *adev = q->adev;
	struct amdgpu_irq_src *src = &adev->gfx.eop_irq;
	const unsigned int type = AMDGPU_CP_IRQ_COMPUTE_MEC1_PIPE0_EOP;
	const u32 tag = 0x1140cafe;
	u32 before, enabled, after, value;
	unsigned long left;
	int r, put;

	dev_info(adev->dev, "4700S prime: irq114 installed=%u ih=%u initialized=%u type=%u expected=%u\n",
		 adev->irq.installed, adev->irq.ih.enabled, q->fence_drv.initialized,
		 q->fence_drv.irq_type, type);
	if (!adev->irq.installed || !adev->irq.ih.enabled ||
	    !q->fence_drv.initialized || q->fence_drv.irq_src != src ||
	    q->fence_drv.irq_type != type || q->me != 1 || q->pipe || q->queue)
		return -ENODEV;

	mutex_lock(&gfx114_mutex);
	before = RREG32_SOC15(GC, 0, mmCP_ME1_PIPE0_INT_CNTL);
	if (before == U32_MAX) {
		r = -EIO;
		goto unlock;
	}
	r = amdgpu_irq_get(adev, src, type);
	if (r)
		goto unlock;
	enabled = RREG32_SOC15(GC, 0, mmCP_ME1_PIPE0_INT_CNTL);
	if (enabled == U32_MAX ||
	    !(enabled & CP_ME1_PIPE0_INT_CNTL__TIME_STAMP_INT_ENABLE_MASK)) {
		r = -EIO;
		goto release;
	}
	r = amdgpu_ring_alloc(q, 8);
	if (r)
		goto release;
	WRITE_ONCE(adev->wb.wb[slot], cpu_to_le32(~tag));
	dma_wmb();
	reinit_completion(&gfx114_done);
	WRITE_ONCE(gfx114_owner, q);
	amdgpu_ring_emit_fence(q, addr, tag, AMDGPU_FENCE_FLAG_INT);
	amdgpu_ring_commit(q);
	left = wait_for_completion_timeout(&gfx114_done, msecs_to_jiffies(100));
	WRITE_ONCE(gfx114_owner, NULL);
	dma_rmb();
	value = le32_to_cpu(READ_ONCE(adev->wb.wb[slot]));
	r = gfx10_kcq93_state(q, "after-irq", true);
	if (!left)
		r = -ETIMEDOUT;
	else if (value != tag)
		r = -EIO;
	dev_info(adev->dev, "4700S prime: irq114 delivered=%u wb=%#x expected=%#x rc=%d\n",
		 !!left, value, tag, r);
	if (!r) {
		u32 start = q->fence_drv.sync_seq;
		u32 emitted, completed;
		int check;

		if (q->sched.ready || !q->funcs->test_ib ||
		    atomic_read(&q->fence_drv.last_seq) != start) {
			r = -EINVAL;
			goto release;
		}
		/* Normal ring readiness test, limited to this mapped KCQ.
		 * Keep its EOP interrupt enabled until the native fence signals.
		 */
		r = amdgpu_ring_test_helper(q);
		if (!r)
			r = amdgpu_ring_test_ib(q, msecs_to_jiffies(500));
		emitted = q->fence_drv.sync_seq;
		completed = atomic_read(&q->fence_drv.last_seq);
		check = gfx10_kcq93_state(q, "after-native-ib", true);
		if (!r && (check || emitted != start + 1 || completed != emitted))
			r = -EIO;
		dev_info(adev->dev, "4700S prime: native115 start=%u emitted=%u completed=%u check=%d rc=%d\n",
			 start, emitted, completed, check, r);
		if (!r)
			r = gfx10_shader94_run(q, shader, slot, addr);
		q->sched.ready = false;
	}
release:
	put = amdgpu_irq_put(adev, src, type);
	after = RREG32_SOC15(GC, 0, mmCP_ME1_PIPE0_INT_CNTL);
	dev_info(adev->dev, "4700S prime: irq114 pipe0=%#x/%#x/%#x put=%d\n",
		 before, enabled, after, put);
	if (!r && (put || after != before))
		r = -EIO;
unlock:
	mutex_unlock(&gfx114_mutex);
	return r;
}

