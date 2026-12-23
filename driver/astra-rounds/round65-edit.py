from pathlib import Path
p=Path('amdgpu_discovery.c')
s=p.read_text()
pos=s.index('static int amdgpu_discovery_read_binary_from_mem(')
s=s[:pos]+'''/* No IP base table exists yet. Absolute BAR dwords below are for
 * physical 13fd only. Never change the selector during early discovery.
 */
static void ipd_13fd_link_sample(struct amdgpu_device *adev, unsigned int poll)
{
	u32 fb, status, hdr, atom, misc, credit;

	if (amdgpu_passthrough(adev) || adev->rmmio_size < (0x2afb * 4))
		return;
	fb = RREG32(0x2980);
	status = RREG32(0x2002);
	if (fb == U32_MAX || status == U32_MAX || (!fb && !status)) {
		dev_info(adev->dev,
			 "4700S prime: early65 poll=%u gc=unavailable fb=%#x status2=%#x\\n",
			 poll, fb, status);
		return;
	}
	hdr = RREG32(0x277a);
	atom = RREG32(0x277b);
	misc = RREG32(0x2702);
	credit = RREG32(0x2afa);
	dev_info(adev->dev,
		 "4700S prime: early65 poll=%u gc=%s fb=%#x status2=%#x hdr277a=%#x atom277b=%#x misc=%#x credit=%#x\\n",
		 poll, hdr == U32_MAX || atom == U32_MAX || misc == U32_MAX ||
		 credit == U32_MAX ? "incomplete" : "sampled",
		 fb, status, hdr, atom, misc, credit);
}

'''+s[pos:]
s=s.replace('if (trace && !i)\n\t\t\t\tfirst = msg;', '''if (trace && !i)
				first = msg;
			if (trace && (!i || i == 63 || i == 511 || i == 1999 ||
				      (msg != U32_MAX && (msg & BIT(31)))))
				ipd_13fd_link_sample(adev, i + 1);''',1)
assert s.count('ipd_13fd_link_sample(')==2
p.write_text(s)
p=Path('gfx_v10_0.c')
s=p.read_text()
a=s.index('static void gfx_v10_0_prime_4700s(')
z=s.index('#undef PRIME_COUNTER',a)
t=s[a:z].replace('static void gfx_v10_0_prime_4700s','static int gfx_v10_0_prime_4700s')
i=t.index('\top = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);')
j=t.index('\tif (measure)',i)
t=t[:i]+'''	op = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);
	i = 0;
	if (op != U32_MAX) {
		op = REG_SET_FIELD(op, CP_PFP_IC_OP_CNTL, PRIME_ICACHE, 1);
		WREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL, op);
		for (; i < timeout; i++) {
			op = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);
			if (op == U32_MAX ||
			    REG_GET_FIELD(op, CP_PFP_IC_OP_CNTL, ICACHE_PRIMED))
				break;
			udelay(1);
		}
	}
	primed = op != U32_MAX && i < timeout &&
		 REG_GET_FIELD(op, CP_PFP_IC_OP_CNTL, ICACHE_PRIMED);
'''+t[j:]
assert t.count('return;')==1
t=t.replace('return;', 'return op == U32_MAX ? -EIO : 0;')
t=t.replace('if (!primed) {','if (op != U32_MAX && !primed) {')
t=t.replace('if (probe && !primed && na == 4)', 'if (probe && op != U32_MAX && !primed && na == 4)')
t=t.replace('if (probe)\n\t\t\tgfx10_walker_snapshot', 'if (probe && op != U32_MAX)\n\t\t\tgfx10_walker_snapshot')
t=t.replace('if (!primed)\n\t\tdev_info', '''if (op == U32_MAX)
		dev_err(adev->dev, "4700S prime: PFP IC register unavailable, refusing CP startup\\n");
	else if (!primed)
		dev_info''')
t=t.rstrip()[:-1]+'''	/* Keep the original diagnostic-only behavior for a readable timeout. */
	return op == U32_MAX ? -EIO : 0;
}
'''
s=s[:a]+t+s[z:]
s=s.replace('bool run;\n\n\tif (!prime_map_observe', 'bool run;\n\tint prime_rc = 0;\n\n\tif (!prime_map_observe',1)
s=s.replace('\t\tgfx_v10_0_prime_4700s(adev, timeout);','\t\tprime_rc = gfx_v10_0_prime_4700s(adev, timeout);',1)
s=s.replace('\tdev_info(adev->dev, "4700S prime: TCC diagnostic stop', '\tif (prime_rc)\n\t\treturn prime_rc;\n\tdev_info(adev->dev, "4700S prime: TCC diagnostic stop',1)
s=s.replace('\t\tgfx_v10_0_prime_4700s(adev, usec_timeout);', '\t\tr = gfx_v10_0_prime_4700s(adev, usec_timeout);\n\t\tif (r)\n\t\t\treturn r;',1)
a=s.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode')
z=s.index('static int gfx_v10_0_cp_gfx_load_ce_microcode',a)
t=s[a:z]
for reg in ['OP','BASE']:
 for tabs in [2,1]:
  sp='\t'*tabs
  line=sp+'tmp = RREG32_SOC15(GC, 0, mmCP_PFP_IC_'+reg+'_CNTL);\n'
  t=t.replace('\n'+line,'\n'+line+sp+'if (adev->pdev->device == 0x13fd && tmp == U32_MAX)\n'+sp+'\treturn -EIO;\n')
assert t.count('tmp == U32_MAX')==3
p.write_text(s[:a]+t+s[z:])
