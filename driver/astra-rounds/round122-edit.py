from pathlib import Path as P
P('compute122.h').write_text('''/* SPDX-License-Identifier: MIT */
#ifndef AMDGPU_COMPUTE122_H
#define AMDGPU_COMPUTE122_H
bool compute122_active(struct amdgpu_device *adev);
int compute122_register(struct amdgpu_device *adev);
void compute122_stop(struct amdgpu_device *adev);
#endif
''')
def read(name):
 return P(name).read_text().replace('#include "amdgpu.h"','#include "amdgpu.h"\n#include "compute122.h"',1)
p='gfx_v10_0.c'
s=read(p)
s=s.replace('static bool prime_shader_trial;', '''static bool prime_compute_bind;
module_param_named(prime_compute_bind, prime_compute_bind, bool, 0444);
MODULE_PARM_DESC(prime_compute_bind, "13fd only: hold a tested KCQ for fixed kernel workloads");
static bool prime_shader_trial;''')
s=s.replace('u32 last_ib_vmid;', 'u32 last_ib_vmid, target;')
s=s.replace('/* Mirror the diagnostic MQD limits in the dispatch context. */','/* Target 0 is the probed mask. 1..40 request one thread-management bit. */')
s=s.replace('IB112(gfx10_array110(0));\n\tIB112(gfx10_array110(1));','''if (s->target) {
		u32 idx = s->target - 1;
		u32 bit = BIT(idx % 10 + ((idx / 10) % 2) * 16);

		IB112(idx < 20 ? bit : 0);
		IB112(idx >= 20 ? bit : 0);
	} else {
		IB112(gfx10_array110(0));
		IB112(gfx10_array110(1));
	}''')
s=s.replace('if (se >= 2 || !(prime_shader_se & BIT(se)) ||\n\t\t    !(prime_shader_sa & BIT(sa)) || wgp) {','''if (se >= 2 || sa >= 2 || wgp >= 5 ||
		    (s->target ? (se * 10 + sa * 5 + wgp != (s->target - 1) / 2) :
		     (!(prime_shader_se & BIT(se)) || !(prime_shader_sa & BIT(sa)) || wgp))) {''')
s=s.replace('(!mapped && trial == 1)', '(!mapped && !s->last_ib_vmid)')
i=s.index('r = amdgpu_bo_create_kernel',s.index('static int gfx10_shader94_run'))
j=s.index('/* Each job',i)
s=s[:i]+'''if (!s->bo) {
		r = amdgpu_bo_create_kernel(adev, bytes, PAGE_SIZE,
					    AMDGPU_GEM_DOMAIN_GTT, &s->bo, &s->gpu, &s->cpu);
		if (r)
			return r;
		r = gfx10_vm119_map(q, s);
		if (r)
			return r;
	} else if (!s->vm || !s->va || s->owner != q) {
		return -EINVAL;
	}
	'''+s[j:]
i=s.index('if (!sched->ready || sched->ops')
j=s.index('r = drm_sched_entity_init',i)
s=s[:i]+'''if (!sched->ready || q->no_scheduler || !q->num_hw_submission ||
	    !q->fence_drv.initialized)
		return -EINVAL;
	if (!shader->owner) {
		if (sched->ops)
			return -EBUSY;
		r = drm_sched_init(sched, &args);
		if (r) {
			sched->ops = NULL;
			return r;
		}
		shader->owner = q;
	} else if (shader->owner != q || sched->ops != &amdgpu_sched_ops ||
		   atomic_read(&sched->credit_count)) {
		return -EBUSY;
	}
	'''+s[j:]
