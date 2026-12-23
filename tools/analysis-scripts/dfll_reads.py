"""Linear literal-based byte references, excluding indirect paths."""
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
 regs={}
 last=0
 print(p.name)
 for pc,s in sorted(ops.items()):
  if pc!=last:regs.clear()
  last=pc+(2 if '.n ' in s else 3)
  op,_,args=s.partition(' ')
  a=args.split(', ')
  if op in ('l8ui','s8i') and a[1] in regs:
   addr,origin=regs[a[1]]
   off=addr+int(a[2],0)-base
   if off in (0x3cc,0x3cd,0x44b):print(hex(off),hex(origin),hex(pc),s)
  if op=='l32r':regs[a[0]]=lit(pc),pc
  elif op.startswith(('ret','j','entry','call0')):regs.clear()
  elif op.startswith('call8'):
   for i in range(8,16):regs.pop('a'+str(i),None)
  elif not op.startswith(('b','s8i','s16i','s32i')):regs.pop(a[0],None)
