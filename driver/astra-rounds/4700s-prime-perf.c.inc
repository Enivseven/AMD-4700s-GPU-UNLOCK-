	if (adev->pdev->device == 0x13fd) {
		static const struct {
			u32 select, lo, hi, event;
		} counters[] = {
			{ mmCPG_PERFCOUNTER0_SELECT, mmCPG_PERFCOUNTER0_LO,
			  mmCPG_PERFCOUNTER0_HI, CPG_PERF_SEL_TCIU_READ_REQUEST_SENT },
			{ mmCPG_PERFCOUNTER1_SELECT, mmCPG_PERFCOUNTER1_LO,
			  mmCPG_PERFCOUNTER1_HI, CPG_PERF_SEL_PFP_INSTR_CACHE_MISS },
			{ mmCPF_PERFCOUNTER0_SELECT, mmCPF_PERFCOUNTER0_LO,
			  mmCPF_PERFCOUNTER0_HI, CPF_PERF_SEL_TCIU_READ_REQUEST_SENT },
			{ mmGL2C_PERFCOUNTER0_SELECT, mmGL2C_PERFCOUNTER0_LO,
			  mmGL2C_PERFCOUNTER0_HI, GL2C_PERF_SEL_READ },
			{ mmGL2C_PERFCOUNTER1_SELECT, mmGL2C_PERFCOUNTER1_LO,
			  mmGL2C_PERFCOUNTER1_HI, GL2C_PERF_SEL_RETURN_DATA },
		};
		const u32 base = adev->reg_offset[GC_HWIP][0][mmCP_PERFMON_CNTL_BASE_IDX];
		u32 saved_select[ARRAY_SIZE(counters)];
		u64 count[ARRAY_SIZE(counters)];
		u32 saved_cntl, saved_index;
		unsigned int n;
		bool measure;

		mutex_lock(&adev->grbm_idx_mutex);
		saved_cntl = RREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL);
		/* A global reset would destroy another client's samples. */
		measure = !(saved_cntl & (CP_PERFMON_CNTL__PERFMON_STATE_MASK |
					  CP_PERFMON_CNTL__SPM_PERFMON_STATE_MASK |
					  CP_PERFMON_CNTL__PERFMON_SAMPLE_ENABLE_MASK));
		if (measure) {
			saved_index = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);
			/* Select one GL2C instance for both programming and readback. */
			gfx_v10_0_select_se_sh(adev, 0, 0, 0, 0);
			WREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL,
				     CP_PERFMON_STATE_DISABLE_AND_RESET);
			for (n = 0; n < ARRAY_SIZE(counters); n++) {
				u32 reg = base + counters[n].select;

				saved_select[n] = RREG32(reg);
				/* PERF_SEL starts at bit 0. ACCUM and SPM_OFF are zero. */
				WREG32(reg, counters[n].event);
			}
			WREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL,
				     CP_PERFMON_STATE_START_COUNTING);
		}

		tmp = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);
		tmp = REG_SET_FIELD(tmp, CP_PFP_IC_OP_CNTL, PRIME_ICACHE, 1);
		WREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL, tmp);
		for (i = 0; i < usec_timeout; i++) {
			tmp = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);
			if (REG_GET_FIELD(tmp, CP_PFP_IC_OP_CNTL, ICACHE_PRIMED))
				break;
			udelay(1);
		}
		if (measure) {
			/* Freeze before split reads so every count covers the same window. */
			WREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL,
				     CP_PERFMON_STATE_STOP_COUNTING |
				     CP_PERFMON_CNTL__PERFMON_SAMPLE_ENABLE_MASK);
			for (n = 0; n < ARRAY_SIZE(counters); n++) {
				u32 lo = RREG32(base + counters[n].lo);
				u32 hi = RREG32(base + counters[n].hi);

				count[n] = ((u64)hi << 32) | lo;
			}
			WREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL,
				     CP_PERFMON_STATE_DISABLE_AND_RESET);
			for (n = 0; n < ARRAY_SIZE(counters); n++)
				WREG32(base + counters[n].select, saved_select[n]);
			WREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX, saved_index);
			WREG32_SOC15(GC, 0, mmCP_PERFMON_CNTL, saved_cntl);
		}
		mutex_unlock(&adev->grbm_idx_mutex);

		if (measure)
			dev_info(adev->dev,
				 "4700S perf: cpg_tciu_sent=%llu pfp_miss=%llu cpf_tciu_sent=%llu gl2c_read=%llu gl2c_retdata=%llu\n",
				 count[0], count[1], count[2], count[3], count[4]);
		else
			dev_info(adev->dev, "4700S perf: skipped, monitor busy (cntl=%#x)\n",
				 saved_cntl);
		dev_info(adev->dev, "4700S IC prime: op=%#x primed=%d waited=%d\n",
			 tmp,
			 (int)REG_GET_FIELD(tmp, CP_PFP_IC_OP_CNTL, ICACHE_PRIMED), i);
	}