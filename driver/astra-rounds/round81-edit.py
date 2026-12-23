from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round80-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
def sub(a,c):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,c)
sub('static bool prime_fetch_detail;', '''static unsigned int prime_rb_mode;
module_param_named(prime_rb_mode, prime_rb_mode, uint, 0444);
MODULE_PARM_DESC(prime_rb_mode, "13fd ring trial with async_gfx_ring=0: 1 legacy doorbell, 2 direct WPTR");
static bool prime_fetch_detail;''')
a=s.index('	dev_info(adev->dev, "4700S prime: ring80 %s')
s=s[:a]+'''	dev_info(adev->dev, "4700S prime: ring81 %s async=%d rings=%u db=%u idx=%#x ctrl=%#x range=%#x/%#x status=%#x roq123=%#x/%#x/%#x avail2=%#x hqd=%#x mapped=%#x\\n",
		 phase, amdgpu_async_gfx_ring, adev->gfx.num_gfx_rings,
		 adev->gfx.gfx_ring[0].use_doorbell, adev->gfx.gfx_ring[0].doorbell_index,
		 RREG32_SOC15(GC, 0, mmCP_RB_DOORBELL_CONTROL),
		 RREG32_SOC15(GC, 0, mmCP_RB_DOORBELL_RANGE_LOWER),
		 RREG32_SOC15(GC, 0, mmCP_RB_DOORBELL_RANGE_UPPER),
		 RREG32_SOC15(GC, 0, mmCP_RB_STATUS),
		 RREG32_SOC15(GC, 0, mmCP_ROQ1_THRESHOLDS),
		 RREG32_SOC15(GC, 0, mmCP_ROQ2_THRESHOLDS),
		 RREG32_SOC15(GC, 0, mmCP_ROQ3_THRESHOLDS), RREG32_SOC15(GC, 0, mmCP_ROQ2_AVAIL),
		 RREG32_SOC15(GC, 0, mmCP_GFX_HQD_ACTIVE), RREG32_SOC15(GC, 0, mmCP_GFX_HQD_MAPPED));
'''+s[a:]
a=s.index('	r = gfx_v10_0_cp_gfx_enable(adev, true);',s.index('static int gfx_v10_0_cp_gfx_start(struct amdgpu_device *adev)\n{'))
s=s[:a]+'''	if (prime_rb_mode && prime_ring_trial && atom75_enabled() &&
	    gfx10_atom_trace_enabled(adev) && gfx10_4700s_tcc_profile(adev)) {
		u32 db = RREG32_SOC15(GC, 0, mmCP_RB_DOORBELL_CONTROL);

		gfx10_ring80_status(adev, "halted");
		if (db == U32_MAX || !!(db & CP_RB_DOORBELL_CONTROL__DOORBELL_EN_MASK) !=
		    (prime_rb_mode == 1) || (prime_rb_mode == 1 &&
		    REG_GET_FIELD(db, CP_RB_DOORBELL_CONTROL, DOORBELL_OFFSET) !=
		    adev->gfx.gfx_ring[0].doorbell_index))
			return -EIO;
	}

'''+s[a:]
sub('	const u32 cookie = 0x7600cafe;', '''	const u32 cookie = 0x7600cafe;
	bool saved_doorbell = ring->use_doorbell;''')
a=s.index('	saved = RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE);',s.index('static int gfx10_13fd_ring_trial('))
s=s[:a]+'''	if (prime_rb_mode && (prime_rb_mode > 2 || amdgpu_async_gfx_ring ||
	    !prime_scratch_first || !prime_ring_perf || !prime_fetch_detail ||
	    prime_aux_ic != 2 || !saved_doorbell))
		return -EINVAL;
'''+s[a:]
sub('	dma_wmb();\n	r = gfx_v10_0_cp_resume(adev);','''	dma_wmb();
	if (prime_rb_mode == 2)
		ring->use_doorbell = false;
	r = gfx_v10_0_cp_resume(adev);''')
sub('	halt = gfx_v10_0_cp_gfx_enable(adev, false);','''	halt = gfx_v10_0_cp_gfx_enable(adev, false);
	ring->use_doorbell = saved_doorbell;''')
Path('gfx_v10_0.c').write_text(s)
