"""Cross-check snapshot matches against ATOM code and inline data."""
from pathlib import Path
import struct
p=Path('logs/xtensa')
ops={int(a,16):(b,c,d) for a,b,c,d,e in (s.split() for s in (p/'atom16-cfg.txt').read_text().splitlines())}
d=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
assert ops[0xaae5][0]=='eot' and 0xaae5==max(ops)
assert d[0xaae6:0xaae9]==bytes.fromhex('7ae401')
assert 0xaae9+0x1e4==0xaccd
for pc,h in [(0xa806,'66ff'),(0xa808,'2d0d422b05'),(0xa87e,'66ff'),(0xa880,'2d0d427304'),(0xa8ba,'0304400400'),(0xa8bf,'0102000040'),(0xa8c4,'0102010041'),(0xa8c9,'2d054000770100'),(0xa8da,'2d0d420800')]:
    assert ops[pc][2]==h
direct={}
names={}
for row in (p/'p5-atom-snapshot.txt').read_text().splitlines()[1:]:
    a,n,pc,cmd,*_=row.split()
    ix=(int(a,16)-0x1100000)//4
    names[ix]=n
    if int(pc,16) in ops:
        name,arg,raw=ops[int(pc,16)]
        assert name==cmd and arg=='ATOM_ARG_REG' and int.from_bytes(bytes.fromhex(raw)[2:4],'little')==ix
        direct.setdefault(ix,[]).append(pc)
indirect={}
for delta,count in [(0x473,16),(0x52b,37)]:
    pos=0xa676+delta
    for i in range(count+1):
        a,b=struct.unpack_from('<II',d,pos+8*i)
        if i==count:assert a==0;break
        assert a!=0
        if delta==0x473:
            assert b in names and b not in indirect
            indirect[b]=a
        else:assert a not in names
assert set(direct).isdisjoint(indirect) and set(direct)|set(indirect)==set(names)
print('direct',len(direct),'inline_copy',len(indirect))
for ix,src in indirect.items():print(hex(src),hex(ix),hex(ix+0x17700),names[ix])
