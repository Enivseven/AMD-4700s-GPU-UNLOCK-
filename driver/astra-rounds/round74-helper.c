static void atom74_sample(struct amdgpu_device *adev, const char *phase)
{
	u32 s2, s3;

	if (!amdgpu_13fd_atom_memory || !gfx10_atom_trace_enabled(adev))
		return;
	s2 = RREG32_SOC15(GC, 0, mmGRBM_STATUS2);
	s3 = RREG32_SOC15(GC, 0, mmGRBM_STATUS3);
	dev_info(adev->dev, "4700S prime: atom74 %s s2=%#x s3=%#x links=%u/%u ea=%#x/%#x gus=%#x/%#x credit45-49=%#x,%#x,%#x,%#x,%#x\n",
		 phase, s2, s3, !!(s2 & BIT(20)), !!(s3 & BIT(28)),
		 RREG32(0x277b), RREG32(0x2afa), RREG32(0xcc34), RREG32(0xcc4a),
		 RREG32(0xcc45), RREG32(0xcc46), RREG32(0xcc47), RREG32(0xcc48), RREG32(0xcc49));
}

static int atom74_write(struct amdgpu_device *adev, u32 reg, u32 val)
{
	u32 old = RREG32(reg), rb;

	if (old == U32_MAX || val == U32_MAX)
		return -ENODEV;
	WREG32(reg, val);
	rb = RREG32(reg);
	if (rb != val || reg < 0x2a34 || reg > 0x2a7f)
		dev_info(adev->dev, "4700S prime: atom74 dw=%#x old=%#x want=%#x rb=%#x\n",
			 reg, old, val, rb);
	return rb == val ? 0 : -EIO;
}

