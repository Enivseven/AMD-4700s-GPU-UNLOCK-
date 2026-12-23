from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
a=s.index('static int gfx10_shader98_once')
z=s.index('static int gfx10_midpoint100',a)
t=s[a:z]
t=t.replace('u32 lanes;', 'u32 lanes;\n\tbool survey = s->target == 41;')
t=t.replace('lanes = groups[trial - 1] * 32;', 'lanes = (survey ? 1024 : groups[trial - 1]) * 32;')
t=t.replace('i < groups[t] * 32', 'i < (survey ? 1024 : groups[t]) * 32')
t=t.replace('if (s->target) {\n\t\tu32 idx', '''if (survey) {
		/* Even CU selection bits across all 20 WGP positions. */
		IB112(0x01550155);
		IB112(0x01550155);
	} else if (s->target) {
		u32 idx''')
t=t.replace('if (r <= 0 || !vmid || (!mapped && !s->last_ib_vmid) ||\n\t    q->fence_drv.sync_seq != completed || completed != start + 1 + mapped)\n\t\treturn r < 0 ? r : -EIO;', '''if (r <= 0 && r != -ETIMEDOUT)
		return r < 0 ? r : -EIO;
	if (r > 0 && (!vmid || (!mapped && !s->last_ib_vmid) ||
	    q->fence_drv.sync_seq != completed || completed != start + 1 + mapped))
		return -EIO;
	/* On timeout, sample only the still-pinned output. Concurrent GPU
	 * writes can make this incomplete. Never certify a timed-out job.
	 */''')
t=t.replace('(s->target ? (se * 10', '(!survey && (s->target ? (se * 10').replace('BIT(sa)) || wgp))) {','BIT(sa)) || wgp)))) {')
t=t.replace('s->last_ib_vmid = vmid;',r'''if (r == -ETIMEDOUT) {
		dev_info(adev->dev, "4700S prime: partial124 target=%u trial=%u matched=%u/%u missing=%u wrong=%u inconsistent=%u guard_changes=%u outside=%u masks=%#x/%#x/%#x/%#x unconfirmed\n",
			 s->target, trial, good, lanes, missing, wrong, inconsistent,
			 guards, outside, masks[0][0], masks[0][1], masks[1][0], masks[1][1]);
		return r;
	}
	s->last_ib_vmid = vmid;''')
assert t.count('survey')==5 and 'partial124' in t
s=s[:a]+t+s[z:]
s=s.replace('target > 40)', 'target > 41)').replace('if (target && !prime_wide_mqd &&','if (target == 41 && !prime_wide_mqd)\n\t\treturn -ERANGE;\n\tif (target && !prime_wide_mqd &&')
s=s.replace('u32 saved, i, spi[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };','u32 saved, i, spi[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };\n\tu32 lb[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };')
s=s.replace('spi[i] = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);','spi[i] = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);\n\t\t\tlb[i] = RREG32_SOC15(GC, 0, mmSPI_LB_WGP_MASK);')
s=s.replace('dev_info(adev->dev, "4700S prime: shader119 gates trial=',r'''dev_info(adev->dev, "4700S prime: spi124 trial=%u lb_wgp=%#x/%#x/%#x/%#x\n",
		 trial, lb[0], lb[1], lb[2], lb[3]);
	dev_info(adev->dev, "4700S prime: shader119 gates trial=''')
p.write_text(s)
