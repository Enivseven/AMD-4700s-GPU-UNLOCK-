"""Static reachable instructions in Robin5 ATOM table 0x16. Calls treated as returning."""
import re
from pathlib import Path
d=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
w=lambda i:int.from_bytes(d[i:i+2],'little')
import sys
table=int(sys.argv[1],0) if len(sys.argv)>1 else 0x16
start=w(w(w(72)+30)+4+2*table)
stop=start+w(start)
assert d[start:stop]==Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104+start:104+stop]
s=Path('sources/atom-v6.12.c').read_text().split('opcode_table[ATOM_OP_CNT] = {')[1].split('};')[0]
codes=re.findall(r'{\s*(\w+),\s*(\w+)',s)
todo=[start+6]; seen={};edges={}
while todo:
    i=todo.pop()
    if i in seen:continue
    assert start+6<=i<stop,hex(i)
    name,arg=codes[d[i]]
    name=name.removeprefix('atom_op_')
    attr=d[i+1]
    direct=[4,2,2,2,1,1,1,1][attr>>3&7]
    src=[2,1,1,1,2,direct,1,1][attr&7]
    nexts=[]
    if name=='switch':
        j=i+2+src
        while w(j)!=0x5a5a:
            assert j+3+direct<=stop and d[j]==0x63
            nexts.append(start+w(j+1+direct))
            j+=3+direct
        n=j+2-i
    elif name=='jump':
        n=3
        nexts.append(start+w(i+1))
    elif name in ('calltable','delay','setdatablock','postcard'):n=2
    elif name in ('nop','eot'):n=1
    elif name in ('setregblock','setport'):
        assert name!='setport' or arg=='ATOM_PORT_ATI'
        n=3
    elif name=='setfbbase':n=2+src
    elif arg.startswith('ATOM_ARG_'):
        n=2+(2 if arg=='ATOM_ARG_REG' else 1)
        n+=0 if name=='clear' else 1 if name.startswith('shift_') else src
        if name=='mask':n+=direct
    else:raise ValueError((hex(i),name,arg))
    if name!='eot' and arg!='ATOM_COND_ALWAYS':nexts.append(i+n)
    assert i+n<=stop
    seen[i]=(n,name,arg)
    edges[i]=nexts
    todo.extend(nexts)
assert sum(n for n,_,_ in seen.values())==len({j for i,(n,_,_) in seen.items() for j in range(i,i+n)})
for i,(n,name,arg) in sorted(seen.items()):
    print(hex(i),name,arg,d[i:i+n].hex(),','.join(map(hex,edges[i])) or '-')
