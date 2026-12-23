from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text().replace('shader118','shader119').replace('sched118','sched119')
a=s.index('struct gfx10_shader94 {')
z=s.index('static int gfx10_shader98_once',a)
s=s[:a]+s[a:z].replace('u64 gpu;', '''u64 gpu, pd;
	struct amdgpu_vm *vm;
	struct amdgpu_bo_va *va;
	struct amdgpu_ring *owner;''')+r'''
#define GFX119_VA 0x40000000ULL

/* Private objects during probe. No user handles or other submitters. */
static int gfx10_vm119_map(struct amdgpu_ring *q, struct gfx10_shader94 *s)
{
	struct amdgpu_device *adev = q->adev;
	struct amdgpu_vm_manager *m = &adev->vm_manager;
	struct amdgpu_vm *vm;
	int r;

	if (!(m->vm_update_mode & AMDGPU_VM_USE_CPU_FOR_GFX) ||
	    !amdgpu_gmc_vram_full_visible(&adev->gmc) ||
	    GFX119_VA <= adev->gmc.gart_end || m->vm_pte_num_scheds ||
	    m->vm_pte_scheds[0])
		return -EINVAL;
	vm = kzalloc(sizeof(*vm), GFP_KERNEL);
	if (!vm)
		return -ENOMEM;
	/* CPU PT updates, no SDMA. Supply a live scheduler for VM entity
	 * lifetime only. No SDMA packets are emitted on the compute queue.
	 */
	m->vm_pte_scheds[0] = &q->sched;
	m->vm_pte_num_scheds = 1;
	r = amdgpu_vm_init(adev, vm, -1, 0);
	m->vm_pte_num_scheds = 0;
	m->vm_pte_scheds[0] = NULL;
	if (r) {
		kfree(vm);
		return r;
	}
	s->vm = vm;
	r = amdgpu_bo_reserve(vm->root.bo, false);
	if (r)
		return r;
	r = amdgpu_bo_reserve(s->bo, false);
	if (r)
		goto root;
	r = dma_resv_reserve_fences(vm->root.bo->tbo.base.resv, 4);
	if (r)
		goto out;
	s->va = amdgpu_vm_bo_add(adev, vm, s->bo);
	if (!s->va) {
		r = -ENOMEM;
		goto out;
	}
	r = amdgpu_vm_bo_map(adev, s->va, GFX119_VA, 0, PAGE_SIZE,
			     AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_EXECUTABLE);
	if (!r)
		r = amdgpu_vm_bo_map(adev, s->va, GFX119_VA + PAGE_SIZE, PAGE_SIZE,
				     GFX112_IB_START - PAGE_SIZE,
				     AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE);
	if (!r)
		r = amdgpu_vm_bo_map(adev, s->va, GFX119_VA + GFX112_IB_START,
				     GFX112_IB_START, GFX102_BYTES - GFX112_IB_START,
				     AMDGPU_VM_PAGE_READABLE);
	if (!r)
		r = amdgpu_vm_bo_update(adev, s->va, false);
	if (!r)
		r = amdgpu_vm_update_pdes(adev, vm, false);
	if (!r) {
		s->pd = amdgpu_gmc_pd_addr(vm->root.bo);
		if (!s->pd || s->pd == AMDGPU_BO_INVALID_OFFSET ||
		    dma_fence_get_status(vm->last_update) <= 0 ||
		    dma_fence_get_status(s->va->last_pt_update) <= 0)
			r = -EIO;
	}
out:
	amdgpu_bo_unreserve(s->bo);
root:
	amdgpu_bo_unreserve(vm->root.bo);
	dev_info(adev->dev, "4700S prime: vm119 gart=%#llx va=%#llx pd=%#llx cpu=%u rc=%d\n",
		 s->gpu, GFX119_VA, s->pd, vm->use_cpu_for_update, r);
	return r;
}

static void gfx10_vm119_fini(struct amdgpu_device *adev, struct gfx10_shader94 *s)
{
	if (s->vm) {
		if (s->va) {
			dma_resv_lock(s->vm->root.bo->tbo.base.resv, NULL);
			dma_resv_lock(s->bo->tbo.base.resv, NULL);
			amdgpu_vm_bo_del(adev, s->va);
			dma_resv_unlock(s->bo->tbo.base.resv);
			dma_resv_unlock(s->vm->root.bo->tbo.base.resv);
			s->va = NULL;
		}
		amdgpu_vm_fini(adev, s->vm);
		kfree(s->vm);
		s->vm = NULL;
		dev_info(adev->dev, "4700S prime: vm119 released\n");
	}
	if (s->owner) {
		drm_sched_fini(&s->owner->sched);
		s->owner->sched.ops = NULL;
		s->owner = NULL;
	}
}

'''+s[z:]
a=s.index('static int gfx10_shader98_once')
z=s.index('static int gfx10_midpoint100',a)
t=s[a:z].replace('u32 start = q->fence_drv.sync_seq, completed, mapping = 0;', 'u32 start = q->fence_drv.sync_seq, completed, mapping = 0, vmid = 0;')
i=t.index('dst = s->gpu')
t=t[:i]+t[i:].replace('s->gpu','GFX119_VA')
t=t.replace('amdgpu_job_alloc(adev, NULL, entity','amdgpu_job_alloc(adev, s->vm, entity').replace('job->num_ibs = 1;', 'job->vm_pd_addr = s->pd;\n\tjob->num_ibs = 1;')
i=t.index('/* amdgpu_vm_flush')
j=t.index('\tdma_rmb();',i)
t=t[:i]+r'''if (r > 0) {
		struct amdgpu_vmid_mgr *mgr = &adev->vm_manager.id_mgr[q->vm_hub];
		unsigned int n;

		mutex_lock(&mgr->lock);
		for (n = 1; n < mgr->num_ids; n++) {
			struct amdgpu_vmid *id = &mgr->ids[n];
			struct dma_fence *f = id->last_flush;

			if (id->owner != s->vm->immediate.fence_context ||
			    id->pd_gpu_addr != s->pd || !f ||
			    f->context != adev->fence_context + q->idx ||
			    dma_fence_get_status(f) <= 0)
				continue;
			vmid = n;
			mapping = (u32)f->seqno;
			mapped = mapping == start + 1;
			if (mapped)
				break;
		}
		mutex_unlock(&mgr->lock);
	}
	dev_info(adev->dev, "4700S prime: sched119 trial=%u start=%u emitted=%u completed=%u status=%d mapping=%u verified=%u vmid=%u\n",
		 trial, start, q->fence_drv.sync_seq, completed, r, mapping, mapped, vmid);
	if (r <= 0 || !vmid || (!mapped && trial == 1) ||
	    q->fence_drv.sync_seq != completed || completed != start + 1 + mapped)
		return r < 0 ? r : -EIO;
'''+t[j:]
s=s[:a]+t+s[z:]
s=s.replace('/* Each job has its own output region and guard page. */','''r = gfx10_vm119_map(q, s);
	if (r)
		return r;
	/* Each job has its own output region and guard page. */''')
i=s.index('static int gfx10_sched119(')
j=s.index('/* Keep failed-dispatch memory',i)
t=s[i:j].replace('r = drm_sched_entity_init','shader->owner = q;\n\tr = drm_sched_entity_init')
t=t[:t.index('\tdrm_sched_fini(sched);')]+'\treturn r;\n}\n\n'
s=s[:i]+t+s[j:]
s=s.replace('\t\tamdgpu_bo_free_kernel(&d->shader.bo','\t\tgfx10_vm119_fini(adev, &d->shader);\n\t\tamdgpu_bo_free_kernel(&d->shader.bo').replace('*clean = true;\n\tamdgpu_bo_free_kernel(&d->shader.bo','*clean = true;\n\tgfx10_vm119_fini(adev, &d->shader);\n\tamdgpu_bo_free_kernel(&d->shader.bo')
assert s.count('gfx10_vm119_fini(adev,')==2
p.write_text(s)
