"""List nearest preceding mask definitions for the five SMUIO RMW sites."""
from pathlib import Path
import re
p=Path('logs/xtensa')
print('build read operation mask_pc literal bit')
for f in sorted(p.glob('*-body.instructions.tsv')):
    name=f.name.split('-')[0]
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in f.read_text().splitlines()[1:])}
    sites=[int(l.split()[3],16) for l in (p/'smuio-prep-window.txt').read_text().splitlines() if l.startswith(name+' 0x115a320 l32i ')]
    assert len(sites)==5
    for pc in sites:
        op,reg=ops[pc+3].split(' ',1)
        dst,src,mask=reg.split(', ')
        assert src==ops[pc].split()[1].rstrip(',')
        start=max(k for k in ops if k<pc and ops[k].startswith('entry '))
        i=max(k for k in ops if start<=k<pc and re.match(r'movi(?:\.n)? '+mask+', ',ops[k]))
        changes=[ops[k] for k in ops if i<k<pc and ops[k].split(" ",1)[-1].startswith(mask+",") and not ops[k].startswith(("s8i ","s16i ","s32i","b","memw"))]
        assert not changes,(name,hex(pc),changes)
        v=int(ops[i].split()[-1],0)
        if ops[i].startswith('movi.n') and v>=224:v-=256
        bit=~v if op=='and' else v
        assert bit in (1,2)
        print(name,hex(pc),op,hex(i),v,bit.bit_length()-1)
