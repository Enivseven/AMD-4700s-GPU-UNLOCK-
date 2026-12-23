from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('	u32 last_ib_vmid, target;', '	u32 last_ib_vmid, target, salt131;')
a='static int gfx10_shader98_once('
sub(a,r'''/* Report RLC policy and status separately. The mask polarity and indexing
 * are not specified by the GC10.1 field definitions. No power writes.
 */
static void gfx10_power131(struct amdgpu_device *adev, const char *phase, u32 target)
{
	u32 ctl, automatic, dyn, req, stat, changes, wgp, pending, aon, lb;

	if (adev->pdev->device != 0x13fd || !prime_compute_bind)
		return;
	ctl = RREG32_SOC15(GC, 0, mmRLC_PG_CNTL);
	automatic = RREG32_SOC15(GC, 0, mmRLC_AUTO_PG_CTRL);
	dyn = RREG32_SOC15(GC, 0, mmRLC_DYN_PG_STATUS);
	req = RREG32_SOC15(GC, 0, mmRLC_DYN_PG_REQUEST);
	stat = RREG32_SOC15(GC, 0, mmRLC_STATIC_PG_STATUS);
	changes = RREG32_SOC15(GC, 0, mmRLC_RLCS_PG_CHANGE_STATUS);
	wgp = RREG32_SOC15(GC, 0, mmRLC_RLCS_WGP_STATUS);
	pending = RREG32_SOC15(GC, 0, mmRLC_WGP_STATUS);
	aon = RREG32_SOC15(GC, 0, mmRLC_PG_ALWAYS_ON_WGP_MASK);
	lb = RREG32_SOC15(GC, 0, mmRLC_LB_WGP_STAT);
	dev_info(adev->dev, "4700S prime: power131 phase=%s target=%u ctl=%#x auto=%#x dyn=%#x req=%#x static=%#x change=%#x wgp=%#x pending=%#x aon=%#x lb=%#x\n",
		 phase, target, ctl, automatic, dyn, req, stat, changes, wgp, pending, aon, lb);
}

'''+a)
a='	r = gfx_v10_0_rlc_resume(adev);'
sub(a,'	gfx10_power131(adev, "before_rlc", 0);\n'+a+'\n	if (!r)\n		gfx10_power131(adev, "after_rlc", 0);')
a='		r = gfx10_shader98_once(q, s, trial, entity);'
sub(a,'		gfx10_power131(adev, "pre", s->target);\n'+a+'\n		gfx10_power131(adev, r ? "error" : "post", s->target);')
a='		/* Stable second entry point, one s_endpgm and no data accesses. */'
sub(a,r'''		/* Distinct input vectors for each completed baseline batch. */
		s->salt131 = !s->target && prime_compute_bind ? start * 0x9e3779b9U : 0;
		dev_info(adev->dev, "4700S prime: input131 target=%u start=%u salt=%#x\n",
			 s->target, start, s->salt131);
'''+a)
sub('v[2 * i] = 0x9e3779b9U * (i + 1) ^ (t + 1);','v[2 * i] = (0x9e3779b9U * (i + 1) ^ (t + 1)) + s->salt131;')
sub('u32 x = 0x9e3779b9U * (i + 1) ^ trial;', 'u32 x = (0x9e3779b9U * (i + 1) ^ trial) + s->salt131;')
p.write_text(s)
