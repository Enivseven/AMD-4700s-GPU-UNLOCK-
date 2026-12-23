"""Look for static SMU aliases of the host probes across decoded routines."""
from pathlib import Path
import json
from startup_flow import accesses
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 hits=accesses(set(ops),ops,d,{})
 targets=[0x8008,0x801c,0xa5ac,0xa600,0xa51c,0xa570]
 print(name,'all sites in GC status and FB neighborhoods')
 for pc,addr,s in hits:
  off=addr-0x1100000
  if 0x8000<=off<0x8040 or 0xa500<=off<0xa680:
   print(hex(pc),hex(off),s,'probe' if off in targets else '-')
 assert any(addr==0x110a2d4 for _,addr,_ in hits)
 assert any(addr==0x1108008 for _,addr,_ in hits)==(name in ('bc250','board','c03'))
 if name=='bc250':
  import struct
  ctx=struct.unpack_from('<I',d,0x171dc)[0]
  assert ops[0x2a455][1]=='l32r a8, 0x000171dc' and ops[0x2a69d][1]=='l32r a11, 0x000171dc'
  for i,off in enumerate([*range(0xa600,0xa620,4),0xa5ac]):
   put,get=sorted(pc for pc,addr,s in hits if addr==0x1100000+off)
   val=0x288+i*4
   load=ops[get][1].split()[1]
   store=ops[put][1].split()[1]
   assert ops[get+ops[get][0]][1]==f's32i {load} a11, {val:#x}'
   assert ops[put-6][1]==f'l32i {store} a8, {val:#x}' and ops[put-3][1]=='memw'
   print('pair',hex(off),hex(get),hex(put),hex(ctx+val),hex(struct.unpack_from('<I',d,ctx+val)[0]))