i=s.index('static int gfx10_kcq93_trial(')
s=s[:i]+r'''/* One opt-in board, no DRM opens, no user-supplied GPU commands. */
static DEFINE_MUTEX(compute122_lock);
static struct gfx10_deferred96 *compute122_ctx;
static struct amdgpu_device *compute122_dev;
static bool compute122_failed;

bool compute122_active(struct amdgpu_device *adev)
{
	return READ_ONCE(compute122_dev) == adev;
}

static ssize_t compute_test_store(struct device *dev, struct device_attribute *attr,
				  const char *buf, size_t count)
{
	struct gfx10_deferred96 *d;
	struct amdgpu_device *adev;
	struct amdgpu_ring *q;
	unsigned int target;
	int r, put;

	if (!capable(CAP_SYS_ADMIN))
		return -EPERM;
	if (kstrtouint(buf, 10, &target) || target > 40)
		return -EINVAL;
	mutex_lock(&compute122_lock);
	d = compute122_ctx;
	r = -ENODEV;
	if (!d || d->adev->dev != dev || compute122_failed)
		goto out;
	adev = d->adev;
	q = d->shader.owner;
	dev_info(dev, "4700S prime: bound122 begin target=%u seq=%u\n",
		 target, q->fence_drv.sync_seq);
	r = gfx10_hqd121(q, "bound", true, d->shader.last_ib_vmid);
	if (r)
		goto finish;
	r = amdgpu_irq_get(adev, q->fence_drv.irq_src, q->fence_drv.irq_type);
	if (r)
		goto finish;
	d->shader.target = target;
	q->sched.ready = true;
	r = gfx10_sched119(q, &d->shader, d->slot, adev->wb.gpu_addr + 4ULL * d->slot);
	q->sched.ready = false;
	put = amdgpu_irq_put(adev, q->fence_drv.irq_src, q->fence_drv.irq_type);
	if (!r)
		r = put;
finish:
	compute122_failed = !!r;
	dev_info(dev, "4700S prime: bound122 end target=%u seq=%u rc=%d\n",
		 target, q->fence_drv.sync_seq, r);
out:
	mutex_unlock(&compute122_lock);
	return r ? r : count;
}
static DEVICE_ATTR_WO(compute_test);

int compute122_register(struct amdgpu_device *adev)
{
	return device_create_file(adev->dev, &dev_attr_compute_test);
}

void compute122_stop(struct amdgpu_device *adev)
{
	struct gfx10_deferred96 *d;
	struct amdgpu_ring *q;
	bool issued = false;
	int r, check, stop;

	device_remove_file(adev->dev, &dev_attr_compute_test);
	mutex_lock(&compute122_lock);
	d = compute122_ctx;
	if (!d || d->adev != adev)
		goto out;
	WRITE_ONCE(compute122_dev, NULL);
	compute122_ctx = NULL;
	q = d->shader.owner;
	r = gfx10_kcq93_map(q, false, &issued);
	check = gfx10_kcq93_state(q, "unmapped", false);
	stop = gfx10_kiq89_stop(&adev->gfx.kiq[0].ring);
	if (issued && !r && !check && !stop) {
		gfx10_vm119_fini(adev, &d->shader);
		amdgpu_bo_free_kernel(&d->shader.bo, &d->shader.gpu, &d->shader.cpu);
		amdgpu_device_wb_free(adev, d->slot);
		kfree(d);
		WREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE, 0xffffff00);
		usleep_range(1000, 1200);
		adev->gfx.config.tcc_disabled_mask = gfx10_4700s_tcc_read(adev, false);
	} else {
		dev_err(adev->dev, "4700S prime: bound122 stop unconfirmed\n");
		mutex_lock(&gfx10_pending96_lock);
		list_add_tail(&d->node, &gfx10_pending96);
		mutex_unlock(&gfx10_pending96_lock);
	}
	dev_info(adev->dev, "4700S prime: bound122 unmap=%d issued=%u check=%d stop=%d tcc=%#x\n",
		 r, issued, check, stop, RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE));
out:
	mutex_unlock(&compute122_lock);
}

'''+s[i:]
s=s.replace('unmap_queue:\n\tunload = gfx10_kcq93_map', '''	if (!r && prime_compute_bind && prime_shader_trial && d->shader.owner == q &&
	    d->shader.last_ib_vmid && !amdgpu_runtime_pm) {
		mutex_lock(&compute122_lock);
		if (!compute122_ctx) {
			compute122_failed = false;
			compute122_ctx = d;
			WRITE_ONCE(compute122_dev, adev);
			mutex_unlock(&compute122_lock);
			return 0;
		}
		mutex_unlock(&compute122_lock);
		r = -EBUSY;
	}
unmap_queue:
	unload = gfx10_kcq93_map''')
s=s.replace('r = gfx10_kcq93_trial(adev, &clean);\nstop:', '''r = gfx10_kcq93_trial(adev, &clean);
	if (!r && compute122_active(adev))
		return 0;
stop:''')
assert 'compute122_ctx = d;' in s
P(p).write_text(s)
p='amdgpu_device.c'
s=read(p)
i=s.index('static int amdgpu_device_ip_hw_init_phase2(')
i=s.index('adev->ip_blocks[i].status.hw = true;',i)
s=s[:i]+'''/* The diagnostic owns its queue teardown, not normal GFX hw_fini. */
		if (compute122_active(adev))
			return 0;
		'''+s[i:]
s=s.replace('r = amdgpu_device_ip_hw_init_phase2(adev);','r = amdgpu_device_ip_hw_init_phase2(adev);\n\tif (!r && compute122_active(adev))\n\t\treturn 0;',1)
s=s.replace('r = amdgpu_device_ip_init(adev);','''r = amdgpu_device_ip_init(adev);
	if (!r && compute122_active(adev)) {
		amdgpu_release_ras_context(adev);
		return 0;
	}''',1)
P(p).write_text(s)
p='amdgpu_kms.c'
s=read(p).replace('r = amdgpu_device_init(adev, flags);','r = amdgpu_device_init(adev, flags);\n\tif (!r && compute122_active(adev))\n\t\treturn 0;',1)
P(p).write_text(s)
p='amdgpu_drv.c'
s=read(p).replace('retry_init:\n\tret = drm_dev_register', '''	if (compute122_active(adev)) {
		ret = compute122_register(adev);
		if (!ret) {
			dev_info(adev->dev, "4700S prime: bound122 compute-only ready\\n");
			return 0;
		}
		compute122_stop(adev);
		amdgpu_driver_unload_kms(ddev);
		goto err_pci;
	}

retry_init:
	ret = drm_dev_register''')
for func,code in [('amdgpu_pci_remove','''compute122_stop(adev);
		amdgpu_driver_unload_kms(dev);
		pci_disable_device(pdev);
		pci_wait_for_pending_transaction(pdev);
		return;'''),('amdgpu_pci_shutdown','''compute122_stop(adev);
		pci_clear_master(pdev);
		return;'''),('amdgpu_pmops_prepare','return -EBUSY;')]:
 i=s.index(func+'(')
 i=s.index('\n\n',s.index('struct amdgpu_device *adev =',i))
 s=s[:i]+'''\n
	if (compute122_active(adev)) {
		'''+code+'''
	}'''+s[i:]
assert 'compute122_register(adev)' in s
P(p).write_text(s)
