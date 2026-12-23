/* Exercise the normal direct-load path, with no scheduler or IRQ dependency. */
static int gfx10_13fd_ring_trial(struct amdgpu_device *adev)
{
	struct amdgpu_ring *ring = &adev->gfx.gfx_ring[0];
	u32 slot, saved, live, rb, i, value = 0;
	const u32 cookie = 0x7600cafe;
	u64 addr;
	int r, halt;

	if (!atom75_enabled() || !gfx10_atom_trace_enabled(adev) ||
	    !gfx10_4700s_tcc_profile(adev) || !adev->gfx.num_gfx_rings ||
	    !adev->wb.wb || !ring->funcs || !ring->funcs->emit_fence ||
	    ring->sched.ready || adev->gfx.kiq[0].ring.sched.ready ||
	    adev->firmware.load_type != AMDGPU_FW_LOAD_DIRECT)
		return -EINVAL;
	saved = RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE);
	if (saved != 0xffffff00 || RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE))
		return -EBUSY;
	r = amdgpu_device_wb_get(adev, &slot);
	if (r)
		return r;
	addr = adev->wb.gpu_addr + (u64)slot * 4;
	if (!IS_ALIGNED(addr, 4) || addr < adev->gmc.gart_start ||
	    addr > adev->gmc.gart_end - 3) {
		amdgpu_device_wb_free(adev, slot);
		return -ERANGE;
	}
	WRITE_ONCE(adev->wb.wb[slot], cpu_to_le32(~cookie));
	dma_wmb();
	r = gfx_v10_0_cp_resume(adev);
	live = RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE);
	dev_info(adev->dev, "4700S prime: ring76 resume=%d tcc=%#x scratch=%#x wb=%#llx\n",
		 r, live, RREG32_SOC15(GC, 0, mmSCRATCH_REG0), addr);
	if (!r && (live != 0xff00 || RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE) ||
		   RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS) ||
		   le32_to_cpu(READ_ONCE(adev->wb.wb[slot])) != ~cookie))
		r = -EIO;
	if (!r) {
		r = amdgpu_ring_alloc(ring, 8);
		if (!r) {
			amdgpu_ring_emit_fence(ring, addr, cookie, 0);
			amdgpu_ring_commit(ring);
			for (i = 0; i < adev->usec_timeout; i++) {
				value = le32_to_cpu(READ_ONCE(adev->wb.wb[slot]));
				if (value == cookie)
					break;
				udelay(1);
			}
			if (value != cookie)
				r = -ETIMEDOUT;
			dev_info(adev->dev, "4700S prime: ring76 fence=%#x expected=%#x polls=%u rc=%d rptr=%#x wptr=%#x fault=%#x\n",
				 value, cookie, i, r, RREG32_SOC15(GC, 0, mmCP_RB0_RPTR),
				 RREG32_SOC15(GC, 0, mmCP_RB0_WPTR),
				 RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS));
		}
	}
	ring->sched.ready = false;
	atom74_sample(adev, "ring76-end");
	halt = gfx_v10_0_cp_gfx_enable(adev, false);
	if (halt || RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000) {
		dev_err(adev->dev, "4700S prime: ring76 halt unconfirmed, leaving TCC unchanged\n");
		return -EIO;
	}
	amdgpu_device_wb_free(adev, slot);
	if (live == 0xff00)
		WREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE, saved);
	usleep_range(1000, 1200);
	rb = RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE);
	adev->gfx.config.tcc_disabled_mask = gfx10_4700s_tcc_read(adev, false);
	dev_info(adev->dev, "4700S prime: ring76 halted=1 restored=%#x result=%d diagnostic stop\n", rb, r);
	if (rb != saved || RREG32_SOC15(GC, 0, mmCGTS_USER_TCC_DISABLE))
		return -EIO;
	return r ? r : -ECANCELED;
}

