from pathlib import Path
import ast
b=Path(__file__).parent
p=Path('gfx_v10_0.c')
s=p.read_text()
a=s.index('static int gfx10_shader98_once')
z=s.index('static int gfx10_midpoint100',a)
t=s[a:z]
arrays=''
copies=''
for n,name in enumerate(['alu','report','load','store'],1):
 code=ast.literal_eval((b/f'round126-{name}.txt').read_text().splitlines()[0])
 code=code[:code.index('0xbf810000')+1]
 assert len(code)<64
 arrays+='\tstatic const u32 '+name+'126[] = {\n'
 for i in range(0,len(code),4):arrays+='\t\t'+', '.join(code[i:i+4])+',\n'
 arrays+='\t};\n'
 copies+=f'\t\tmemcpy(mem + {256+64*n}, {name}126, sizeof({name}126));\n'
t=t.replace('\tstatic const u32 groups[',arrays+'\tstatic const u32 groups[')
t=t.replace('bool end_only = s->target >= 42;\n\tu64 entry = GFX119_VA + (end_only ? 1024 : 0);','''/* Each additional shader occupies a separate 256-byte entry.
	 * 42..81 end only, 82..121 ALU, 122..161 scalar report,
	 * 162..201 vector load, 202..241 vector store.
	 */
	bool single = s->target >= 42;
	u32 variant = single ? (s->target - 42) / 40 : 0;
	u32 position = single ? (s->target - 42) % 40 : 0;
	u64 entry = GFX119_VA + (single ? 1024 + variant * 256 : 0);''')
t=t.replace('lanes = end_only ?', 'lanes = single ?').replace('u32 idx = s->target - (end_only ? 42 : 1);','u32 idx = single ? position : s->target - 1;')
t=t.replace('mem[1024 / sizeof(*mem)] = 0xbf810000;\n','mem[1024 / sizeof(*mem)] = 0xbf810000;\n'+copies)
i=t.index('\tif (end_only) {')
j=t.index('\tfor (i = 0; i < lanes; i++)',i)
t=t[:i]+r'''	if (single) {
		u32 pairs = variant == 2 ? 1 : (variant == 4 ? 32 : 0);
		u32 hwid = pairs ? READ_ONCE(out[1]) : 0;
		u32 se = REG_GET_FIELD(hwid, SQ_WAVE_HW_ID1, SE_ID);
		u32 sa = REG_GET_FIELD(hwid, SQ_WAVE_HW_ID1, SA_ID);
		u32 wgp = REG_GET_FIELD(hwid, SQ_WAVE_HW_ID1, WGP_ID);
		u32 simd = REG_GET_FIELD(hwid, SQ_WAVE_HW_ID1, SIMD_ID);

		for (i = 0; i < pairs; i++) {
			u32 expected = variant == 2 ? 0x12600011 : 0x12500000 + i;

			if (READ_ONCE(out[2 * i]) != expected ||
			    READ_ONCE(out[2 * i + 1]) != hwid)
				wrong++;
		}
		if (pairs && (hwid == 0xcafedead || se != position / 20 ||
		    sa != (position / 10) % 2 || wgp != (position % 10) / 2 ||
		    (hwid & ~(SQ_WAVE_HW_ID1__SE_ID_MASK | SQ_WAVE_HW_ID1__SA_ID_MASK |
			      SQ_WAVE_HW_ID1__WGP_ID_MASK | SQ_WAVE_HW_ID1__SIMD_ID_MASK |
			      SQ_WAVE_HW_ID1__WAVE_ID_MASK))))
			outside++;
		for (i = 2 * pairs; i < GFX113_HALF / sizeof(*out); i++)
			guards += READ_ONCE(out[i]) != 0xcafedead;
		if (r > 0) {
			s->last_ib_vmid = vmid;
			r = gfx10_hqd121(q, "after-single", true, vmid);
		}
		if (!r && (guards || wrong || outside))
			r = -EIO;
		dev_info(adev->dev, "4700S prime: wave126 target=%u variant=%u bit_index=%u entry=%#llx pairs=%u value=%#x id=%#x se=%u sa=%u wgp=%u simd=%u wrong=%u outside=%u guard_changes=%u completed=%u rc=%d\n",
			 s->target, variant, position, entry, pairs, READ_ONCE(out[0]),
			 hwid, se, sa, wgp, simd, wrong, outside, guards, completed, r);
		return r;
	}
'''+t[j:]
assert 'end_only' not in t
s=s[:a]+t+s[z:]
s=s.replace('target > 81)', 'target > 241)')
p.write_text(s)
