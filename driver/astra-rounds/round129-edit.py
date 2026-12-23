from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
def before(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b+a)
before('static bool prime_wide_mqd;', '''static bool prime_pair129;
module_param_named(prime_pair129, prime_pair129, bool, 0444);
MODULE_PARM_DESC(prime_pair129, "13fd single-wave diagnostic: select both bits in requested WGP");

''')
before('		IB112(idx < 20 ? bit : 0);',r'''		if (single && prime_pair129) {
			bit = 3U << ((idx % 10 & ~1U) + ((idx / 10) % 2) * 16);
			dev_info(adev->dev, "4700S prime: pair129 target=%u se=%u mask=%#x\n",
				 s->target, idx / 20, bit);
		}
''')
before('	u32 pg = RREG32_SOC15(GC, 0, mmRLC_PG_CNTL);\n	u32 mgcg', '''	u32 state[4][7];
''')
before('			spi[i] = RREG32_SOC15(GC, 0, mmSPI_PG_ENABLE_STATIC_WGP_MASK);','''			state[i][0] = RREG32_SOC15(GC, 0, mmCC_GC_SHADER_ARRAY_CONFIG);
			state[i][1] = RREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG);
			state[i][2] = RREG32_SOC15(GC, 0, mmSPI_RESOURCE_RESERVE_EN_CU_0);
			state[i][3] = RREG32_SOC15(GC, 0, mmSPI_RESOURCE_RESERVE_EN_CU_1);
			state[i][4] = RREG32_SOC15(GC, 0, mmSPI_RESOURCE_RESERVE_EN_CU_2);
			state[i][5] = RREG32_SOC15(GC, 0, mmSPI_RESOURCE_RESERVE_EN_CU_3);
			state[i][6] = RREG32_SOC15(GC, 0, mmSPI_CSQ_WF_ACTIVE_COUNT_1);
''')
before('	if (saved != U32_MAX)\n		dev_info(adev->dev, "4700S prime: spi125',r'''	if (saved != U32_MAX) {
		for (i = 0; i < ARRAY_SIZE(state); i++)
			dev_info(adev->dev, "4700S prime: spi129 trial=%u se=%u sa=%u cc=%#x user=%#x reserve=%#x/%#x/%#x/%#x count1=%#x\n",
				 trial, i / 2, i % 2, state[i][0], state[i][1],
				 state[i][2], state[i][3], state[i][4], state[i][5], state[i][6]);
	}
''')
p.write_text(s)
