"""Join archived C03 MMHUB observations to BC table 16 destinations, offline."""
from pathlib import Path
import re
def defs(f):
 return {k:int(v,0) for k,v in re.findall(r'#define\s+(\w+)\s+(0x\w+|\d+)',Path(f).read_text())}
h=defs('sources/mmhub_2_0_0_offset-6.19.10.h')
base=defs('sources/navi10_ip_offset-v6.12.h')['MMHUB_BASE__INST0_SEG0']
log=Path('logs/ssd-evidence/c03-post-preparation-driver-probe.txt').read_text()
obs={int(k,16):int(v,16) for k,v in re.findall(r'BAR5\[(0x\w+)\]=(0x\w+)',log)}
def offset(n):
 assert h[n+'_BASE_IDX']==0
 return 4*(base+h[n])
seen=set()
nz=0
print('name mmhub_byte c03_value gc_byte_unmeasured')
for l in Path('logs/xtensa/atom16-copies.txt').read_text().splitlines()[1:]:
 src,gc,mm,name=l.split()
 n=name.replace('mmGCEA','mmMMEA0')
 a=offset(n)
 assert a==4*int(mm,16) and a not in seen
 seen.add(a)
 nz+=obs[a]!=0
 assert obs[a]!=0xffffffff and 4*int(gc,16) not in obs
 print(n,hex(a),f'{obs[a]:#010x}',hex(4*int(gc,16)))
assert len(seen)==16
print('nonzero',nz,'zero',16-nz)
for k in ('OFFSET','LOCATION_BASE','LOCATION_TOP'):
 a=offset('mmMMMC_VM_FB_'+k)
 print(k,hex(a),hex(obs[a]))
