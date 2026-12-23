"""Fit dword strides to independent BC ATOM destination pairs and 4700S values."""
from pathlib import Path
import re
obs={int(k,16)//4:int(v,16) for k,v in re.findall(r'BAR5\[(0x\w+)\]=(0x\w+)',Path('logs/ssd-evidence/c03-post-preparation-driver-probe.txt').read_text())}
rows=[tuple(int(x,16) for x in line.split()[:3]) for line in Path('logs/xtensa/atom16-copies.txt').read_text().splitlines()[1:]]
assert len(rows)==16
for ver,prefix,base,col in [('gc_10_1_0','mmGCEA',0x1260,1),('mmhub_2_0_0','mmMMEA0',0x1a000,2),('mmhub_2_3_0','mmMMEA0',0x1a000,2)]:
 def defs(k):
  return {x:int(y,0) for x,y in re.findall(r'#define\s+('+prefix+r'_ADDRDEC\w+)\s+(0x\w+|\d+)',Path(f'sources/{ver}_{k}-6.19.10.h').read_text())}
 h,d=defs('offset'),defs('default')
 idx={v:k for k,v in h.items() if not k.endswith('_BASE_IDX')}
 for shift in range(-8,9):
  keys=[idx.get(r[col]-base+shift,'') for r in rows]
  hits=sum(d.get(k+'_DEFAULT')==obs[r[2]] for k,r in zip(keys,rows))
  if hits==16 or shift==0:
   print(ver,shift,hits,[k[len(prefix):] for k in keys])
