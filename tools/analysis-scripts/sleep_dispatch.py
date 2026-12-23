"""Static check only. No requests sent."""
import json,struct
from pathlib import Path
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 handlers={}
 for line in q.with_suffix('.txt').read_text().splitlines():
  if line.startswith('queue '):idx=int(line.split()[1])
  elif line.strip().startswith('msg '):handlers[idx,int(line.split()[1],16)]=int(line.split()[-1],16)
 h=handlers[2,12]
 print(name,hex(h),[k for k,v in handlers.items() if v==h])
 assert ops[h+79]==f'j 0x{h+79:08x}'
 assert handlers[2,12]==h
 def target(pc):return int(ops[pc].split()[-1],16)
 def word(a):return struct.unpack_from('<I',d,a)[0]
 assert [target(h+i) for i in [11,14,17]]==[h+30]*3
 assert [ops[h+i].split(', ')[1] for i in [11,14,17]]==['0x3','0x4','0x5']
 roots=[target(h+i) for i in (58,67,76)]
 for r,end in zip(roots,roots[1:]+[h]):
  sends=[k for k in range(r,end) if ops.get(k)=='call8 0x000010d0']
  assert len(sends)==int(name=='c03')
  print('branch',hex(r),'send candidates',list(map(hex,sends)))
 base=word(target(roots[1]+3))
 print('table',hex(base),list(map(hex,struct.unpack_from('<6I',d,base))))
 assert [target(h+i) for i in (35,40,43)]==[h+55]*3
 assert base==0x15300 and struct.unpack_from('<3I',d,base+12)==(0x2c00,0x3000,0x3400)
 if name!='c03':
  assert target(roots[1]+17)==target(roots[2]+17)
  print('shared destination',hex(target(roots[1]+17)))
