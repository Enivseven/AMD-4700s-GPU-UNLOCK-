"""Straight-line literal-derived aliases only. No path or indirect pointer inference."""
from pathlib import Path
import struct,json,re
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 row=d.index(struct.pack('<I',0x5b114))-20
 print(q.stem,hex(row))
 def number(s):return int(s,0)
 def word(a):return struct.unpack_from('<I',d,a)[0]
 regs={}
 targets={row+i*28+j for i in [25,26] for j in [24,25]}
 records=[]
 for line in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]:
  addr,n,s=line.split('\t')
  op,*args=s.replace(',','').split()
  op=op.removesuffix('.n')
  if op in ('entry','retw','ret','j','jx'):
   regs.clear()
   continue
  if op.startswith('call'):
   for i in range(10,16):
    x=regs.pop('a'+str(i),None)
    if x is not None and row-160<=x<row+756:
     records.append((addr,s,i,x-row))
   continue
  if op in ('s8i','s16i','s32i','ssi'):
   if args[1] in regs:
    x=regs[args[1]]+number(args[2])
    if row<=x<row+756:
     width={'s8i':1,'s16i':2}.get(op,4)
     overlap=bool(targets.intersection(range(x,x+width)))
     records.append((addr,s,divmod(x-row,28),'hit' if overlap else '-'))
   continue
  if not args or op.startswith('b') or not re.fullmatch('a[0-9]+',args[0]):continue
  out=None
  try:
   if op=='l32r':out=word(number(args[1]))
   elif op=='movi':out=number(args[1])
   elif op=='mov':out=regs[args[1]]
   elif op=='addi':out=regs[args[1]]+number(args[2])
   elif op=='slli':out=regs[args[1]]<<number(args[2])
   elif op in ('add','sub','addx2','addx4','addx8','subx8'):
    out=regs[args[1]]*(int(op[-1]) if 'x' in op else 1)+(-1 if op.startswith('sub') else 1)*regs[args[2]]
  except KeyError:pass
  regs.pop(args[0],None)
  if out is not None:regs[args[0]]=out&0xffffffff
 for r in records:print(*r)
 print('summary',len(records),sum(r[-1]=='hit' for r in records))
 assert all(any(r[2]==(i,j) for r in records) for i in range(14,19) for j in (24,25))
 print('raw pointers',[(off,hex(k)) for off in (0,700,724,728,752) for k in [d.find(struct.pack('<I',row+off))] if k>=0])
