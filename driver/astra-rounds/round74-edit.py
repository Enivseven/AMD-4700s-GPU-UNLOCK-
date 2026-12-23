from pathlib import Path
b=Path(__file__).parent
old=Path((b/'round73-build-dir.txt').read_text().strip())/'amd/amdgpu'
def read(f): return (old/f).read_text()
f='amdgpu_device.c'
s=read(f).replace('static bool ipd_13fd_stop_after_early;', '''bool amdgpu_13fd_atom_memory;
module_param_named(prime_atom_memory, amdgpu_13fd_atom_memory, bool, 0444);
MODULE_PARM_DESC(prime_atom_memory, "13fd identity memory diagnostic, stop after PRIME");

static bool ipd_13fd_stop_after_early;''').replace('	/* This diagnostic always exits before IP software initialization.', '''	if (amdgpu_13fd_atom_memory && amdgpu_13fd_file_profile(adev) &&
	    !adev->accel_working) {
		dev_info(adev->dev, "4700S prime: atom74 failed probe, skip APU reset\\n");
		return 0;
	}
	/* This diagnostic always exits before IP software initialization.''')
Path(f).write_text(s)
f='gfxhub_v2_0.c'
s=read(f).replace('static void gfxhub_v2_0_init_system_aperture_regs(', 'extern bool amdgpu_13fd_atom_memory;\n\nstatic void gfxhub_v2_0_init_system_aperture_regs(')
a=s.index('		if (adev->pdev->vendor',s.index('static void gfxhub_v2_0_init_system_aperture_regs('))
s=s[:a]+'''		if (amdgpu_13fd_atom_memory && adev->pdev->device == 0x13fd) {
			WREG32_SOC15(GC, 0, mmGCMC_VM_SYSTEM_APERTURE_LOW_ADDR, 0x11800);
			WREG32_SOC15(GC, 0, mmGCMC_VM_SYSTEM_APERTURE_HIGH_ADDR, 0x11bff);
		} else '''+s[a:].lstrip()
Path(f).write_text(s)
f='gfx_v10_0.c'
s=read(f).replace('static bool prime_atom_link_trial;', 'extern bool amdgpu_13fd_atom_memory;\nstatic bool prime_atom_link_trial;')
a=s.index('static void gfx10_atom_trace_state(')
s=s[:a]+(b/'round74-helper.c').read_text()+s[a:]
s=s.replace('	{\n		u32 saved_index = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);','	if (!amdgpu_13fd_atom_memory) {\n		u32 saved_index = RREG32_SOC15(GC, 0, mmGRBM_GFX_INDEX);')
s=s.replace('	if (!prime_atom_link_trial)\n		return 0;', '''	if (!prime_atom_link_trial && !amdgpu_13fd_atom_memory)
		return 0;
	if (prime_atom_link_trial && amdgpu_13fd_atom_memory)
		return -EINVAL;''')
a=s.index('	for (i = 0; i < 2; i++)',s.index('static int gfx10_13fd_atom_link_trial('))
s=s[:a]+'''	if (amdgpu_13fd_atom_memory)
		return atom74_program(adev);

'''+s[a:]
s=s.replace('	gfx10_atom_trace_state(adev, phase);','	atom74_sample(adev, phase);\n	gfx10_atom_trace_state(adev, phase);')
s=s.replace('		r = gfx_v10_0_prime_4700s(adev, usec_timeout);','''		atom74_sample(adev, "before-prime");
		r = gfx_v10_0_prime_4700s(adev, usec_timeout);
		atom74_sample(adev, "after-prime");''')
import re
s=re.sub(r'(?m)^(\t+)return prime_atom_link_trial && !primed',r'\1if (amdgpu_13fd_atom_memory)\n\1\treturn primed ? -ECANCELED : -ETIMEDOUT;\n\1return prime_atom_link_trial && !primed',s)
Path(f).write_text(s)
