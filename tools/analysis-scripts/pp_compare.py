"""Compare active table reads near literal loads. Static pattern screen only."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 modes=[pc for pc in ops if ops[pc]=='movi a3, 0x64' and ops.get(pc+3)=='mull a3, a2, a3' and ops.get(pc+11)=='addi a2, a2, 0x34']
 mode,=modes
 base=val(mode+6)
 seq=list(ops)
 hits=[]
 for i,pc in enumerate(seq):
  if not ops[pc].startswith('l32r ') or val(pc)!=base:continue
  reg=ops[pc].split()[1].strip(',')
  for q in seq[i+1:i+9]:
   if re.fullmatch(fr'l32i a\d+, {reg}, 0x44',ops[q]): hits.append(q)
 print(p.name,hex(base),list(map(hex,hits)))
 if p.name.startswith('bc'):
  assert hits==[0x2ae55,0x2ae64,0x2afd7,0x2b3e2]
  assert ops[0x2e4d5]=='call8 0x0002b358' and ops[0x2b35b]=='bnez a2, 0x0002b3c8'
  assert ops[0x2b375]=='call8 0x0002b3d4'
  assert val(0x2b3e5)==val(0x2afda)==0x3a83126f
  assert val(0x2b3f1)==val(0x2b2f7)==0x13200
  assert ops[0x2b3fa]=='call8 0x0002b2f4'
 else:assert not hits
 j=json.loads(p.read_text())
 for q,m in [(0,14),(3,28)]:
  print('queue',q,'id',hex(m),[hex(e['handler'] or 0) for e in j['queues'][q]['entries'] if e['message_id']==m])
 if p.name.startswith('bc'):
  assert val(0x27605)==0x13200 and val(0x2b47f)==val(0x2b3e5)
  assert ops[0x2b493]=='call8 0x0002b2f4'
  print('argument ceiling',val(0x2b40d),'callback literal',hex(d.find(struct.pack('<I',0x27578))))
  assert [ops[x] for x in range(0x27629,0x2763b,3)]==['olt.s b6, f1, f0','movt.s f0, f1, b6','olt.s b5, f0, f12','movt.s f0, f12, b5','ssi f0, a14, 0x258','ssi f0, a14, 0x218']
  for x in (0x27617,0x2761a,0x27623):print(hex(x),ops[x])
  assert val(0x2768f)==0x27578 and ops[0x27692]=='call8 0x0001b1e4'
