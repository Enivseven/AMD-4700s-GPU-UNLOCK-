from pathlib import Path
import re
p=Path('sources')
def defs(f):
    return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+|\d+)\b',f.read_text(),re.M)}
base=defs(p/'navi10_ip_offset-v6.12.h')
gc=defs(p/'gc_10_1_0_offset.h')
names={}
for k,v in gc.items():
    if k+'_BASE_IDX' in gc:
        seg=gc[k+'_BASE_IDX']
        addr=0x1100000+4*(v+base[f'GC_BASE__INST0_SEG{seg}'])
        names.setdefault(addr,[]).append(k)
src=p/'linux-v7.3.6/drivers/gpu/drm/amd/amdgpu'
files={f.name:f.read_text() for f in src.glob('*.c')}
files.update({f.name:f.read_text() for f in [p/'gfxhub_v2_0-v6.12.c',p/'gmc_v10_0-v6.12.c']})
print('address candidate exact_source_mentions')
for line in Path('logs/xtensa/p5-snapshot.txt').read_text().splitlines()[1:]:
    a=int(line.split()[1],16)
    for n in names.get(a,['?']):
        hits=[f for f,s in files.items() if n!='?' and n in s and re.search(r'\b'+n+r'\b',s)]
        print(hex(a),n,','.join(hits) or '-')
