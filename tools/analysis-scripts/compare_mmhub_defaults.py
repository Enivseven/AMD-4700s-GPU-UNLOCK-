"""Compare relative MMEA0 layouts only. Do not assume the same segment numbering."""
from pathlib import Path
import re
def table(ver):
 def defs(kind):
  s=Path(f'sources/mmhub_{ver}_{kind}-6.19.10.h').read_text()
  return {k:int(v,0) for k,v in re.findall(r'#define\s+(mmMMEA0_ADDRDEC\w+)\s+(0x\w+|\d+)',s)}
 h,d=defs('offset'),defs('default')
 out={}
 for k,v in h.items():
  if k.endswith('_BASE_IDX'):continue
  assert v not in out
  out[v]=(k,h[k+'_BASE_IDX'],d[k+'_DEFAULT'])
 return out
rows=Path('logs/xtensa/c03-mmhub.txt').read_text().splitlines()[1:17]
for ver in ['2_0_0','2_3_0']:
 t=table(ver)
 hits=nonzero=0
 for line in rows:
  old,addr,val,gc=line.split()
  i=int(addr,16)//4-0x1a000
  name,seg,default=t[i]
  same=default==int(val,16)
  hits+=same
  nonzero+=same and default!=0
  print(ver,seg,hex(i),name,val,hex(default),same)
 print(ver,'total',hits,'nonzero matches',nonzero)
