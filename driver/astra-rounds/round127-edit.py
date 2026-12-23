from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
anchor='static void gfx10_gates104('
func=r'''/* Instance numbers are raw GRBM views, not proven physical CU IDs. */
static void gfx10_tcp127(struct amdgpu_device *adev, u32 target, const char *phase)
{
	u32 saved, i, v[8][9];

	mutex_lock(&adev->grbm_idx_mutex);
	saved = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
	if (saved != U32_MAX) {
		for (i = 0; i < ARRAY_SIZE(v); i++) {
			gfx_v10_0_select_se_sh(adev, i / 4, (i / 2) % 2, i % 2, 0);
			v[i][0] = RREG32_SOC15(GC, 0, mmTCP_STATUS);
			v[i][1] = RREG32_SOC15(GC, 0, mmTCP_UTCL0_STATUS);
			v[i][2] = RREG32_SOC15(GC, 0, mmTCP_CREDIT);
			v[i][3] = RREG32_SOC15(GC, 0, mmTCP_CNTL);
			v[i][4] = RREG32_SOC15(GC, 0, mmTCP_UTCL0_CNTL1);
			v[i][5] = RREG32_SOC15(GC, 0, mmTCP_UTCL0_CNTL2);
			v[i][6] = RREG32_SOC15(GC, 0, mmGL1C_STATUS);
			v[i][7] = RREG32_SOC15(GC, 0, mmGCRD_SA_TARGETS_DISABLE);
			v[i][8] = RREG32_SOC15(GC, 0, mmUTCL1_UTCL0_INVREQ_DISABLE);
		}
		WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved);
	}
	mutex_unlock(&adev->grbm_idx_mutex);
	if (saved == U32_MAX) {
		dev_info(adev->dev, "4700S prime: tcp127 target=%u phase=%s index unavailable\n",
			 target, phase);
		return;
	}
	for (i = 0; i < ARRAY_SIZE(v); i++)
		dev_info(adev->dev, "4700S prime: tcp127 target=%u phase=%s se=%u sa=%u inst=%u tcp=%#x l0=%#x credit=%#x cntl=%#x l0cfg=%#x,%#x gl1c=%#x gcrd_disable=%#x inv_disable=%#x\n",
			 target, phase, i / 4, (i / 2) % 2, i % 2,
			 v[i][0], v[i][1], v[i][2], v[i][3], v[i][4],
			 v[i][5], v[i][6], v[i][7], v[i][8]);
}

'''
for a,b in [(anchor,func+anchor),('	gfx10_gates104(adev, 0);','	if (s->target >= 42)\n		gfx10_tcp127(adev, s->target, "pre");\n	gfx10_gates104(adev, 0);'),('		gfx10_gates104(adev, trial);','		if (s->target >= 42)\n			gfx10_tcp127(adev, s->target, r ? "error" : "post");\n		gfx10_gates104(adev, trial);')]:
 assert s.count(a)==1
 s=s.replace(a,b)
p.write_text(s)
