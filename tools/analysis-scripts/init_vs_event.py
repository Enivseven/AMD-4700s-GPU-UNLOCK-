"""Static reachable call8 sites using instruction successors. No event delivery inferred."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 event=struct.unpack_from('<I',d,0xb80)[0]
 restore={'bc250':0x2a184,'board':0x27efc,'c03':0x27e2c,'c06':0x27f8c,'c07':0x27f84,'c0a':0x281fc}[name]
 assert ops[0x1ba8][1]=="j 0x00001ba8" and ops[0x1b9b][1].endswith("0x00001ba8")
 assert ops[0x2cdc][1]=="l32r a4, 0x00000d68" and ops[0x2ce1][1]=="callx4 a4"
 assert struct.unpack_from("<I",d,0xd68)[0]==0x2144
 def walk(root):
  seen=set();todo=[root];unknown=set();indirect=set()
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc not in ops:unknown.add(pc);continue
   n,s=ops[pc];op=s.split()[0]
   if op.startswith('ret'):continue
   if pc==0x2ce1:todo.extend((0x2144,pc+n));continue
   if s=="call8 0x00001b78":todo.append(0x1b78);continue
   if op=='jx' or op.startswith('callx'):indirect.add(pc)
   if op.startswith(('call','b','loop')) or op=='j':
    # Xtensa mask branches put their target first in this listing.
    target=s.split()[1].rstrip(',') if op in ('bany','bnone','ball','bnall') else s.split()[-1]
    if target.startswith('0x') and op not in ('break','break.n'):todo.append(int(target,16))
   if op not in ('j','jx','break','break.n'):todo.append(pc+n)
  print(name,hex(root),len(seen),'restore',restore in seen,'indirect',len(indirect),'missing',len(unknown),'P5_handshake',0x2a2f4 in seen if name=='bc250' else '-')
  if name=="bc250":print("edges",[(hex(pc),ops.get(pc)) for pc in sorted(indirect|unknown)])
  return seen
 init=walk(0x1b024)
 assert 0x1b036 in init
 ev=walk(event)
 assert restore in ev
