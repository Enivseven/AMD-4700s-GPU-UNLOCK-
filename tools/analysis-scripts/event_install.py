"""Audit raw slot setter calls and local constant operands."""
from pathlib import Path
import struct,json,re
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 pcs=sorted(ops)
 calls=[a for a,x in enumerate(d[:-2]) if x&63==37 and (a&~3)+4+4*(int.from_bytes(d[a:a+3],'little',signed=True)>>6)==0x1b1e4]
 print(p.stem,len(calls))
 for a in calls:
  if ops.get(a)!='call8 0x0001b1e4':
   print('raw only',hex(a));continue
  i=pcs.index(a);args={}
  for k in reversed(pcs[i-20:i]):
   s=ops[k]
   if s.startswith(('entry','call','ret','j ','b')):break
   m=re.match(r'(\S+) (a1[01]), (.*)',s)
   if not m:continue
   op,r,arg=m.groups()
   if op.startswith(('s32','s16','s8')) or r in args:continue
   args[r]=int(arg,0) if op.startswith('movi') else struct.unpack_from('<I',d,int(arg,0))[0] if op=='l32r' else None
  print(hex(a),*[hex(args[r]) if args.get(r)!=None else '?' for r in ['a10','a11']])