static int atom74_program(struct amdgpu_device *adev)
{
	static const struct { u32 reg, val; } hub[] = {
		{0x2972, 0xfffff}, {0x1a85e, 0xfffff},
		{0x2975, 0x460}, {0x1a861, 0x460},
		{0x2976, 0x46f}, {0x1a862, 0x46f}, {0x2973, 2},
		{0x2980, 0x460}, {0x1a86c, 0x460}, {0x2981, 0x46f}, {0x1a86d, 0x46f},
		{0x2985, 0x11800}, {0x1a871, 0x11800}, {0x2986, 0x11bff}, {0x1a872, 0x11bff}
	}, ea[] = {
		{0x2afa, 0x3f3f3f4f}, {0x2702, 0x0de8bff0}, {0x277b, 1}, {0x2a0a, 0x20081607}
	}, gus[] = {
		{0xcc00, 0x55555}, {0xcc1e, 0x555555}, {0xcc44, 0x1ffe},
		{0xcc34, 0x3f3fff}, {0xcc3c, 0x8017}, {0xcc4a, 1}
	};
	static const struct { u32 src, dst; } map[] = {
		{0x14000,0x2a67}, {0x14004,0x2a6b}, {0x14008,0x2a6f}, {0x1400a,0x2a71},
		{0x1400c,0x2a73}, {0x14010,0x2a75}, {0x14014,0x2a79}, {0x14015,0x2a7b},
		{0x1401c,0x2a7d}, {0x1401e,0x2a7f}, {0x14032,0x2a49}, {0x14033,0x2a4a},
		{0x14034,0x2a4b}, {0x14035,0x2a4c}, {0x14036,0x2a4d}, {0x1403a,0x2a51}
	};
	u32 nb[8], data[ARRAY_SIZE(map)], bank, req, i, j, g;
	int r = 0;

	if (amdgpu_runtime_pm || (amdgpu_pp_feature_mask & PP_GFXOFF_MASK) ||
	    adev->rmmio_size < 0x1a873 * 4 || adev->gmc.gart_start ||
	    adev->gmc.gart_end != 0x1fffffff || RREG32(0xde3) != 0x100 ||
	    RREG32(0x2980) != 0x460 || RREG32(0x2981) != 0x46f ||
	    RREG32(0x1a86c) != 0x460 || RREG32(0x1a86d) != 0x46f ||
	    RREG32(0xcc4a) || RREG32(0x277b) > 1)
		return -EINVAL;
	for (i = 0; i < ARRAY_SIZE(nb); i++) {
		nb[i] = RREG32(0x1a850 + i);
		if (nb[i] == U32_MAX || nb[i] != RREG32(0x1a850 + i))
			return -EIO;
	}
	if (!nb[0] || nb[0] > nb[1] || !nb[4] || !(nb[5] & 1) ||
	    nb[6] != 4 || nb[7] != 0x460)
		return -EINVAL;
	bank = RREG32(0x1a147);
	req = RREG32(0x2701);
	if (!bank || bank == U32_MAX || req == U32_MAX)
		return -EIO;
	for (i = 0; i < ARRAY_SIZE(map); i++) {
		data[i] = RREG32(map[i].src);
		if (data[i] == U32_MAX || data[i] != RREG32(map[i].src))
			return -EIO;
		dev_info(adev->dev, "4700S prime: atom74 umc=%#x dst=%#x value=%#x\n",
			 map[i].src, map[i].dst, data[i]);
	}
	if (data[0] != 1 || !data[2] || !data[5])
		return -EINVAL;
	for (i = 0; i < ARRAY_SIZE(nb); i++) {
		r = atom74_write(adev, 0x2964 + i, nb[i]);
		if (r)
			return r;
	}
	for (i = 0; i < ARRAY_SIZE(hub); i++) {
		r = atom74_write(adev, hub[i].reg, hub[i].val);
		if (r)
			return r;
	}
	mutex_lock(&adev->grbm_idx_mutex);
	gfx_v10_0_select_se_sh(adev, U32_MAX, U32_MAX, U32_MAX, 0);
	atom74_sample(adev, "before-ea");
	for (i = 0; i < ARRAY_SIZE(ea); i++) {
		r = atom74_write(adev, ea[i].reg, ea[i].val);
		if (r)
			goto out;
	}
	r = atom74_write(adev, 0x2701, req | 0x20);
	if (r)
		goto out;
	for (g = 0; g < 16; g++) {
		gfx_v10_0_select_se_sh(adev, 0, 0, g, 0);
		for (i = 0; i < ARRAY_SIZE(ea); i++)
			if (RREG32(ea[i].reg) != ea[i].val) {
				dev_err(adev->dev, "4700S prime: atom74 view=%u mismatch=%#x\n", g, ea[i].reg);
				r = -EIO;
				goto out;
			}
		r = atom74_write(adev, 0x2a47, bank);
		if (r)
			goto out;
		/* Install the enable row only after the remaining decode rows. */
		for (j = 1; j <= ARRAY_SIZE(map); j++) {
			i = j % ARRAY_SIZE(map);
			r = atom74_write(adev, map[i].dst, data[i]);
			if (r)
				goto out;
		}
		dev_info(adev->dev, "4700S prime: atom74 view=%u verified=16 bank=%#x norm=%#x/%#x/%#x/%#x mmea=%#x/%#x/%#x\n",
			 g, bank, RREG32(0x2a34), RREG32(0x2a35), RREG32(0x2a38),
			 RREG32(0x2a43), RREG32(0x1a134), RREG32(0x1a135), RREG32(0x1a143));
	}
out:
	gfx_v10_0_select_se_sh(adev, U32_MAX, U32_MAX, U32_MAX, 0);
	mutex_unlock(&adev->grbm_idx_mutex);
	atom74_sample(adev, r ? "ea-failed" : "after-ea-before-gus");
	if (r)
		return r;
	for (i = 0; i < ARRAY_SIZE(gus); i++) {
		r = atom74_write(adev, gus[i].reg, gus[i].val);
		if (r)
			break;
	}
	atom74_sample(adev, r ? "gus-failed" : "after-gus");
	udelay(50);
	atom74_sample(adev, "settled");
	return r;
}

