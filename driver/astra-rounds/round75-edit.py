from pathlib import Path
b=Path(__file__).parent
s=(Path((b/'round74-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
def sub(a,c):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,c)
sub('static int atom74_program(','''/* Only the combined memory profile and the halted TCC window opt in. */
static bool prime_tcc_window;
static bool atom75_enabled(void)
{
	return amdgpu_13fd_atom_memory && prime_tcc_window;
}

static int atom74_program(''')
sub('static bool prime_tcc_window;\nmodule_param_named','module_param_named')
sub('	u32 nb[8], data[ARRAY_SIZE(map)], bank, req, i, j, g;', '''	static const struct { u32 reg, val; } norm[] = {
		{0x2a35, 0x47000}, {0x2a43, 0x8001}, {0x2a38, 0}, {0x2a34, 0x1f}
	};
	bool combined = atom75_enabled();
	u32 nb[8], data[ARRAY_SIZE(map)], bank, req, i, j, g;''')
sub('	    RREG32(0xcc4a) || RREG32(0x277b) > 1)', '''	    RREG32(0xcc4a) > (combined ? 1 : 0) || RREG32(0x277b) > 1)''')
sub('	for (i = 0; i < ARRAY_SIZE(map); i++) {\n		data[i]', '''	if (combined) {
		if ((bank != 0x3cf && bank != 0x23cf) ||
		    (RREG32(0x1a134) && RREG32(0x1a134) != 0x1f) ||
		    (RREG32(0xcc4a) && (RREG32(0xcc34) != 0x3f3fff ||
				       RREG32(0xcc3c) != 0x8017 || RREG32(0xcc44) != 0x1ffe)))
			return -EINVAL;
		bank = 0x23cf;
	}
	for (i = 0; i < ARRAY_SIZE(map); i++) {
		data[i]''')
sub('		dev_info(adev->dev, "4700S prime: atom74 view=', '''		if (combined) {
			for (i = 0; i < ARRAY_SIZE(norm); i++) {
				r = atom74_write(adev, norm[i].reg, norm[i].val);
				if (r)
					goto out;
			}
		}
		dev_info(adev->dev, "4700S prime: atom74 view=''')
sub('out:\n	gfx_v10_0_select_se_sh(adev, U32_MAX, U32_MAX, U32_MAX, 0);\n	mutex_unlock(&adev->grbm_idx_mutex);\n	atom74_sample', '''	if (combined) {
		/* Recheck all views after the last indexed write. */
		for (g = 0; g < 16; g++) {
			gfx_v10_0_select_se_sh(adev, 0, 0, g, 0);
			r = -EIO;
			if (RREG32(0x2a47) != bank)
				goto out;
			for (i = 0; i < ARRAY_SIZE(map); i++)
				if (RREG32(map[i].dst) != data[i])
					goto out;
			for (i = 0; i < ARRAY_SIZE(norm); i++)
				if (RREG32(norm[i].reg) != norm[i].val)
					goto out;
			r = 0;
		}
	}
out:
	gfx_v10_0_select_se_sh(adev, U32_MAX, U32_MAX, U32_MAX, 0);
	mutex_unlock(&adev->grbm_idx_mutex);
	if (!r && combined) {
		/* MMEA0 mirrors GCEA at +0x17700. No MM offset-1 write. */
		r = atom74_write(adev, 0x1a147, bank);
		for (j = 1; !r && j <= ARRAY_SIZE(map); j++) {
			i = j % ARRAY_SIZE(map);
			r = atom74_write(adev, map[i].dst + 0x17700, data[i]);
		}
		for (i = 0; !r && i < ARRAY_SIZE(norm); i++)
			if (norm[i].reg != 0x2a38)
				r = atom74_write(adev, norm[i].reg + 0x17700, norm[i].val);
		if (!r)
			dev_info(adev->dev, "4700S prime: atom75 rechecked=16 mmea_rows=16 bank=%#x base=%#x limit=%#x hole=%#x\\n",
				 RREG32(0x1a147), RREG32(0x1a134), RREG32(0x1a135), RREG32(0x1a143));
	}
	atom74_sample''')
sub('	const unsigned int first = prime_gl2a_upper', '''	static const struct gfx10_prime_counter gl2c75[] = {
		PRIME_COUNTER(GL2C_PERFCOUNTER0, GL2C_PERF_SEL_REQ),
		PRIME_COUNTER(GL2C_PERFCOUNTER1, GL2C_PERF_SEL_MISS),
		PRIME_COUNTER(GL2C_PERFCOUNTER2, GL2C_PERF_SEL_MC_RDREQ),
		PRIME_COUNTER(GL2C_PERFCOUNTER3, GL2C_PERF_SEL_RETURN_DATA),
	};
	const unsigned int first = prime_gl2a_upper''')
sub('group->regs = gl2c;', 'group->regs = atom75_enabled() ? gl2c75 : gl2c;')
sub('			 "4700S perf: gl2c[%u] busy=', '''			 atom75_enabled() ?
			 "4700S perf: gl2c[%u] req=%llu miss=%llu mc_rdreq=%llu retdata=%llu masked=%u\\n" :
			 "4700S perf: gl2c[%u] busy=''')
sub('	if (!prime_map_observe || !prime_gus_observe || prime_tcc_trial ||', '''	if ((!atom75_enabled() && (!prime_map_observe || !prime_gus_observe)) ||
	    prime_tcc_trial ||''')
sub('adev->gfx.kiq[0].ring.sched.ready || prime_gl2_mode != 1 ||','adev->gfx.kiq[0].ring.sched.ready || prime_gl2_mode != (atom75_enabled() ? 0 : 1) ||')
sub('	if (run)\n		prime_rc = gfx_v10_0_prime_4700s(adev, timeout);','''	if (run && atom75_enabled()) {
		atom74_sample(adev, "before-prime");
		run = !(gfx10_4700s_tcc_read(adev, false) & 0xffff) &&
		      !(RREG32_SOC15(GC, 0, mmGRBM_STATUS2) & BIT(20)) &&
		      !(RREG32_SOC15(GC, 0, mmGRBM_STATUS3) & BIT(28)) &&
		      RREG32(0xcc4a) == 1 && RREG32(0x277b) == 1;
	}
	if (run)
		prime_rc = gfx_v10_0_prime_4700s(adev, timeout);
	if (run && atom75_enabled())
		atom74_sample(adev, "after-prime");''')
sub('	    prime_tcc_trial || prime_tcc_window || prime_tcc_bit_test ||\n	    prime_map_observe || prime_gus_observe || prime_vm_mode ||','''	    prime_tcc_trial || (prime_tcc_window && !atom75_enabled()) || prime_tcc_bit_test ||
	    prime_map_observe || prime_gus_observe || prime_vm_mode != (atom75_enabled() ? 1 : 0) ||''')
sub('(!prime_map_observe || prime_tcc_trial)))','((!prime_map_observe && !atom75_enabled()) || prime_tcc_trial)))')
sub('prime_tcc_window ? 44 : 35','atom75_enabled() ? 75 : prime_tcc_window ? 44 : 35')
sub('round=44 probe=%u pair=%u\\n", probe','round=%u probe=%u pair=%u\\n", atom75_enabled() ? 75 : 44, probe')
Path('gfx_v10_0.c').write_text(s)
a=s.index('		dev_info(adev->dev,\n			 atom75_enabled() ?')
z=s.index('	}',a)
v=s[a:z].splitlines()
def log(line):
 return '			dev_info(adev->dev,\n	'+line.rstrip(' :')+'\n'+'\n'.join('	'+x for x in v[4:])+'\n'
s=s[:a]+'		if (atom75_enabled())\n'+log(v[2]+'' if v[2].endswith(',') else v[2].rstrip(' :')+',')+'		else\n'+log(v[3])+s[z:]
Path('gfx_v10_0.c').write_text(s)
