"""Offline selector field model. Do not infer bus behavior from bit patterns."""
from pathlib import Path
import struct,json,re
p=Path('logs/xtensa')
d=Path(json.loads((p/'bc250-smu0587-queues.json').read_text())['file']).read_bytes()
lit=lambda a:struct.unpack_from('<I',d,a)[0]
ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
def define(file,name):
    return int(re.search(r'^#define\s+'+name+r'\s+(0x[\da-fA-F]+|\d+)',Path('sources',file).read_text(),re.M)[1],0)
reg=lambda n:define('gc_10_1_0_offset.h','mmGRBM_GFX_INDEX'+n)
seg=define('navi10_ip_offset-v6.12.h','GC_BASE__INST0_SEG'+str(reg('_BASE_IDX')))
assert lit(0x17fb4)+0x200==0x1100000+4*(seg+reg(''))==0x1130800
mask=lambda n:define('gc_10_1_0_sh_mask.h','GRBM_GFX_INDEX__'+n+'_MASK')
idx=mask('INSTANCE_INDEX')
bc=sum(mask(n+'_BROADCAST_WRITES') for n in ('SE','SA','INSTANCE'))
assert idx==255 and bc==lit(0x17fc0)==0xe0000000
assert [a for a,op in ops.items() if op.endswith('0x00017fb4')]==[0x2a34c,0x2a6a0,0x2cf0a]
for a,b in [(0x2a369,0x2a378),(0x2a6b2,0x2a6be)]:
    print(' '.join(ops[i] for i in ops if a<=i<=b))
for a,b in [(0x2a440,0x2a452),(0x2a6ef,0x2a701),(0x2cf0d,0x2cf13)]:
    assert ops[a].endswith('0x00017fc0') and ops[b].startswith('s32i ') and ops[b].endswith('0x200')
    print(hex(b),ops[a],ops[b],hex(bc))
for old in (0,bc):
    words=[(old & ~idx)|i for i in range(16)]
    assert all(w&bc==old&bc for w in words)
    print('conditional model',hex(old),hex(words[0]),hex(words[-1]))
