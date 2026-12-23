"""Cross-reference P5 fixed addresses with indexed clock descriptors."""
from pathlib import Path
import struct,json
p=Path("logs/xtensa")
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 w=lambda a:struct.unpack_from('<I',d,a)[0]
 base=d.index(struct.pack('<I',0x5b114))
 records=[w(base+i*28) for i in range(27)]
 if name=='bc250':ref=records
 assert records==ref
 print(name,hex(base),'27 matching selectors, fixed +1c literals',sum(struct.pack('<I',v+28) in d for v in records[3:7]))
 for pc,s in ops.items():
  if s.startswith('l32r ') and w(int(s.split()[-1],16))==0x4c000:
   print(' mask load',hex(pc),s)
 if name=='bc250':
  assert base==w(0x178c4)+0x90
  for i,lit in enumerate([0x178e0,0x178e8,0x178ec,0x178f0],3):
   slot=base+i*28
   dest=w(0x178e4)+0x7e+28*(i-3)
   assert dest==slot-0x12 and w(lit)==records[i]+0x1c
   assert w(0x178b8)<w(lit)<=w(0x178bc)
   print(' selector',i,hex(records[i]),'control',hex(w(lit)),'byte cleared',hex(dest),'group,member',list(d[slot-20:slot-18]))
  print('route flag address',hex(w(0x170a4)+0x2e8))
  assert w(0x178d8)==0xffffefff and ops[0x2373a]=='movi.n a6, 0x11'
  for i,(pc,lit) in enumerate(zip([0x2373f,0x23759,0x2376e,0x23786],[0x178dc]*3+[0x17214]),3):
   src=w(lit)+int(ops[pc].split()[-1],16)
   assert src==0x1100000+records[i]+28
   k=pc+(5 if i==6 else 6)
   assert [ops[k+j] for j in (0,3,6)]==['or a11, a11, a6','and a11, a11, a2','call8 0x000235c8']
   print('RMW',i,hex(src),'set bits 0,4 clear 12')
 refs=[(records.index(x),hex(k)) for k,v in ops.items() if v.startswith('l32r ') and (x:=w(int(v.split()[-1],16))-28) in records]
 assert [i for i,k in refs]==([3,4,5,6] if name=='bc250' else [])
 print('all 27 +1c literal refs',refs)
