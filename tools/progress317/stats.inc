/* The native binding is single-board. Store only scalar observations, never
 * device or client pointers. Counters survive close until module unload.
 * A precommit is software intent. Neither it nor a sampled sequence signals
 * a fence, resolves a dependency, or authorizes another submission.
 */
struct native317_counts {
	u64 pre, other_vmid;
	u32 target, processed, written;
	bool sampled;
};

struct native317_stats {
	struct native317_counts gfx, compute;
	u64 other_ring;
};

static DEFINE_SPINLOCK(native317_lock);
static struct native317_stats native317_stats;

static struct native317_counts *native317_select(struct amdgpu_ring *ring)
{
	struct amdgpu_device *adev = ring->adev;

	if (ring == &adev->gfx.gfx_ring[0])
		return &native317_stats.gfx;
	if (ring == &adev->gfx.compute_ring[0])
		return &native317_stats.compute;
	return NULL;
}

/* Called under the same native user-VM condition as the vm218 message. */
void native317_precommit(struct amdgpu_ring *ring, u32 vmid, u32 seq)
{
	struct native317_counts *c = native317_select(ring);
	unsigned long flags;

	spin_lock_irqsave(&native317_lock, flags);
	if (c) {
		c->pre++;
		c->other_vmid += vmid != 1;
		c->target = seq;
		c->sampled = false;
	} else {
		native317_stats.other_ring++;
	}
	spin_unlock_irqrestore(&native317_lock, flags);
}

/* The fence processor already owns a live ring here. Sample the latest
 * values under the lock so concurrent processing cannot publish a stale
 * local sequence over a later observation. No MMIO or fence callbacks.
 */
void native317_progress(struct amdgpu_ring *ring)
{
	struct amdgpu_fence_driver *drv = &ring->fence_drv;
	struct native317_counts *c = native317_select(ring);
	unsigned long flags;

	if (!c || !drv->cpu_addr)
		return;
	spin_lock_irqsave(&native317_lock, flags);
	c->processed = (u32)atomic_read(&drv->last_seq);
	c->written = le32_to_cpu(READ_ONCE(*drv->cpu_addr));
	c->sampled = true;
	spin_unlock_irqrestore(&native317_lock, flags);
}

static int native317_get(char *buf, const struct kernel_param *kp)
{
	struct native317_stats s;
	unsigned long flags;
	int blocked;

	if (!native180_authorized())
		return -EACCES;
	spin_lock_irqsave(&native317_lock, flags);
	s = native317_stats;
	blocked = atomic_read(&native198_fault);
	spin_unlock_irqrestore(&native317_lock, flags);

	return scnprintf(buf, PAGE_SIZE,
			 "v=1 blocked=%d other=%llu "
			 "gfx=%llu,%llu,%u,%u,%u,%u compute=%llu,%llu,%u,%u,%u,%u\n",
			 blocked, s.other_ring,
			 s.gfx.pre, s.gfx.other_vmid, s.gfx.target,
			 s.gfx.processed, s.gfx.written, s.gfx.sampled,
			 s.compute.pre, s.compute.other_vmid, s.compute.target,
			 s.compute.processed, s.compute.written, s.compute.sampled);
}

static const struct kernel_param_ops native317_ops = {
	.get = native317_get,
};
module_param_cb(prime_progress317, &native317_ops, NULL, 0444);
MODULE_PARM_DESC(prime_progress317, "13fd native precommit counts and last observed fence sequences");

