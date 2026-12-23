from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round79-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
i=s.index('static int gfx10_first_ring_perf(')
j=s.index('#undef PRIME_COUNTER',i)
t=s[i:j].replace('static const struct gfx10_prime_counter counters[]','struct gfx10_prime_counter counters[]')
t=t.replace('	lo = RREG32_SOC15', '''	if (prime_fetch_detail) {
		counters[0].event = CPF_PERF_SEL_CSF_BUSY_FOR_FETCHING_RING;
		counters[1].event = CPF_PERF_SEL_CSF_RTS_MIU_NOT_RTR;
		counters[2].event = CPG_PERF_SEL_PFP_STALLED_FOR_DATA_FROM_ROQ;
		counters[3].event = CPG_PERF_SEL_ALWAYS_COUNT;
		gfx10_ring80_status(adev, "before");
	}
	lo = RREG32_SOC15''',1)
a=t.index('	dev_info(adev->dev, "4700S perf: ring79 control=')
z=t.index('	dev_info(adev->dev, "4700S prime: ring79 words=',a)
t=t[:a]+'''	if (prime_fetch_detail) {
		gfx10_ring80_status(adev, "after");
		dev_info(adev->dev, "4700S perf: ring80 ctl=%llu,%llu,%llu,%llu idle=%llu,%llu,%llu,%llu csf_ring=%llu miu_wait=%llu pfp_roq=%llu cycles=%llu\\n",
			 count[0][0], count[0][1], count[0][2], count[0][3],
			 count[1][0], count[1][1], count[1][2], count[1][3],
			 count[2][0], count[2][1], count[2][2], count[2][3]);
		if (r == -ETIMEDOUT && RREG32_SOC15(GC, 0, mmCP_STAT) != U32_MAX)
			gfx10_ring80_late(adev, base, counters);
	} else {
'''+''.join('\t'+x for x in t[a:z].splitlines(True))+'	}\n'+t[z:]
Path('gfx_v10_0.c').write_text(s[:i]+(b/'round80-extra.c').read_text()+t+s[j:])
