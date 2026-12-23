from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round81-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
a=s.index('static void gfx10_ring80_status(')
groups={
'index':'GRBM_GFX_CNTL CP_GFX_QUEUE_INDEX CP_GFX_INDEX_MUTEX CP_FETCHER_SOURCE CP_ME0_PIPE0_VMID CP_ME0_PIPE0_PRIORITY CP_ME0_PIPE_PRIORITY_CNTS',
'rb':'CP_RB_ACTIVE CP_RB0_BASE_HI CP_RB0_BASE CP_RB0_CNTL CP_RB0_WPTR_HI CP_RB0_WPTR CP_RB0_RPTR CP_RB_VMID',
'hqd':'CP_GFX_HQD_ACTIVE CP_GFX_HQD_BASE_HI CP_GFX_HQD_BASE CP_GFX_HQD_CNTL CP_GFX_HQD_WPTR_HI CP_GFX_HQD_WPTR CP_GFX_HQD_RPTR CP_GFX_HQD_VMID',
'ce':'CP_GFX_HQD_CE_BASE_HI CP_GFX_HQD_CE_BASE CP_GFX_HQD_CE_CNTL CP_GFX_HQD_CE_WPTR_HI CP_GFX_HQD_CE_WPTR CP_GFX_HQD_CE_RPTR CP_GFX_HQD_CE_CSMD_RPTR',
'queue':'CP_GFX_HQD_MAPPED CP_GFX_HQD_CSMD_RPTR CP_GFX_HQD_OFFSET CP_GFX_HQD_QUEUE_PRIORITY CP_GFX_HQD_QUANTUM CP_GFX_HQD_DEQUEUE_REQUEST CP_GFX_HQD_QUE_MGR_CONTROL CP_GFX_HQD_HQ_STATUS0',
'context':'CP_GFX_MQD_CONTROL CP_CNTX_STAT CP_MEQ_STAT CP_MEQ_AVAIL CP_CE_ROQ_RB_STAT CP_QUEUE_THRESHOLDS CP_INT_STATUS_RING0 CP_BUSY_STAT'}
# Do not read the index mutex, whose access may have side effects.
groups['index']=groups['index'].replace(' CP_GFX_INDEX_MUTEX','')
h=Path('../include/asic_reg/gc/gc_10_1_0_offset.h').read_text()
t='''static bool prime_queue_trace;
module_param_named(prime_queue_trace, prime_queue_trace, bool, 0444);
MODULE_PARM_DESC(prime_queue_trace, "13fd: compare selected HQD with legacy RB0 without changing selectors");

static void gfx10_ring83_status(struct amdgpu_device *adev, const char *phase)
{
	if (!prime_queue_trace || !prime_rb_mode || !prime_ring_trial ||
	    !atom75_enabled() || !gfx10_atom_trace_enabled(adev))
		return;

'''
for name,regs in groups.items():
 regs=regs.split()
 assert all('#define mm'+x+' ' in h for x in regs)
 fields=' '.join(x.removeprefix('CP_').removeprefix('GFX_HQD_').lower()+'=%#x' for x in regs)
 t+='	dev_info(adev->dev, "4700S prime: ring83 %s '+name+' '+fields+'\\n",\n		 phase,\n'+',\n'.join('		 RREG32_SOC15(GC, 0, mm'+x+')' for x in regs)+');\n'
t+='}\n\n'
s=s[:a]+t+s[a:]
a=s.index('	dev_info(adev->dev, "4700S prime: ring81 %s')
s=s[:a]+'	gfx10_ring83_status(adev, phase);\n'+s[a:]
a=s.index('	/* Set the write pointer delay */',s.index('static int gfx_v10_0_cp_gfx_resume(struct amdgpu_device *adev)\n{'))
s=s[:a]+'	gfx10_ring83_status(adev, "pre-setup");\n'+s[a:]
Path('gfx_v10_0.c').write_text(s)
