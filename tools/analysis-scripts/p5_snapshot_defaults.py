"""Static GC10.1 names and reference values for P5 paired copies."""
from pathlib import Path
import re,collections
def header(kind):
 return {k:int(v,0) for k,v in re.findall(r'^#define\s+(mm\w+)\s+(0x[\da-fA-F]+|\d+)\s*$',Path(f'sources/gc_10_1_0_{kind}-6.19.10.h').read_text(),re.M)}
def names():
 o=header('offset')
 n=collections.defaultdict(list)
 for k,v in o.items():
  b=o.get(k+'_BASE_IDX')
  if b in (0,1):n[(0x1104980,0x1128000)[b]+4*v].append(k)
 return n
if __name__=='__main__':
 n=names();d=header('default')
 counts=collections.Counter()
 for line in Path('logs/xtensa/p5-snapshot.txt').read_text().splitlines()[1:]:
  off,a,_,_,b,_,_,stored=map(lambda x:int(x,16),line.split())
  assert a==b and stored==0
  vals=[d.get(k+'_DEFAULT') for k in n[a]]
  label='unknown' if len(vals)!=1 or vals[0] is None else 'zero' if not vals[0] else 'nonzero'
  counts[label]+=1
  print(hex(off),hex(a),label,*n[a],*[hex(v) for v in vals if v is not None])
 assert sum(counts.values())==63
 print(counts)
