"""Compare active table reads near literal loads. Static pattern screen only."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 for pc in ops:
  if ops[pc]=='movi.n a10, 0x12' and ops.get(pc+2,'').startswith('l32r a11') and ops.get(pc+5,'').startswith('call8'):
   print(p.name,hex(pc),hex(val(pc+2)),ops[pc+5])
   assert ops[pc+5]=='call8 0x0001b1e4'
   start=val(pc+2)
   end=min(x for x in ops if x>start and ops[x].startswith('entry '))
   body=[(x,s) for x,s in ops.items() if start<=x<end]
   print(hex(end),[hex(x) for x,s in body if s.startswith('call8')], [s for x,s in body if s.startswith('ssi ')])
 seq=list(ops)
 for i,x in enumerate(seq):
  if ops[x].startswith('olt.s ') and [ops[y].split()[0] for y in seq[i:i+6]]==['olt.s','movt.s','olt.s','movt.s','ssi','ssi']:
   print('paired stores',hex(x),ops[seq[i+4]],ops[seq[i+5]])
 import hashlib
 helper=int(ops[start+6].split()[-1],16)
 stop=min(x for x in ops if x>helper and ops[x].startswith('entry '))
 print('filter',hex(helper),hex(val(start+3)),hashlib.sha256(d[helper:stop]).hexdigest())
 if p.name.startswith('bc'):
  assert ops[0x27602]==ops[start+6]
  print('second context',hex(val(0x275ff)))
 assert end-start==(216 if p.name.startswith('bc') else 136)
 print('adjacent context literal loads',[hex(x) for x,s in ops.items() if s.startswith('l32r ') and val(x)==val(start+3)+44])
 print('filter calls',[hex(x) for x,s in ops.items() if s==ops[start+6]])
 ctx=val(start+3)
 print(len(d),hex(ctx),[hex(v) for v in struct.unpack_from('<24I',d,ctx)])
 for q,Q in enumerate(json.loads(p.read_text())['queues']):
  for e in Q['entries']:
   if end< (e['handler'] or 0) <end+240: print(q,hex(e['message_id']),hex(e['handler']))
 bc=p.name.startswith('bc')
 assert struct.unpack_from('<ff',d,ctx+88)==((95,100) if bc else (100,0))
 if not bc:assert not any(d[ctx+44:ctx+88])
 else:
  print('ceiling',struct.unpack_from('<f',d,0x17464))
  for x,s in ops.items():
   if s.startswith('l32r ') and val(x) in (0x108a0,0x11298,0x108a0-116,0x11298-116):print(hex(x),hex(val(x)))
  for i,x in enumerate(seq):
   if not ops[x].startswith('l32r '):continue
   reg=ops[x].split()[1].strip(',')
   for target in (0x108a0,0x11298):
    off=target-val(x)
    if 0<=off<=1020:
     for y in seq[i+1:i+36]:
      if re.match(r'(ssi|s32i|lsi|l32i)(\.n)? ',ops[y]) and ops[y].endswith(f', {reg}, {hex(off)}'):print('candidate',hex(target),hex(x),hex(y),ops[y])
