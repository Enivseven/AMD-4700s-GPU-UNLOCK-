"""Decode the P5 GC CAC table and test literal/table presence in six SMU bodies."""
import struct,re,json
from pathlib import Path
p=Path('logs/xtensa')
files={q.stem:Path(json.loads(q.read_text())['file']).read_bytes() for q in sorted(p.glob('*-queues.json'))}
d=files['bc250-smu0587-queues']
w=lambda a:struct.unpack_from('<I',d,a)[0]
start=w(0x1816c)+0x1fc
assert start==w(0x18174)-0x3c+0x1fc-4
def define(f,n):
    return int(re.search(r'^#define\s+'+n+r'\s+(0x[0-9a-fA-F]+|\d+)',Path('sources',f).read_text(),re.M)[1],0)
for k,offset in [('CTRL_2',0x14),('IND_INDEX',0x70),('IND_DATA',0x74)]:
    reg='mmGC_CAC_'+k
    segment=define('gc_10_1_0_offset.h',reg+'_BASE_IDX')
    base=define('navi10_ip_offset-v6.12.h','GC_BASE__INST0_SEG'+str(segment))
    assert 0x1100000+4*(base+define('gc_10_1_0_offset.h',reg))==w(0x17b9c)+offset
    print(reg,hex(w(0x17b9c)+offset))
assert sum(define('gc_10_1_0_sh_mask.h','GC_CAC_CTRL_2__'+n+'_MASK') for n in ('CAC_ENABLE','CAC_SOFT_CTRL_ENABLE','GC_LCAC_ENABLE','SE_LCAC_ENABLE'))==15
table=d[start:start+64*12]
rows=list(struct.iter_unpack('<III',table))
assert all(x==y for i,x,y in rows)
print('missing indices',sorted(set(range(20,87))-{i for i,x,y in rows}))
for name,b in files.items():
    print(name,'base occurrences',b.count(struct.pack('<I',w(0x17b9c))),'table occurrences',b.count(table))
print('row index current default')
for n,row in enumerate(rows):print(n,*map(hex,row))
