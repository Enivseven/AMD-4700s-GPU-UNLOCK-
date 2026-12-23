"""Cross-check ATOM 1a against archived Linux definitions and C03 observations."""
from pathlib import Path
import re,json
def defs(pattern):
 return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[\da-fA-F]+|\d+)L?\s*$',next(Path('sources').glob(pattern)).read_text(),re.M)}
base=defs('navi10_ip_offset*')
for ver,idx,size in [('6_1','mmMM_INDEX_HI','mmRCC_PF_0_0_RCC_CONFIG_MEMSIZE'),('2_3','mmBIF_BX_PF_MM_INDEX_HI','mmRCC_DEV0_EPF0_RCC_CONFIG_MEMSIZE')]:
 h=defs('nbio_'+ver+'_offset*')
 for key,expected in [(idx,6),(size,0xde3),('mmBIF_FB_EN',0xe1f)]:
  addr=base['NBIO_BASE__INST0_SEG'+str(h[key+'_BASE_IDX'])]+h[key]
  assert addr==expected
  print(ver,key,hex(addr),hex(addr*4))
m=defs('nbio_2_3_sh_mask*')
assert m['BIF_FB_EN__FB_READ_EN_MASK']==1 and m['BIF_FB_EN__FB_WRITE_EN_MASK']==2
src=Path('sources/amdgpu_device.c').read_text()
assert re.search(r'tmp = pos >> 31;.{0,220}WREG32_NO_KIQ\(mmMM_INDEX_HI, tmp\)',src,re.S)
p=Path('logs/ssd-evidence')
reads=re.findall(r'amdgpu_device_rreg: 0x13fd, (0x\w+), (0x\w+)',(p/'c03-stock-discovery-rreg.trace').read_text())
assert reads and [(int(k,16),int(v,16)) for k,v in reads if int(k,16) in (6,0xde3,0xe1f)]==[(0xde3,256)]
print('C03 traced reads',len(reads),'index 6 absent')
for line in (p/'combined-c03-gate-run.jsonl').read_text().splitlines():
 r=json.loads(line)
 v={int(k,16):int(x,16) for k,x in r.get('values',{}).items()}
 if 0x387c not in v:continue
 assert 0x18 not in v and v[0x378c]==256
 print(r['event'],v[0x387c],'predicted high index',((v[0x378c]<<20)-1)>>31)
