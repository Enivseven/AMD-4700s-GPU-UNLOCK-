"""Fit VM engine spacing without using any BC segment base."""
from pathlib import Path
import re,struct,json
p=Path('logs/xtensa')
q=next(p.glob('c03*queues.json'))
d=Path(json.loads(q.read_text())['file']).read_bytes()
ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
bases=[struct.unpack_from('<I',d,int(s.split()[-1],16))[0] for k,s in sorted(ops.items()) if 0x1f78c<=k<0x1f80a and s.startswith('l32r a5,')]
assert bases==[0x110a200,0x1169a00]
for i,block in enumerate(['GC','MM']):
 start=0x1f7a2+i*54
 pcs=[start+j for j in (12,37,0,6)]
 assert all(', a5, ' in ops[k] for k in pcs)
 loc=[(bases[i]-0x1100000+int(ops[k].split()[-1],16))//4 for k in pcs]
 print(block,'observed dword deltas',[a-loc[0] for a in loc])
 for ver in (['gc_10_1_0','gc_10_3_0'] if not i else ['mmhub_2_0_0','mmhub_2_3_0']):
  h={k:int(v,0) for k,v in re.findall(r'#define\s+(mm\w+)\s+(0x\w+|\d+)',Path(f'sources/{ver}_offset-6.19.10.h').read_text())}
  engines=sorted(int(m[1]) for k in h if (m:=re.fullmatch('mm'+block+r'VM_INVALIDATE_ENG(\d+)_REQ',k)))
  fits=[]
  for j in engines:
   names=['mm'+block+f'VM_INVALIDATE_ENG{j}_'+f for f in ('REQ','ACK','ADDR_RANGE_LO32','ADDR_RANGE_HI32')]
   assert all(k in h for k in names)
   assert len({h[k+'_BASE_IDX'] for k in names})==1
   offsets={a-h[k] for a,k in zip(loc,names)}
   if len(offsets)==1:fits.append((j,hex(offsets.pop())))
  print(ver,len(engines),'engines',fits)
  anchors={'mmGRBM_STATUS2':0x8008,'mmGRBM_STATUS3':0x801c,'mmGCMC_VM_FB_OFFSET':0xa5ac,'mmGCMC_VM_FB_LOCATION_BASE':0xa600} if not i else {'mmMMMC_VM_FB_OFFSET':0x6a15c,'mmMMMC_VM_FB_LOCATION_BASE':0x6a1b0}
  print('independent candidate bases',[(k,h[k+'_BASE_IDX'],hex(a//4-h[k])) for k,a in anchors.items()])
