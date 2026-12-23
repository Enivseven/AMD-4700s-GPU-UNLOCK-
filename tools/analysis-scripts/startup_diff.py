from pathlib import Path
from collections import defaultdict
a=defaultdict(list)
for line in Path('logs/xtensa/startup-wide.txt').read_text().splitlines():
 _,name,pc,op,*_,addr=line.split()
 a[name,int(addr,16),op.split('.')[0]].append(pc)
for name,addr,op in sorted(a):
 other='c03' if name=='bc250' else 'bc250'
 if (other,addr,op) not in a:
  print(name,hex(addr),op,*a[name,addr,op])
for name,addr,op in sorted(a):
 if name=='bc250' and ('c03',addr,op) in a:
  b=a['c03',addr,op]
  if len(b)!=len(a[name,addr,op]):
   print('unequal sites',hex(addr),op,a[name,addr,op],b)
import re,json,struct
p=Path('logs/xtensa')
def windows(name):
 q=next(p.glob(name+'*-queues.json'))
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ver='58.7.1' if name=='bc250' else '46.D.0'
 ins={}
 for f in [q.with_name(q.stem.replace('-queues','-body.instructions.tsv')),p/f'entry-{ver}.instructions.tsv',p/f'cases-{ver}.instructions.tsv']:
  for l in f.read_text().splitlines()[1:]:
   k,n,s=l.split('\t')
   if s.startswith('l32r '):
    s=s.split(',')[0]+', '+hex(struct.unpack_from('<I',d,int(s.split()[-1],16))[0])
   else:s=re.sub('0x[0-9a-f]{8}', 'target',s)
   ins[int(k,16)]=re.sub(r'\ba\d+\b','r',s)
 keys=sorted(ins)
 return lambda pc:tuple(ins[k] for k in keys[keys.index(int(pc,16))-5:keys.index(int(pc,16))+1])
w1,w2=windows('bc250'),windows('c03')
for name,addr,op in sorted(a):
 if name=='bc250' and op.startswith('s') and ('c03',addr,op) in a:
  b=a['c03',addr,op]
  if sorted(map(w1,a[name,addr,op]))!=sorted(map(w2,b)):
   print('store window differs',hex(addr),op,a[name,addr,op],b)
