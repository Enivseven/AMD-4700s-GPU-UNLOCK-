"""Reconstruct the archived descriptor keys used in the page walkers."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
for p in sorted(root.glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def lit(i):return struct.unpack_from('<I',d,target(i))[0]
 h,=[a-12 for a,s in ops.items() if s=='movi a6, 0x7bc']
 assert target(h-102)==0x17ec and target(h-93)==0x1818
 assert [target(i) for i in [0x17f8,0x1804,0x1810,0x1822]]==[0x173c]*3+[0x14fc]
 assert [lit(i) for i in [0x17f5,0x1801,0x180d,0x181f]]==[65535]*4
 assert [lit(i) for i in [0x1755,0x175b,0x1768,0x1511,0x151f,0x16b3,0x16c0]]==[0xfffff,0x90001e4,0xfffe00,0x9000220,0x1000000,0x90001e4,0xfffe00]
 assert ops[0x1779]=='and a10, a10, a12' and ops[0x16ce]=='or a10, a10, a5'
 builder=target(0x12e4)
 assert lit(builder+3)==lit(0x1176) and lit(builder+21)==lit(0x1183)
 n=target(builder+27)
 assert n==target(0x127b)==67
 restore=[target(h+i) for i in (191,215,239)]
 assert len(set(restore))==1 and target(restore[0]+26)==0x116c
 assert ops[restore[0]+42]=='extui a8, a8, 0x0, 0x8'
 assert [target(h+i) for i in (204,228,252)]==[0x1698]*3
 assert ops[0x1192].startswith("bne a14, a2,") and ops[0x1195]=="l8ui a14, a10, 0x2" and ops[0x119b].startswith("bne a14, a3,")
 assert all(ops[h+i]=="l8ui a11, a2, 0x1" for i in [183,207,231])
 records=[struct.unpack_from('<HBBBxB',d,lit(0x1183)+20*i) for i in range(n)]
 print(p.stem,hex(builder),hex(restore[0]),'IDs and second keys',sorted(set(r[:2] for r in records)))
 for page in [11,12,15,16,18,35,40,41]:
  matches=[r for r in records if r[:2]==(page,0)]
  print(hex(page),'matches',matches,'same page',[(k,bit,bank,en) for i,k,bit,bank,en in records if i==page])
  assert not matches
