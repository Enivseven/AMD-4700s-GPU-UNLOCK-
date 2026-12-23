"""Run from amdgpu/. Keep unobserved values separate from explicit zeroes."""
from pathlib import Path
import re,csv,sys
b=Path(__file__).resolve().parent
h=Path('../include/asic_reg/gc/gc_10_1_0_offset.h').read_text()
regs=dict(re.findall(r'^#define mm(\w+)\s+(0x[\da-fA-F]+|[01])\s*$',h,re.M))
def read(p):
 s=p.read_text(errors='replace')
 rows={}
 for a,v in re.findall(r'L2WIN ([0-9a-f]{4}) = ([0-9a-f]{8})',s):
  if a=='15e0': rows={}
  rows[0,int(a,16)]=v
 for seg,a,v in re.findall(r'walker seg(\d) ([0-9a-f]{4}) = ([0-9a-f]{8})',s):
  rows[int(seg),int(a,16)]=v
 return rows
x=read(Path(sys.argv[1]) if len(sys.argv)>1 else b/'round13-input.log')
y=read(Path(sys.argv[2]) if len(sys.argv)>2 else b/'bc250-l2win-dump.txt')
names=set(re.findall(r'WALKER_REG\(([A-Z0-9_]+)\)',Path('gfx_v10_0.c').read_text()))
names.update('CP_STAT CP_STALLED_STAT3 GRBM_STATUS2 GRBM_STATUS3 GCR_CMD_STATUS CPG_UTCL1_STATUS TCI_STATUS CHC_STATUS'.split())
names.update(n for n,v in regs.items() if not n.endswith('_BASE_IDX') and regs.get(n+'_BASE_IDX')=='0' and (0x15e0<=int(v,0)<=0x1606 or n.startswith('GCVM_CONTEXT0_') or n.startswith('GCVM_INVALIDATE_ENG17_')))
out=csv.writer(sys.stdout)
out.writerow(['segment','dword','register','4700S','BC250','comparison'])
for seg,a,n in sorted((int(regs[n+'_BASE_IDX']),int(regs[n],0),n) for n in names):
 l,r=x.get((seg,a)),y.get((seg,a))
 out.writerow([seg,hex(a),n,l,r,'missing' if l is None or r is None else 'same' if l==r else 'different'])
