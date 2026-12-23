from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round77-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
def sub(a,c):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,c)
sub('static bool prime_scratch_first;\n','')
a=s.index('static int gfx_v10_0_cp_gfx_load_ce_microcode(')
s=s[:a]+'''static bool prime_scratch_first;
static unsigned int prime_aux_ic;
module_param_named(prime_aux_ic, prime_aux_ic, uint, 0444);
MODULE_PARM_DESC(prime_aux_ic, "13fd ring test only: 1 write ME/CE controls, 2 also prime both before unhalt");

static bool gfx10_aux_ic_trial(struct amdgpu_device *adev)
{
	return prime_aux_ic && prime_scratch_first && prime_ring_trial &&
	       atom75_enabled() && gfx10_atom_trace_enabled(adev) &&
	       gfx10_4700s_tcc_profile(adev);
}

static int gfx10_aux_ic_prime(struct amdgpu_device *adev, const char *name,
			      u32 op_reg, u32 lo_reg, u32 hi_reg, u64 expected)
{
	u32 op = RREG32(op_reg), i;
	u32 lo = RREG32(lo_reg), hi = RREG32(hi_reg);

	if (!IS_ALIGNED(expected, 4096) || lo != lower_32_bits(expected) ||
	    hi != upper_32_bits(expected) || op == U32_MAX || !(op & BIT(1)) ||
	    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000 ||
	    RREG32_SOC15(GC, 0, mmCGTS_TCC_DISABLE) != 0xff00 ||
	    RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS))
		return -EIO;
	dev_info(adev->dev, "4700S prime: aux78 %s base=%#llx before=%#x mode=%u\\n",
		 name, expected, op, prime_aux_ic);
	if (prime_aux_ic == 1 || (op & BIT(5)))
		return 0;
	/* GC10.1 ME and CE have identical invalidate/prime bit positions. */
	WREG32(op_reg, op | BIT(4));
	for (i = 0; i < 50000; i++) {
		op = RREG32(op_reg);
		if (op == U32_MAX || (op & BIT(5)))
			break;
		udelay(1);
	}
	dev_info(adev->dev, "4700S prime: aux78 %s after=%#x polls=%u fault=%#x\\n",
		 name, op, i, RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS));
	if (op == U32_MAX || RREG32_SOC15(GC, 0, mmGCVM_L2_PROTECTION_FAULT_STATUS))
		return -EIO;
	return op & BIT(5) ? 0 : -ETIMEDOUT;
}

'''+s[a:]
for engine in ('CE','ME'):
 reg='mmCP_'+engine+'_IC_BASE_CNTL'
 line='	tmp = RREG32_SOC15(GC, 0, '+reg+');'
 sub(line,line+'''
	if (gfx10_aux_ic_trial(adev)) {
		if (tmp == U32_MAX || prime_aux_ic > 2 ||
		    RREG32_SOC15(GC, 0, mmCP_ME_CNTL) != 0x15000000)
			return -EIO;
		dev_info(adev->dev, "4700S prime: aux78 ENGINE control_old=%#x\\n", tmp);
	}'''.replace('ENGINE',engine))
 line='	tmp = REG_SET_FIELD(tmp, CP_'+engine+'_IC_BASE_CNTL, ADDRESS_CLAMP, 1);'
 sub(line,line+'''
	if (gfx10_aux_ic_trial(adev)) {
		u32 rb;

		WREG32_SOC15(GC, 0, mmCP_ENGINE_IC_BASE_CNTL, tmp);
		rb = RREG32_SOC15(GC, 0, mmCP_ENGINE_IC_BASE_CNTL);
		dev_info(adev->dev, "4700S prime: aux78 ENGINE control=%#x rb=%#x\\n", tmp, rb);
		if (rb != tmp)
			return -EIO;
	}'''.replace('ENGINE',engine))
a=s.index('	r = gfx_v10_0_cp_gfx_enable(adev, true);',s.index('static int gfx_v10_0_cp_gfx_start(struct amdgpu_device *adev)\n{'))
block='	if (gfx10_aux_ic_trial(adev)) {\n'
for e in ('CE','ME'):
 block+='''		r = gfx10_aux_ic_prime(adev, "ENGINE",
				SOC15_REG_OFFSET(GC, 0, mmCP_ENGINE_IC_OP_CNTL),
				SOC15_REG_OFFSET(GC, 0, mmCP_ENGINE_IC_BASE_LO),
				SOC15_REG_OFFSET(GC, 0, mmCP_ENGINE_IC_BASE_HI),
				adev->gfx.eng.eng_fw_gpu_addr);
		if (r)
			return r;
'''.replace('ENGINE',e).replace('eng',e.lower())
s=s[:a]+block+'	}\n\n'+s[a:]
Path('gfx_v10_0.c').write_text(s)
