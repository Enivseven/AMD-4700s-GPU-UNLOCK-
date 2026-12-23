"""Linear affine tracking of Xtensa 7*i idioms in clock-table accessors."""
from pathlib import Path
import struct,json,collections
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 row=d.index(struct.pack('<I',0x5b114))-20
 r={};seeds=set();seen=set();fields=collections.defaultdict(list)
 for line in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]:
  pc,n,s=line.split('\t')
  op,*a=s.replace(',','').split()
  op=op.removesuffix('.n')
  if op in ('entry','retw','ret','j','jx'):r.clear();continue
  if op.startswith('call'):
   for i in range(8,16):r.pop('a'+str(i),None)
   continue
  if op in ('s8i','s16i','s32i','ssi','l8ui','l16ui','l32i','lsi') and a[1] in r:
   b,k,t=r[a[1]]
   x=b+int(a[2],0)-row
   if k==28 and -28<=x<56:
    fields[op[0],x].append(pc);seen.add(t)
  if op.startswith(('b','s8i','s16i','s32i','ssi','loop','wsr')) or not a:continue
  out=None
  try:
   if op=='l32r':out=(struct.unpack_from('<I',d,int(a[1],0))[0],0,None)
   elif op=='subx8' and a[1]==a[2]:out=(0,7,pc);seeds.add(pc)
   elif op=='mov':out=r[a[1]]
   elif op in ('addi','addmi','slli'):
    b,k,t=r[a[1]];v=int(a[2],0)
    out=(b<<v,k<<v,t) if op=='slli' else (b+v,k,t)
   elif op in ('add','addx4','addx2','addx8'):
    b,k,t=r[a[1]];c,l,u=r[a[2]];m=1 if op=='add' else int(op[-1])
    if not(t and u):out=(m*b+c,m*k+l,t or u)
  except KeyError:pass
  r.pop(a[0],None)
  if out:r[a[0]]=out
 print(q.stem,'matched',len(seen),'of',len(seeds),'other',sorted(seeds-seen))
 for key in sorted(fields):print(*key,*fields[key])
 listing={a:s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 assert len(seen)==19 and len(seeds-seen)==3
 for addr in seeds-seen:assert listing[f'{int(addr,16)+3:08x}']=='addx8 a3, a3, a8'
 assert {x for op,x in fields if op=='s'}=={2,3,6,16,24,25}
 for (op,x),sites in fields.items():
  if op=='s':
   for addr in sites:assert listing[addr].startswith('ssi ' if x==16 else 's8i ')
 assert [len(fields['l',i]) for i in (0,1,20)]==[8,1,7]
