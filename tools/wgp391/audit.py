"""Audit saved Vulkan runs from the research directory. No device access."""
import re,sys,runpy,hashlib
from pathlib import Path as P
assert __debug__
sys.path.insert(0,str(P('round318').resolve()))
from window import verify
from observe import parse,check
old=runpy.run_path('public135/tools/check_wgp_coverage.py')
ref=P('round350/digits.result').read_bytes()
print('| WGP | SE | SA | Raw ID | Prior kernel CU pair | Vulkan compute | Isolated 3D | Peak CPU Tctl (°C) | Fence |')
print('|---:|---:|---:|---:|---|---|---|---:|---:|')
prev=None
for i in range(20):
 t=f'{i:02}';d=P('round391/test'+t);se,idx=divmod(i,10);sa,raw=divmod(old['CODES'][idx],16)
 for j in (0,1):
  k=2*i+j+1
  data=P(f'round134-target-{k}.log').read_text()
  old['audit'](data,k)
  assert old['selection_mask'](data,k)==[5,10][j]
 if not (d/'pass').exists() and '--partial' in sys.argv:
  print(f'| {t} | {se} | {sa} | {raw} | Pass | Pending | Unverified | — | — |')
  continue
 assert (d/'pass').read_text()==f'PASS {t}\n'
 assert (d/'count').read_text()=='1'
 states=[parse((d/f'progress.{j}').read_text()) for j in [0,1]]
 if prev:check(prev,states[0],0,0)
 verify(d,'compute',1,False)
 prev=states[1]
 a=[0,0];a[se]=3<<(2*idx)
 trace=(d/'trace').read_text().splitlines()
 assert [x for x in trace if x.startswith('WGP391')]==[f'WGP391 {t} {a[0]:08x} {a[1]:08x}']*4
 assert trace[-2:]==['CYAN244 permitted compute submit','complete batch=0 checked=1344 guards=64']
 assert trace.count(trace[-2])==1
 assert all('zero outstanding references' in (d/f).read_text() for f in ['before','after'])
 r=(d/'result').read_bytes()
 assert r.startswith(ref)
 match=re.fullmatch(rb'sampled peak Tctl=([0-9.]+) C minimum fan=(\d+) RPM\n',r[len(ref):])
 temp=float(match[1]);assert 0<temp<75 and int(match[2])>=1500
 print(f'| {t} | {se} | {sa} | {raw} | Pass | Pass | Unverified | {temp:g} | {prev.compute.target} |')
