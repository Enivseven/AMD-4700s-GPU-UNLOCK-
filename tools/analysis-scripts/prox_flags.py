"""Static comparison of event list routing and literals."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
def load(name,body):
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in (root/(name+'.instructions.tsv')).read_text().splitlines()[1:])}
 def target(pc):return int(ops[pc].split()[-1],16)
 def literal(pc):return struct.unpack_from('<I',body,target(pc))[0]
 def sig(pc):
  rows=[]
  for i,s in sorted(ops.items()):
   if i<pc:continue
   rows.append(s if not s.startswith('l32r ') else s.split(',')[0]+','+hex(literal(i)))
   if s=='retw.n':return rows
 return ops,target,literal,sig
d=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
o,t,l,s=load('prox4800-events',d)
b,u,m,r=load('bc250-smu0587-body',Path(json.loads(next(root.glob('bc*-queues.json')).read_text())['file']).read_bytes())
for p,q in [(0x27c6c,0x1fef4),(0x27c77,0x1feff),(0x27c80,0x1ff08),(0x27c91,0x1ff28),(0x27d1f,0x1ffbb),(0x27d39,0x1ffd5),(0x27d48,0x1ffe4)]:
 print(hex(t(p)),hex(u(q)),s(t(p))==r(u(q)))
 if s(t(p))!=r(u(q)): print([(x,y) for x,y in zip(s(t(p)),r(u(q))) if x!=y][:3])
for pc in [0x27a0e,0x27a2b,0x27a50]:
 a=l(pc);n=t(pc+3);records=list(struct.iter_unpack('BBB',d[a:a+3*n]))
 assert all(f&4==0 for _,_,f in records)
 print(hex(a),records,'bit1 pages',[hex(i) for i,_,f in records if f&2])
for pc in (0x27c86,0x27ced,0x27d3f): assert o[pc].startswith('bbci ') and ', 0x2,' in o[pc]
assert o[0x27d30]=='bbci a11, 0x1, 0x00027d3f'
print('pulse pair',hex(l(0x27a61)+0x204),hex(l(0x27a77)+0x20c))
for pc in [0x1b7f0,0x1b824]:
 rows=s(pc)
 assert rows[10]=='l32i a3, a5, 0x200' and rows[-2]=='s32i a3, a5, 0x200'
 addr=(((11<<12)+l(pc+3))&l(pc+9))+l(pc+14)+0x200
 print(hex(pc),'page 11 read and write',hex(addr))
