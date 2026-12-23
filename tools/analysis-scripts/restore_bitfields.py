"""Resolve packed fields in the post-command-9 helper, offline only."""
from pathlib import Path
import struct,json,re
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(k):return int(ops[k].split()[-1],16)
 def word(k):return struct.unpack_from('<I',d,k)[0]
 def lit(k):return word(target(k))
 start,=[k-0x66 for k,v in ops.items() if v=='s32i a8, a2, 0x200' and ops.get(k+0x267)=='bbci a13, 0x8, 0x%08x'%(k+0x261)]
 reader=target(start+14)
 assert lit(reader+3)==0x115d004 and lit(reader+21)==0x115d000
 assert lit(start+0x52)==0x115f600
 regs={};fields=[];stores=[];shape=[]
 for pc,s in sorted(ops.items()):
  if not start<=pc<=start+0x2e1:continue
  shape.append(re.sub('0x[0-9a-f]{8}','T',s))
  m=re.match(r'(l32r|movi.n|movi) (a\d+), ',s)
  if m:regs[m[2]]=lit(pc) if m[1]=='l32r' else target(pc)
  if s.startswith('call8'):
   assert target(pc)==reader
   fields.append((regs.pop('a10'),regs.pop('a11')))
  if s.startswith('s32i ') and ', a2, ' in s:stores.append(0x115f600+target(pc))
 print(name,hex(start),hex(reader),len(fields),len(stores))
 if name=='bc250':
  ref=fields,stores,shape
  print([(hex(x),n) for x,n in fields])
  print(list(map(hex,stores)))
 assert ref==(fields,stores,shape)
 pool=lit(start+3)
 assert pool==lit(start+0x2b1)
 a,b=word(pool+0x200),word(pool+0x22c)
 poll=((a+b)&lit(start+0x2ba))+lit(start+0x2bd)+0x200
 print('poll from archived words',hex(a),hex(b),hex(poll),'count',len(shape),'reader mask encoding',d[reader+6:reader+8].hex())
 assert ops[start+0x2cd].startswith('bbci a13, 0x8,')
 assert target(reader+0x5b)==reader
 import collections
 byfield=collections.defaultdict(list)
 missing=[]
 values={}
 bits={x+i for x,n in fields for i in range(n)}
 for pc,s in sorted(ops.items()):
  op,*args=s.replace(',','').split()
  if op=='entry' or op=='j' or op.startswith('ret'):values.clear()
  if op.startswith('call'):
   if s in [f'call8 0x{r:08x}' for r in (reader,reader+0x54)]:
    x,n=values.get('a10'),values.get('a11')
    if x is None or n is None:missing.append((hex(pc),x,n))
    else:byfield[x,n].append(pc)
   values={r:v for r,v in values.items() if int(r[1:])<8 and op=='call8'}
   continue
  if not args or op.startswith(('b','s32i','s8i','s16i','wsr')) or not re.fullmatch('a[0-9]+',args[0]):continue
  value=None
  if op=='l32r':value=lit(pc)
  if op in ('movi.n','movi'):value=target(pc)
  if op in ('addi','addi.n','addmi','mov','mov.n') and args[1] in values:value=values[args[1]]+(target(pc) if len(args)>2 else 0)
  values.pop(args[0],None)
  if value is not None:values[args[0]]=value
 assert all(any(start<=k<start+0x2e3 for k in byfield[f]) for f in fields)
 print('resolved',sum(map(len,byfield.values())),'unknown',len(missing),'overlap bits',len(bits))
 for (x,n),sites in sorted(byfield.items()):
  if bits.intersection(range(x,x+n)):
   for k in sites:
    if not start<=k<start+0x2e3:print('overlap',hex(x),n,hex(k),ops.get(k+3))
 print('unresolved',missing)
 if name=='bc250':p5=set(byfield)
 if name=='c03':
  print('P5 unique',[(hex(x),n) for x,n in sorted(p5-set(byfield))])
  print('C03 unique',[(hex(x),n) for x,n in sorted(set(byfield)-p5)])
 if name=='bc250':p5sites=byfield
 else:
  assert set(byfield)<=p5
  if name=='c03':
   for f in sorted(p5-set(byfield)):
    print('extra',hex(f[0]),f[1],*[hex(k) for k in p5sites[f]])
  if name=='board':boardset=set(byfield)
  else:assert set(byfield)==boardset
 if name=='bc250':
  assert lit(0x2abe1)==0x2d26 and lit(0x2abef)==0x2d22
  print('conditional float additions',*[struct.unpack_from('<f',d,k)[0] for k in (0x17ffc,0x18000,0x17ff8)])
