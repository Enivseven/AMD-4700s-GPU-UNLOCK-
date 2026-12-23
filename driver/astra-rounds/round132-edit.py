from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
a='static int gfx10_shader98_once('
sub(a,r'''/* Observed raw (SA << 4 | WGP_ID) codes from map20.log. Some requests
 * alias. Never use this table to infer a physical CU count.
 */
static const u8 raw132[10] = { 0, 1, 2, 8, 9, 24, 25, 0, 9, 16 };

static bool gfx10_ramp132(u32 target)
{
	return target >= 304 && target <= 320 && !(target % 4);
}

'''+a)
sub('bool survey = s->target == 41;', '''bool survey = gfx10_ramp132(s->target);
	u32 width = survey ? (s->target - 300) / 4 : 0;
	u32 raw_seen[2] = {}, allowed = 0;''')
sub('bool single = s->target >= 42;', 'bool single = s->target >= 42 && !survey;')
sub('lanes = single ? 32 : (survey ? 1024 : groups[trial - 1]) * 32;', '''lanes = single ? 32 : (survey ? (4U << (trial - 1)) : groups[trial - 1]) * 32;
	if (survey)
		for (i = 0; i < width; i++)
			allowed |= BIT(raw132[i]) | BIT(raw132[5 + i]);''')
sub('(survey ? 1024 : groups[t])','(survey ? (4U << t) : groups[t])')
sub('''		/* Even CU selection bits across all 20 WGP positions. */
		IB112(0x01550155);
		IB112(0x01550155);''',r'''		u32 bits = 0x155 & (BIT(2 * width) - 1);

		bits |= bits << 16;
		dev_info(adev->dev, "4700S prime: ramp132 target=%u groups=%u per_se=%#x allowed=%#x\n",
			 s->target, lanes / 32, bits, allowed);
		IB112(bits);
		IB112(bits);''')
sub('sa != (position / 10) % 2 || wgp != (position % 10) / 2 ||','((sa << 4) | wgp) != raw132[position / 2 % 10] ||')
sub('''		if (se >= 2 || sa >= 2 || wgp >= 5 ||
		    (!survey && (s->target ? (se * 10 + sa * 5 + wgp != (s->target - 1) / 2) :
		     (!(prime_shader_se & BIT(se)) || !(prime_shader_sa & BIT(sa)) || wgp)))) {''','''		if (se >= 2 || sa >= 2) {
			outside++;
			continue;
		}
		raw_seen[se] |= BIT(sa * 16 + wgp);
		if (survey ? !(allowed & BIT(sa * 16 + wgp)) :
		    s->target ? (se != (s->target - 1) / 20 ||
				 sa * 16 + wgp != raw132[(s->target - 1) / 2 % 10]) :
		    (!(prime_shader_se & BIT(se)) || !(prime_shader_sa & BIT(sa)) || wgp)) {''')
