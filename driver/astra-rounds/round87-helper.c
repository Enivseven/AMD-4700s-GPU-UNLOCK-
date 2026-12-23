static bool prime_jt_check;
module_param_named(prime_jt_check, prime_jt_check, bool, 0444);
MODULE_PARM_DESC(prime_jt_check, "13fd halted ring trial: compare sampled CP jump table entries");

static int gfx10_jt87_check(struct amdgpu_device *adev, const char *name,
			   const struct firmware *fw, u32 version, u32 addr, u32 data)
{
	const struct gfx_firmware_header_v1_0 *hdr;
	const __le32 *table;
	u32 base, bytes, off, n, saved, restored, idx, want, got, last = 0;
	unsigned int samples = 0, hits = 0, zeros = 0, ones = 0, select_failed = 0;

	if (!fw || fw->size < sizeof(*hdr))
		return -EINVAL;
	hdr = (const void *)fw->data;
	base = le32_to_cpu(hdr->header.ucode_array_offset_bytes);
	bytes = le32_to_cpu(hdr->header.ucode_size_bytes);
	off = le32_to_cpu(hdr->jt_offset);
	n = le32_to_cpu(hdr->jt_size);
	if (base > fw->size || bytes > fw->size - base || (base & 3) ||
	    off > bytes / 4 || !n || n > 256 || n > bytes / 4 - off)
		return -EINVAL;
	table = (const __le32 *)(fw->data + base) + off;
	if (RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000 ||
	    RREG32_SOC15(GC, 0, mmCP_STAT))
		return -EBUSY;
	saved = RREG32(addr);
	if (saved == U32_MAX)
		return -EIO;
	if (saved != version) {
		dev_info(adev->dev, "4700S prime: jt87 %s skip addr=%#x version=%#x\n",
			 name, saved, version);
		return 0;
	}
	/* Select each entry explicitly. Never write the data port. */
	for (idx = n; idx && samples < 4; ) {
		want = le32_to_cpup(table + --idx);
		if (!want || want == U32_MAX || want == last)
			continue;
		last = want;
		WREG32(addr, idx);
		if (RREG32(addr) != idx) {
			select_failed = 1;
			break;
		}
		got = RREG32(data);
		hits += got == want;
		zeros += !got;
		ones += got == U32_MAX;
		samples++;
		if (got == U32_MAX)
			break;
	}
	WREG32(addr, saved);
	restored = RREG32(addr);
	dev_info(adev->dev, "4700S prime: jt87 %s addr=%#x restored=%#x select_failed=%u samples=%u matches=%u zero=%u ones=%u\n",
		 name, saved, restored, select_failed, samples, hits, zeros, ones);
	return restored == saved && !ones ? 0 : -EIO;
}

static int gfx10_jt87_trial(struct amdgpu_device *adev)
{
	int r;

	if (!prime_jt_check || adev->pdev->device != 0x13fd)
		return 0;
	if (!prime_ring_trial || !prime_queue_trace || !prime_rb_rearm ||
	    !atom75_enabled() || !gfx10_4700s_tcc_profile(adev) ||
	    adev->firmware.load_type != AMDGPU_FW_LOAD_DIRECT)
		return -EINVAL;
#define CHECK_JT87(engine, lower) gfx10_jt87_check(adev, #engine, \
		adev->gfx.lower##_fw, adev->gfx.lower##_fw_version, \
		SOC15_REG_OFFSET(GC, 0, mmCP_HYP_##engine##_UCODE_ADDR), \
		SOC15_REG_OFFSET(GC, 0, mmCP_HYP_##engine##_UCODE_DATA))
	r = CHECK_JT87(PFP, pfp);
	if (!r)
		r = CHECK_JT87(CE, ce);
	if (!r)
		r = CHECK_JT87(ME, me);
#undef CHECK_JT87
	return r;
}

