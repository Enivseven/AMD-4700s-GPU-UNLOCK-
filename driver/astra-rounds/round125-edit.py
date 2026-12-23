from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
a=s.index('static int gfx10_shader98_once')
z=s.index('static int gfx10_midpoint100',a)
t=s[a:z].replace('bool survey = s->target == 41;', '''bool survey = s->target == 41;
	bool end_only = s->target >= 42;
	u64 entry = GFX119_VA + (end_only ? 1024 : 0);''')
t=t.replace('lanes = (survey ? 1024 : groups[trial - 1]) * 32;', 'lanes = end_only ? 32 : (survey ? 1024 : groups[trial - 1]) * 32;')
t=t.replace('for (; i < bytes / sizeof(*mem); i++)','''/* Stable second entry point, one s_endpgm and no data accesses. */
		mem[1024 / sizeof(*mem)] = 0xbf810000;
		for (; i < bytes / sizeof(*mem); i++)''')
t=t.replace('GFX119_VA, dst, lanes);','entry, dst, lanes);').replace('GFX119_VA >> 8','entry >> 8')
t=t.replace('u32 idx = s->target - 1;', 'u32 idx = s->target - (end_only ? 42 : 1);')
t=t.replace('dma_rmb();\n\tfor (i = 0; i < lanes; i++)',r'''dma_rmb();
	if (end_only) {
		for (i = 0; i < GFX113_HALF / sizeof(*out); i++)
			guards += READ_ONCE(out[i]) != 0xcafedead;
		if (r > 0) {
			s->last_ib_vmid = vmid;
			r = gfx10_hqd121(q, "after-end", true, vmid);
		}
		dev_info(adev->dev, "4700S prime: end125 target=%u bit_index=%u entry=%#llx changed=%u completed=%u rc=%d\n",
			 s->target, s->target - 42, entry, guards, completed, r);
		return r ? r : (guards ? -EIO : 0);
	}
	for (i = 0; i < lanes; i++)''')
assert 'end125 target' in t and t.count('entry >> 8')==2
s=s[:a]+t+s[z:]
s=s.replace('target > 41)', 'target > 81)').replace('if (target == 41 && !prime_wide_mqd)', 'if (target >= 41 && !prime_wide_mqd)')
s=s.replace('for (trial = 1; trial <= GFX102_TRIALS; trial++) {','for (trial = 1; trial <= (s->target >= 42 ? 1 : GFX102_TRIALS); trial++) {')
s=s.replace('u32 lb[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };','''u32 lb[4] = { U32_MAX, U32_MAX, U32_MAX, U32_MAX };
	u32 active[4] = {}, counts[4] = {};''')
s=s.replace('lb[i] = RREG32_SOC15(GC, 0, mmSPI_LB_WGP_MASK);','''lb[i] = RREG32_SOC15(GC, 0, mmSPI_LB_WGP_MASK);
			active[i] = RREG32_SOC15(GC, 0, mmSPI_CSQ_WF_ACTIVE_STATUS);
			counts[i] = RREG32_SOC15(GC, 0, mmSPI_CSQ_WF_ACTIVE_COUNT_0);''')
s=s.replace('dev_info(adev->dev, "4700S prime: spi124 trial=',r'''if (saved != U32_MAX)
		dev_info(adev->dev, "4700S prime: spi125 trial=%u active=%#x/%#x/%#x/%#x count0=%#x/%#x/%#x/%#x\n",
			 trial, active[0], active[1], active[2], active[3],
			 counts[0], counts[1], counts[2], counts[3]);
	dev_info(adev->dev, "4700S prime: rlc125 trial=%u lb=%#x pending=%#x init=%#x always=%#x aon=%#x max_pg=%#x stat=%#x\n",
		 trial, RREG32_SOC15(GC, 0, mmRLC_LB_CNTL),
		 RREG32_SOC15(GC, 0, mmRLC_WGP_STATUS),
		 RREG32_SOC15(GC, 0, mmRLC_LB_INIT_WGP_MASK),
		 RREG32_SOC15(GC, 0, mmRLC_LB_ALWAYS_ACTIVE_WGP_MASK),
		 RREG32_SOC15(GC, 0, mmRLC_PG_ALWAYS_ON_WGP_MASK),
		 RREG32_SOC15(GC, 0, mmRLC_MAX_PG_WGP),
		 RREG32_SOC15(GC, 0, mmRLC_LB_WGP_STAT));
	dev_info(adev->dev, "4700S prime: spi124 trial=''')
p.write_text(s)