sub('masks[se][sa] |= BIT(wgp * 4 + simd);','masks[se][sa] |= BIT((wgp & 7) * 4 + simd);')
a='	for (i = 2 * lanes; i < GFX113_HALF / sizeof(*out); i++) {'
sub(a,r'''	dev_info(adev->dev, "4700S prime: raw132 target=%u trial=%u se0=%#x se1=%#x\n",
		 s->target, trial, raw_seen[0], raw_seen[1]);
'''+a)
sub('s->target >= 42 ? 1 : GFX102_TRIALS','s->target >= 42 && !gfx10_ramp132(s->target) ? 1 : GFX102_TRIALS')
a='static ssize_t compute_test_store('
sub(a,r'''/* One policy per binding. Modes 910..913 share CC, AON, LB and MAX.
 * Bit 0 adds static PG, bit 1 adds the SPI mask. Compare fresh boots.
 */
static int gfx10_wake132(struct amdgpu_device *adev, u32 mode)
{
	u32 saved, pg, i, cc, spi, aon, old_spi[4], rb, lb, maxpg;
	int r = 0;

	if (adev->pdev->device != 0x13fd || !prime_compute_bind || !prime_wide_mqd ||
	    adev->gfx.config.max_shader_engines != 2 ||
	    adev->gfx.config.max_sh_per_se != 2 ||
	    adev->gfx.config.max_cu_per_sh != 10 ||
	    adev->gfx.rlc.in_safe_mode[0] || !adev->gfx.rlc.funcs->is_rlc_enabled(adev))
		return -EINVAL;
	gfx10_power131(adev, "before_wake", mode);
	amdgpu_gfx_rlc_enter_safe_mode(adev, 0);
	rb = RREG32_SOC15(GC, 0, mmRLC_SAFE_MODE);
	pg = RREG32_SOC15(GC, 0, mmRLC_PG_CNTL);
	dev_info(adev->dev, "4700S prime: wake132 mode=%u safe=%u cmd=%#x pg=%#x\n",
		 mode, adev->gfx.rlc.in_safe_mode[0], rb, pg);
	if ((rb & RLC_SAFE_MODE__CMD_MASK) || pg != 0x800000) {
		r = -EIO;
		goto leave;
	}
	mutex_lock(&adev->grbm_idx_mutex);
	saved = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
	if (saved == U32_MAX) {
		r = -EIO;
		goto unlock;
	}
	for (i = 0; i < 4; i++) {
		gfx_v10_0_select_se_sh(adev, i / 2, i % 2, U32_MAX, 0);
		old_spi[i] = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);
		if (old_spi[i] != 0xffff ||
		    RREG32_SOC15(GC, 0, mmCC_GC_SHADER_ARRAY_CONFIG) != 0xffe00000 ||
		    RREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG)) {
			r = -EIO;
			goto restore;
		}
	}
	WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved);
	if (mode & 1) {
		pg |= RLC_PG_CNTL__STATIC_PER_WGP_PG_ENABLE_MASK;
		WREG32_SOC15(GC, 0, mmRLC_PG_CNTL, pg);
	}
	for (i = 0; i < 4; i++) {
		gfx_v10_0_select_se_sh(adev, i / 2, i % 2, U32_MAX, 0);
		WREG32_SOC15(GC, 0, mmCC_GC_SHADER_ARRAY_CONFIG, 0);
		if ((mode - 910) & 2)
			WREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK, 0x1f);
		WREG32_SOC15(GC, 0, mmRLC_PG_ALWAYS_ON_WGP_MASK, 0x1f);
	}
restore:
	WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved);
unlock:
	mutex_unlock(&adev->grbm_idx_mutex);
	if (!r) {
		WREG32_SOC15(GC, 0, mmRLC_LB_ALWAYS_ACTIVE_WGP_MASK, 0x1f);
		WREG32_SOC15(GC, 0, mmRLC_MAX_PG_WGP, 0x14);
	}
leave:
	amdgpu_gfx_rlc_exit_safe_mode(adev, 0);
	if (r)
		return r;
	msleep(50);
	gfx10_power131(adev, "after_wake", mode);
	rb = RREG32_SOC15(GC, 0, mmRLC_PG_CNTL);
	lb = RREG32_SOC15(GC, 0, mmRLC_LB_ALWAYS_ACTIVE_WGP_MASK);
	maxpg = RREG32_SOC15(GC, 0, mmRLC_MAX_PG_WGP);
	if (rb != pg || lb != 0x1f || maxpg != 0x14)
		r = -EIO;
	mutex_lock(&adev->grbm_idx_mutex);
	saved = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
	if (saved == U32_MAX)
		r = -EIO;
	else {
		for (i = 0; i < 4; i++) {
			gfx_v10_0_select_se_sh(adev, i / 2, i % 2, U32_MAX, 0);
			cc = RREG32_SOC15(GC, 0, mmCC_GC_SHADER_ARRAY_CONFIG);
			spi = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);
			aon = RREG32_SOC15(GC, 0, mmRLC_PG_ALWAYS_ON_WGP_MASK);
			if (cc != 0xffe00000 || spi != (((mode - 910) & 2) ? 0x1f : old_spi[i]) || aon != 0x1f)
				r = -EIO;
			dev_info(adev->dev, "4700S prime: wake132 bank=%u cc=%#x spi=%#x aon=%#x\n", i, cc, spi, aon);
		}
		WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved);
	}
	mutex_unlock(&adev->grbm_idx_mutex);
	dev_info(adev->dev, "4700S prime: wake132 mode=%u pg=%#x lb=%#x max=%#x rc=%d\n", mode, rb, lb, maxpg, r);
	return r;
}

'''+a)
sub('u32 last_ib_vmid, target, salt131;', 'u32 last_ib_vmid, target, salt131, wake132, ramp132;')
sub('kstrtouint(buf, 10, &target) || target > 241','''kstrtouint(buf, 10, &target) || target == 41 ||
	    (target > 241 && !gfx10_ramp132(target) && (target < 910 || target > 913))''')
a='	r = amdgpu_irq_get(adev, q->fence_drv.irq_src, q->fence_drv.irq_type);'
idx=s.index(a,s.index('static ssize_t compute_test_store('))
s=s[:idx]+'''	if (target >= 910) {
		if (d->shader.wake132) {
			r = -EALREADY;
			goto out;
		}
		r = gfx10_wake132(adev, target);
		if (!r)
			d->shader.wake132 = target;
		goto finish;
	}
	if (gfx10_ramp132(target) &&
	    (d->shader.wake132 != 913 || target != 304 + d->shader.ramp132)) {
		r = -EINVAL;
		goto out;
	}
'''+s[idx:]
sub('finish:\n	compute122_failed = !!r;', '''finish:
	if (!r && gfx10_ramp132(target))
		d->shader.ramp132 += 4;
	compute122_failed = !!r;''')
sub('			compute122_failed = false;', '''			d->shader.wake132 = 0;
			d->shader.ramp132 = 0;
			compute122_failed = false;'''.replace('d->shader','d->shader'))
p.write_text(s)
