"""Find the first P5 write contradicting the same C03 sample even with arbitrary UMC sources."""
from pathlib import Path
import re,runpy
p=Path('logs')
meas={int(a,16):int(b,16) for a,b in re.findall(r'4700S pre-discovery BAR5\[(0x\w+)\]=(0x\w+)',(p/'ssd-evidence/c03-post-preparation-driver-probe.txt').read_text())}
assert len(meas)==20
ipd=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse'](p/'ssd-evidence/bc250-reference-ipd.bin')
u,=[i for i in ipd['ips'] if i['name']=='UMC' and not i['instance']]
base=int(u['bases'][0],16)*4
assert base==0x50000
print('UMC',u['version'],hex(base))
cases=(p/'xtensa/gop-profiles.txt').read_text().split('\nCASE ')[1:]
for case in cases:
 prof=re.search(r'^PROFILE (\d+) (\d+) (\d+)',case,re.M)
 if not prof or prof[1]!='256':continue
 deps={};fixed={};source=None;first=None
 for pc,rw,a,b in re.findall(r'^(0x\w+) (RD|WR) (0x\w+) (0x\w+)$',case,re.M):
  a,b=int(a,16),int(b,16)
  if pc=='0xa8b5' and rw=='RD':
   assert base<=a<base+256
   source=a
  if rw!='WR' or a not in meas:continue
  if pc=='0xa8d5':
   assert source is not None
   deps[a]=source
   source=None
  else:
   fixed[a]=b
   if meas[a]!=b and not first:first=(pc,hex(a))
 print('scratch/posted',prof[2],prof[3],'first incompatible write',first,'fixed deltas',[(hex(k),hex(meas[k]),hex(v)) for k,v in fixed.items() if meas[k]!=v])
 if prof[2]=='0':
  assert first==('0xa698','0x6a1b0') and set(fixed)=={0x6a1b0,0x6a1b4,0x14c}
  assert len(set(deps.values()))==len(deps)==16
  if prof[3]=='0':
   for k,v in deps.items():print('required UMC input',hex(v),'for',hex(k),hex(meas[k]))
 else:assert not fixed and not deps
pei=next(l for l in (p/'xtensa/pei-fb-replay.txt').read_text().splitlines() if l.startswith('4700s-c03--'))
size,start,top=[int(k,16) for k in pei.split()[2].split('/')]
assert (start,top)==(meas[0x6a15c],meas[0x6a1b4]) and meas[0x6a1b0]==meas[0x14c]==0
for v in ('2_0_0','2_3_0'):
 h=Path('sources/mmhub_'+v+'_default-6.19.10.h').read_text()
 for key in ('BASE','TOP'):
  assert int(re.search('mmMMMC_VM_FB_LOCATION_'+key+r'_DEFAULT\s+(0x\w+)',h)[1],16)==0
print('PEI compatible',size,hex(start),hex(top),'both candidate reset top values are zero')
