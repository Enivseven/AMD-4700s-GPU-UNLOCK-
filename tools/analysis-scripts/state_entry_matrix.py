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
 def walk(root,prune=False):
  seen=set();todo=[root];unknown=set();indirect=set()
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc not in ops:unknown.add(pc);continue
   n,s=ops[pc];op=s.split()[0]
   if prune and pc==restore+0x24:todo.append(pc+n);continue
   if op.startswith('ret'):continue
   if pc==0x2ce1:todo.extend((0x2144,pc+n));continue
   if s=="call8 0x00001b78":todo.append(0x1b78);continue
   if op=='jx' or op.startswith('callx'):indirect.add(pc)
   if op.startswith(('call','b','loop')) or op=='j':
    # Xtensa mask branches put their target first in this listing.
    target=s.split()[1].rstrip(',') if op in ('bany','bnone','ball','bnall') else s.split()[-1]
    if target.startswith('0x') and op not in ('break','break.n'):todo.append(int(target,16))
   if op not in ('j','jx','break','break.n'):todo.append(pc+n)
  return seen
 setter=dict(board=0x27dcc,c03=0x27cfc,c06=0x27e74,c07=0x27e6c,c0a=0x280e4,bc250=0x2a038)[name]
 def base(pc):return struct.unpack_from('<I',d,int(ops[pc][1].split(', ')[1],0))[0]
 assert base(setter+3)==base(restore+9)
 assert ops[restore+0x24][1].startswith('bnei a10, 0x2,')
 assert ops[restore+0x21][1].endswith(', 0x2')
 writes={pc:int(ops[pc-2][1].split(', ')[1],0) for pc,(n,s) in ops.items() if s==f'call8 0x{setter:08x}'}
 assert sorted(writes.values())==list(range(4))
 def states(root,prune):
  reached=walk(root,prune)
  return ''.join(str(v) for pc,v in writes.items() if pc in reached) or '-'
 print(name,'initial',d[base(setter+3)+2],'init',states(0x1b024,False),'event7',states(event,False),'event7_forced_skip',states(event,True))
 for line in q.with_suffix('.txt').read_text().splitlines():
  if line.startswith('queue '):idx=int(line.split()[1])
  elif line.strip().startswith('msg '):
   pc=int(line.split()[-1],16)
   r=states(pc,False)
   if r!='-':print(' Q',idx,line.split()[1],hex(pc),r,states(pc,True))
