"""Specialize inline loop branches, assuming standard ATOM data reads and returning calls."""
from pathlib import Path
import struct
d=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:]
assert d[0xa676:0xaccd]==live[0xa676:0xaccd]
edges={}
for line in Path('logs/xtensa/atom16-cfg.txt').read_text().splitlines():
 a,op,arg,h,e=line.split()
 pc=int(a,16)
 assert d[pc:pc+len(h)//2].hex()==h
 edges[pc]=[] if e=='-' else [int(x,16) for x in e.split(',')]
def trace(flag):
 pc=0xa67c
 src=None
 visits=[]
 writes=[]
 while pc!=0xa8e2:
    assert len(visits)<1000
    visits.append(pc)
    if pc in (0xa808,0xa880): ptr=0xa676+int.from_bytes(d[pc+3:pc+5],'little')
    if pc in (0xa80d,0xa885): src,dst=struct.unpack_from('<II',d,ptr)
    if pc==0xa822:writes.append((src,dst))
    if pc in (0xa828,0xa8da):ptr+=8
    take={0xa819:src==0,0xa851:flag,0xa891:src==0,0xa89b:src is not None and src<0x20000}.get(pc,True)
    pc=edges[pc][0 if take else 1]
 assert len(writes)==37 and len(dict(writes))==37
 assert visits.count(0xa8af)==16 and 0xa89e not in visits
 assert visits.index(0xa7e6)<visits.index(0xa822)<visits.index(0xa8af)
 print('branch_a851',flag,'events',len(visits),'GCEA credit position',visits.index(0xa7e6),'first constant',visits.index(0xa822),'first copy read path',visits.index(0xa8af))
 return writes
w=trace(False)
assert w==trace(True)
for addr,val in w:print(hex(addr),hex(val))
