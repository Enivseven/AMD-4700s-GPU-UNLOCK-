"""Follow literal-derived pointers through forward branches, copies and immediate adds."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(p.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(x):return struct.unpack_from('<I',d,x)[0]
 def lit(pc):
  x=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  assert d[pc]&15==1 and int(ops[pc].split()[-1],16)==x
  return word(x)
 base=dict(bc250=0x7b5c,board=0x7b0c,c03=0x7b0c,c06=0x7b1c,c07=0x7b1c,c0a=0x7b24)[p.name.split('-')[0]]
 sizes={int(a,16):int(n) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 targets=[base+0x3cc,base+0x3cd,base+0x44b]
 if p.name.startswith('bc'):targets+=[0x13394,0x13395,0x133a0,0x133a8,0x134a0,0x133fc,0x133f8]
 hits=set()
 for origin,s in ops.items():
  if not s.startswith('l32r '):continue
  ptr=lit(origin)
  if min(abs(ptr-t) for t in targets)>4096:continue
  todo=[(origin+3,s.split()[1][:-1],ptr)]
  seen=set()
  while todo:
   pc,r,x=todo.pop()
   if pc not in ops or (pc,r,x) in seen or abs(x-ptr)>4096:continue
   seen.add((pc,r,x))
   op,_,arg=ops[pc].partition(' ')
   a=arg.split(', ')
   nxt=pc+sizes[pc]
   if op.startswith(('entry','ret','jx')):continue
   if op.startswith('b') or op=='j':
    if a[-1].startswith('0x') and int(a[-1],16)>pc:todo.append((int(a[-1],16),r,x))
    if op=='j':continue
   elif op.startswith('call'):
    if not op.endswith('8') or int(r[1:])>=8:continue
   else:
    width={'l8ui':1,'s8i':1,'l16ui':2,'l16si':2,'s16i':2,'l32i':4,'s32i':4,'lsi':4,'ssi':4}.get(op.split('.')[0])
    if width and a[1]==r:
     addr=x+int(a[2],0)
     for t in targets:
      if addr<=t<addr+width:hits.add((t,pc,origin,ops[pc]))
    if op in ('mov','mov.n','addi','addi.n','addmi') and a[1]==r:
     todo.append((nxt,a[0],x+(int(a[2],0) if len(a)>2 else 0)))
    if a[0]==r and not op.startswith(('s8i','s16i','s32i','memw','wsr')):continue
   todo.append((nxt,r,x))
 print(p.name)
 for t,pc,origin,s in sorted(hits):print(hex(t),hex(pc),hex(origin),s)
 if p.name.startswith('bc'):assert any(pc==0x2c5c2 for _,pc,_,_ in hits)
