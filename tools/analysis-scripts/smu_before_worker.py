"""Static reachable call8 sites using instruction successors. No event delivery inferred."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 if name not in ("bc250","c03"):continue
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 event=struct.unpack_from('<I',d,0xb80)[0]
 restore={'bc250':0x2a184,'board':0x27efc,'c03':0x27e2c,'c06':0x27f8c,'c07':0x27f84,'c0a':0x281fc}[name]
 assert ops[0x1ba8][1]=="j 0x00001ba8" and ops[0x1b9b][1].endswith("0x00001ba8")
 assert ops[0x2cdc][1]=="l32r a4, 0x00000d68" and ops[0x2ce1][1]=="callx4 a4"
 assert struct.unpack_from("<I",d,0xd68)[0]==0x2144
 ver="58.7.1" if name=="bc250" else "46.D.0"
 for line in (p/f"entry-{ver}.instructions.tsv").read_text().splitlines()[1:]:
  a,n,s=line.split("\t")
  ops[int(a,16)]=int(n),s
 import sys
 resolved={}
 if '--cases' in sys.argv:
  from startup_tables import edges
  resolved=edges(name,d)
  for line in (p/f"cases-{ver}.instructions.tsv").read_text().splitlines()[1:]:
   a,n,s=line.split("\t")
   assert int(a,16) not in ops or ops[int(a,16)]==(int(n),s)
   ops[int(a,16)]=int(n),s
  for site,targets in resolved.items():
   print(name,hex(site),len(targets),len(set(targets)),hex(min(targets)),hex(max(targets)))
 def walk(root,stop=None):
  seen=set();todo=[root];unknown=set();indirect=set()
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc==0x1e78 or pc==stop:continue
   if pc not in ops:unknown.add(pc);continue
   n,s=ops[pc];op=s.split()[0]
   if op.startswith('ret'):continue
   if pc==0x2ce1:todo.extend((0x2144,pc+n));continue
   if s=="call8 0x00001b78":todo.append(0x1b78);continue
   if pc in resolved:
    todo.extend(resolved[pc])
    if op=='jx':continue
   elif op=='jx' or op.startswith('callx'):indirect.add(pc)
   if op.startswith(('call','b','loop')) or op=='j':
    target=s.split()[1].rstrip(',') if op in ('bany','bnone','ball','bnall') else s.split()[-1]
    if target.startswith('0x') and op not in ('break','break.n'):todo.append(int(target,16))
   if op not in ('j','jx','break','break.n'):todo.append(pc+n)
  print(name,hex(root),len(seen),'restore',restore in seen,'indirect',len(indirect),'missing',len(unknown),'P5_handshake',0x2a2f4 in seen if name=='bc250' else '-')
  print("edges",[(hex(pc),ops.get(pc)) for pc in sorted(indirect|unknown)])
  return seen
 before=walk(0x2b78)
 assert {0x1e78,0x1b024}<=before
 print('P5 capture reached',0x2a68c in before if name=='bc250' else '-')
 regs={}
 end=None
 import re
 for pc in sorted(before):
  if pc not in ops:continue
  n,s=ops[pc]
  op,_,tail=s.partition(' ')
  fields=tail.split(', ')
  if end!=pc or op=='entry':regs.clear()
  end=pc+n
  mem=re.fullmatch(r'([ls](?:8ui|8i|16ui|16si|16i|32i|si))(?:\.n)?',op)
  if mem and fields[1] in regs:
   addr=regs[fields[1]]+int(fields[2],0)
   if 0x1100000<=addr<0x1160000 or 0x100b000<=addr<0x100b040:
    print(hex(pc),s,hex(addr))
  if op=='l32r':regs[fields[0]]=struct.unpack_from('<I',d,int(fields[1],0))[0]
  elif op in ('addi','addi.n','mov','mov.n','addmi') and fields[1] in regs:
   regs[fields[0]]=regs[fields[1]]+(int(fields[2],0) if len(fields)==3 else 0)
  elif op.startswith('call'):
   regs={r:v for r,v in regs.items() if op=='call8' and int(r[1:])<8}
  elif op.startswith('ret') or op=='j':regs.clear()
  elif not (mem and op.startswith('s')) and not op.startswith(('b','memw','ssl','ssr')):
   regs.pop(fields[0],None)
 lo,hi=struct.unpack_from('<II',d,0xd48)
 state=struct.unpack_from('<I',d,0x171dc if name=='bc250' else 0x17194)[0]+2
 print('zero loop',hex(lo),hex(hi),'state',hex(state),'value',d[state],'cleared',lo<=state<hi)
 if '--flow' in sys.argv:
  from startup_flow import accesses
  assert resolved
  for site,addr,op in accesses(before,ops,d,resolved,wide='--wide' in sys.argv):
   print('FLOW',name,hex(site),op,hex(addr))
 if '--requests' in sys.argv:
  for pc in sorted(before):
   if pc in ops and ops[pc][1] in ('call8 0x000010d0','call8 0x0001b514'):
    print('REQUEST',name,hex(pc),ops[pc][1],[(hex(k),ops[k][1]) for k in range(pc-16,pc) if k in ops])
  assert struct.unpack_from('<I',d,0xba8)[0]==0x1210600
  assert ops[0x10e5][1]=='bgez a8, 0x00001132' and ops[0x110f][1]=='bgez a2, 0x00001109'
  assert ops[0x1138][1]=='movi.n a2, 0xff' and ops[0x112d][1]=='extui a2, a2, 0x0, 0x10'
  assert ops[0x1b523][1]=='retw.n'
  for pc,(n,s) in sorted(ops.items()):
   if s!='call8 0x000010d0':continue
   root=max(k for k in ops if k<pc and ops[k][1].startswith('entry '))
   candidates=[(k,ops[k][1]) for k in range(max(root,pc-40),pc) if k in ops and ' a10,' in ops[k][1]]
   print('SEND',name,'early' if pc in before else 'other',hex(pc),hex(root),candidates[-1:] or '?',ops.get(pc+n))
 if '--fields' in sys.argv and name=='bc250':
  from field_paths import classify
  assert resolved
  classify(ops,before,walk)
