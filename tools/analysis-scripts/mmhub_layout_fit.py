"""Fit one segment base to named framebuffer and address-decoder groups."""
from pathlib import Path
import re,json
p=Path('logs/ssd-evidence')
pair=json.loads((p/'paired-mmhub-gfxhub-fb-readonly.json').read_text())
obs={int(k,16):int(v,16) for k,v in re.findall(r'BAR5\[(0x\w+)\]=(0x\w+)',(p/'c03-post-preparation-driver-probe.txt').read_text())}
fb=[0x6a15c,0x6a1b0,0x6a1b4]
assert all(obs[k]==int(pair['0x13fd'][hex(k)],16) for k in fb)
print('same values in separate records',list(map(hex,map(obs.get,fb))))
for ver in ('2_0_0','2_3_0'):
 def defs(kind):
  s=Path(f'sources/mmhub_{ver}_{kind}-6.19.10.h').read_text()
  return {k:int(v,0) for k,v in re.findall(r'#define\s+(mm\w+)\s+(0x\w+|\d+)',s)}
 h,d=defs('offset'),defs('default')
 names=['mmMMMC_VM_FB_'+k for k in ('OFFSET','LOCATION_BASE','LOCATION_TOP')]
 seg,={h[k+'_BASE_IDX'] for k in names}
 base,={a//4-h[k] for a,k in zip(fb,names)}
 print(ver,'segment',seg,'base required for FB',hex(base))
 index={v:k for k,v in h.items() if not k.endswith('_BASE_IDX') and h.get(k+'_BASE_IDX')==seg}
 for b in sorted({base,0x1a000}):
  rows=[(index.get(a//4-b,''),v) for a,v in obs.items() if 0x68500<=a<0x68600]
  assert len(rows)==16
  print('base',hex(b),'FB names',[index.get(a//4-b) for a in fb])
  print('decoder names',sum(k.startswith('mmMMEA0_ADDRDEC') for k,v in rows),'decoder default matches',sum(k.startswith('mmMMEA0_ADDRDEC') and d.get(k+'_DEFAULT')==v for k,v in rows))
