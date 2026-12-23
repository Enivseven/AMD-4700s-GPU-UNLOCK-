static int gfx10_sched118(struct amdgpu_ring *q, struct gfx10_shader94 *shader,
			  u32 slot, u64 addr)
{
	struct drm_gpu_scheduler *sched = &q->sched;
	struct drm_sched_entity entity = {};
	struct drm_sched_init_args args = {
		.ops = &amdgpu_sched_ops,
		.num_rqs = DRM_SCHED_PRIORITY_COUNT,
		.credit_limit = 1,
		/* Per-job wait bounds the trial. No reset worker during probe. */
		.timeout = MAX_SCHEDULE_TIMEOUT,
		.name = q->name,
		.dev = q->adev->dev,
	};
	int r;

	if (!sched->ready || sched->ops || q->no_scheduler ||
	    !q->num_hw_submission || !q->fence_drv.initialized)
		return -EINVAL;
	r = drm_sched_init(sched, &args);
	if (r) {
		sched->ops = NULL;
		return r;
	}
	r = drm_sched_entity_init(&entity, DRM_SCHED_PRIORITY_KERNEL,
				  &sched, 1, NULL);
	if (!r) {
		r = gfx10_shader94_run(q, shader, slot, addr, &entity);
		/* No competing producer. Drain submission before inspecting HW
		 * fences. Never count an aborted fence as a successful job.
		 */
		flush_workqueue(sched->submit_wq);
		if (r && atomic_read(&q->fence_drv.last_seq) != q->fence_drv.sync_seq)
			amdgpu_fence_driver_force_completion(q);
		drm_sched_entity_destroy(&entity);
		flush_workqueue(sched->submit_wq);
		if (!r && atomic_read(&sched->credit_count))
			r = -EIO;
	}
	dev_info(q->adev->dev, "4700S prime: sched118 job_id_count=%lld credits=%d rc=%d\n",
		 atomic64_read(&sched->job_id_count), atomic_read(&sched->credit_count), r);
	drm_sched_fini(sched);
	/* amdgpu_fence_driver_sw_fini tests ops to decide ownership. */
	sched->ops = NULL;
	return r;
}

