"""Cross-check archived P5 traces with adjacent-revision register definitions."""
from pathlib import Path
import re,collections
log=Path('logs/xtensa')
defs={}
for h in ('default','sh_mask'):
 defs.update({k:int(v,16) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[\dA-Fa-f]+)',Path(f'sources/gc_10_1_0_{h}-6.19.10.h').read_text(),re.M)})
names={int(a,16):n for a,n,_ in map(str.split,(log/'p5-snapshot-names.txt').read_text().splitlines()) if n.startswith('mmGUS_SDP_')}
assert len(names)==7
rows=[list(map(lambda v:int(v,16),s.split())) for s in (log/'p5-snapshot.txt').read_text().splitlines()[1:]]
order=[]
for r in sorted(rows,key=lambda x:x[6]):
 if r[1] not in names:continue
 assert r[1]==r[4] and r[7]==0
 name=names[r[1]]
 order.append(r[1]-0x1100000)
 print(hex(r[6]),name,'reference default',hex(defs[name+'_DEFAULT']))
assert order==[0x330d0,0x33114,0x3311c,0x33118,0x33120,0x33124,0x33128]
for v in [defs['mmGUS_SDP_CREDITS_DEFAULT'],0x3f3fff]:
 print(hex(v),{k:(v&defs['GUS_SDP_CREDITS__'+k+'_MASK'])>>defs['GUS_SDP_CREDITS__'+k+'__SHIFT'] for k in ('TAG_LIMIT','WR_RESP_CREDITS','RD_RESP_CREDITS')})
runs=[]
for line in (log/'gop-profiles.txt').read_text().splitlines():
 if line.startswith('CASE '):runs.append([])
 if re.match('^0x[0-9a-f]+ WR ',line):
  a,v=map(lambda x:int(x,16),line.split()[2:])
  if a in order:runs[-1].append((a,v))
counts=collections.Counter(map(tuple,runs))
assert set(counts)=={(),((order[0],0x3f3fff),(order[-1],1))}
print('cases',len(runs),'pair',len(runs)-counts[()],'neither',counts[()])
