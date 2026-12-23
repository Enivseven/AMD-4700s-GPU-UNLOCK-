from pathlib import Path
p=Path('gfx_v10_0.c')
s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('((u32)(GENMASK(9, 0) | GENMASK(25, 16)))','((u32)GENMASK(19, 0))')
a=s.index('/* Observed raw (SA << 4')
b=s.index('static bool gfx10_ramp132',a)
s=s[:a]+'''/* 13fd experiment: contiguous per-engine bits, checked against raw
 * (SA << 4 | WGP_ID). Do not merge IDs 8 and 9 with 0 and 1.
 */
static const u8 raw132[10] = { 0, 1, 2, 8, 9, 16, 17, 18, 24, 25 };

'''+s[b:]
sub('bits |= bits << 16;', 'bits |= bits << 10;')
sub('u32 bit = BIT(idx % 10 + ((idx / 10) % 2) * 16);','u32 bit = BIT(idx % 20);')
sub('3U << ((idx % 10 & ~1U) + ((idx / 10) % 2) * 16)', '3U << ((idx % 20) & ~1U)')
sub('		IB112(idx < 20 ? bit : 0);',r'''		dev_info(adev->dev, "4700S prime: select133 target=%u se=%u mask=%#x\n",
			 s->target, idx / 20, bit);
		IB112(idx < 20 ? bit : 0);''')
sub('if ((rb & RLC_SAFE_MODE__CMD_MASK) || pg != 0x800000) {','''if ((rb & RLC_SAFE_MODE__CMD_MASK) ||
	    (pg != 0x800000 && !(mode == 913 && pg == 0x800008))) {''')
sub('if (old_spi[i] != 0xffff ||','if ((old_spi[i] != 0xffff && !(mode == 913 && old_spi[i] == 0x1f)) ||')
sub('if (target && !prime_wide_mqd &&','if (target && !prime_wide_mqd)\n		return -ERANGE;\n	if (target && !prime_wide_mqd &&')
a=s.index('	if (target >= 41 && !prime_wide_mqd)')
b=s.index('	mutex_lock(&compute122_lock);',a)
s=s[:a]+'''	if (target && !prime_wide_mqd)
		return -ERANGE;
'''+s[b:]
p.write_text(s)
