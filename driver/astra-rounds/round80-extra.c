static bool prime_fetch_detail;
module_param_named(prime_fetch_detail, prime_fetch_detail, bool, 0444);
MODULE_PARM_DESC(prime_fetch_detail, "13fd ring trial: measure CSF activity and sustained stalls");

static void gfx10_ring80_status(struct amdgpu_device *adev, const char *phase)
{
	dev_info(adev->dev, "4700S prime: ring80 %s csf=%#x rb=%#x mask=%#x roq=%#x avail=%#x threshold=%#x busy=%#x/%#x cpf_stall=%#x cp_stall=%#x/%#x/%#x\n",
		 phase, RREG32_SOC15(GC, 0, mmCP_CSF_STAT), RREG32_SOC15(GC, 0, mmCP_RB_STATUS),
		 RREG32_SOC15(GC, 0, mmCP_RB0_BUFSZ_MASK), RREG32_SOC15(GC, 0, mmCP_ROQ_RB_STAT),
		 RREG32_SOC15(GC, 0, mmCP_ROQ_AVAIL), RREG32_SOC15(GC, 0, mmCP_ROQ_THRESHOLDS),
		 RREG32_SOC15(GC, 0, mmCP_CPF_BUSY_STAT), RREG32_SOC15(GC, 0, mmCP_CPF_BUSY_STAT2),
		 RREG32_SOC15(GC, 0, mmCP_CPF_STALLED_STAT1), RREG32_SOC15(GC, 0, mmCP_STALLED_STAT1),
		 RREG32_SOC15(GC, 0, mmCP_STALLED_STAT2), RREG32_SOC15(GC, 0, mmCP_STALLED_STAT3));
}

/* Only sample sustained stalls after a timeout. No further submissions. */
static void gfx10_ring80_late(struct amdgpu_device *adev, u32 base,
			      const struct gfx10_prime_counter *regs)
{
	static const u32 pairs[][2] = {
		{ CPF_PERF_SEL_CSF_BUSY_FOR_FETCHING_RING, CPF_PERF_SEL_CSF_RTS_MIU_NOT_RTR },
		{ CPF_PERF_SEL_CSF_STATE_FIFO_NOT_RTR, CPF_PERF_SEL_MIU_STALLED_WAITING_RDREQ_FREE },
		{ CPF_PERF_SEL_MIU_BUSY_FOR_OUTSTANDING_TAGS, CPF_PERF_SEL_GFX_UTCL1_STALL_ON_TRANSLATION },
		{ CPF_PERF_SEL_UTCL2IU_STALL_WAIT_ON_FREE, CPF_PERF_SEL_UTCL2IU_STALL_WAIT_ON_TAGS },
		{ CPF_PERF_SEL_TCIU_STALLED_WAITING_ON_FREE, CPF_PERF_SEL_TCIU_STALLED_WAITING_ON_TAGS },
		{ CPF_PERF_SEL_DYNAMIC_CLOCK_VALID, CPF_PERF_SEL_REGISTER_CLOCK_VALID },
	};
	u32 i, j;
	u64 v[4];

	for (i = 0; i < ARRAY_SIZE(pairs); i++) {
		gfx10_prime_monitor(adev, CP_PERFMON_STATE_DISABLE_AND_RESET);
		for (j = 0; j < 4; j++) {
			u32 event = j < 2 ? pairs[i][j] : j == 2 ? CPG_PERF_SEL_ALWAYS_COUNT :
				    CPG_PERF_SEL_CE_STALL_ON_DATA_FROM_ROQ;

			WREG32(base + regs[j].select, event);
			if (RREG32(base + regs[j].select) != event) {
				dev_err(adev->dev, "4700S perf: ring80 bad selector pair=%u slot=%u\n", i, j);
				return;
			}
		}
		gfx10_vm_wait(adev, 1000);
		for (j = 0; j < 4; j++)
			v[j] = gfx10_vm_read(adev, base, &regs[j]);
		dev_info(adev->dev, "4700S perf: ring80 late=%u cpf_ids=%#x,%#x cpf=%llu,%llu cycles=%llu ce_roq=%llu\n",
			 i, pairs[i][0], pairs[i][1], v[0], v[1], v[2], v[3]);
	}
}

