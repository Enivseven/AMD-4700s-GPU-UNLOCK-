"""Resolve conditional bit-2 clear and common bit-0 transfer in eight listings."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
files={p.stem.replace('-queues','-body'):Path(json.loads(p.read_text())['file']) for p in root.glob('*-queues.json')}
files.update({'robin3-init':Path('extracted/smu/comparison/robin3.body.bin'),'prox4800-events':Path('extracted/smu/comparison/prox4800.body.bin')})
assert len(files)==8
for name,path in files.items():
 d=path.read_bytes()
 rows={int(a,16):s for a,n,s in (l.split('\t') for l in (root/(name+'.instructions.tsv')).read_text().splitlines()[1:])}
 def target(pc):return int(rows[pc].split()[-1],16)
 def lit(pc):
  x=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  assert d[pc]&15==1 and x==target(pc)
  return struct.unpack_from('<I',d,x)[0]
 if name=='prox4800-events':guard=0x27c86
 elif name=='robin3-init':guard=0x1fd3d
 else:guard,=[pc-47 for pc,s in rows.items() if s=='movi a6, 0x7bc']
 assert rows[guard].startswith('bbci a9, 0x2,')
 assert rows[guard+20].startswith('call8 ') and target(guard)==guard+23
 f=target(guard+20)
 assert rows[f+6]=='slli a4, a2, 0x7'
 assert rows[f+25]=='l32i a3, a4, 0x200' and rows[f+36]=='s32i a3, a4, 0x200'
 assert rows[f+28]=='movi.n a5, 0xfc' and rows[f+30]=='and a3, a3, a5'
 def clear(i):return ((lit(f+3)+(i<<7))&lit(f+9))+lit(f+14)+512
 print(name,hex(f),'conditional clear IDs 11,18',*[hex(clear(i)) for i in [11,18]])
 if name=='prox4800-events':continue
 g=target(guard-41)
 assert rows[g+6]=='slli a5, a2, 0xc'
 assert rows[g+25]=='l32i.n a3, a3, 0x0' and rows[g+49]=='s32i.n a3, a5, 0x0'
 a=((11<<12)+lit(g+3))&lit(g+11)
 pair=a+lit(g+14),a+lit(g+35)
 print(hex(g),'ID 11 transfer',*map(hex,pair))
 assert pair==(0x100b008,0x110b008)
