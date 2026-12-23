"""Resolve direct reducer call sites and compare queue-specific clock sources."""
import json,re,struct
from pathlib import Path
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 name=q.name.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 rows=q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]
 ops={int(a,16):s for a,n,s in (r.split('\t') for r in rows)}
 handlers={}
 for l in q.with_suffix('.txt').read_text().splitlines():
  if l.startswith('queue '):idx=int(l.split()[1])
  elif l.strip().startswith('msg '): handlers[idx,int(l.split()[1],16)]=int(l.split()[-1],16)
 def lit(pc):
  return struct.unpack_from('<I',d,int(ops[pc].split(', ')[1],0))[0]
 def field(pc):
  assert lit(pc+3)==0x447a0000
  assert ops[pc+12].startswith('lsi f1, a8, ')
  return lit(pc+6)+int(ops[pc+12].split(', ')[2],0)
 alt=handlers[3,0x36]
 reducer={'bc250':0x2aa20,'board':0x28020,'c03':0x27f50,'c06':0x280b0,'c07':0x280a8,'c0a':0x28320}[name]
 calls=[pc for pc,s in ops.items() if s==f'call8 0x{reducer:08x}']
 assert ops[reducer].startswith('entry') and len(calls)==(2 if name=='bc250' else 1)
 assert ops[calls[0]-2]=='mov.n a10, a4'
 assert any(s.startswith('add.n a4, a4, a') for pc,s in ops.items() if calls[0]<pc<calls[0]+40)
 print(name,'Q3:36',hex(alt),hex(field(alt)),'Q0:37',hex(handlers.get((0,0x37),0)),'reducer',hex(reducer),'direct callers',*map(hex,calls))
 if name=='bc250':
  assert field(handlers[0,15])==0x1087c!=field(alt)
  assert lit(calls[1]-3)==0x13400
