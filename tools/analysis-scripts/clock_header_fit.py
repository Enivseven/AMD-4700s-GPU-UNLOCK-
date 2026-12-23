"""Cross-check clock descriptor address patterns with Linux register headers."""
from pathlib import Path
import re,struct
def defs(name):
 return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+|[0-9]+)',Path('sources',name).read_text(),re.M)}
base=defs('navi10_ip_offset-v6.12.h')
d=next(Path('extracted/smu/body').glob('*0x8*58.7*bin')).read_bytes()
w=lambda a:struct.unpack_from('<I',d,a)[0]
parent=w(0x1745c)
slot=lambda i:parent+0x254+28*i
assert slot(0)==w(0x178c4)+0x90
for i in range(8):
 row=parent+i*72
 a=w(row+8)
 print('group',i,hex(a),'pll candidate',hex(a+w(row+28)))
for ver,key in [('10_0_2','mmCLK1_CLK3_DFS_CNTL'),('11_0_0','mmCLK3_0_CLK3_CLK2_DFS_CNTL')]:
 h=defs(f'v612-clk_{ver}_offset.h')
 idx=h[key+'_BASE_IDX']
 seg=base[f'CLK_BASE__INST0_SEG{idx}']*4
 addr=seg+4*h[key]
 print(key,hex(addr),'nearest',min((abs(w(slot(i))-addr),i) for i in range(27)))
 if idx==1:
  print('CLK1 bypass relative to DFS',hex(4*(h['mmCLK1_CLK3_BYPASS_CNTL']-h[key])))
  assert 4*(h['mmCLK1_CLK3_BYPASS_CNTL']-h[key])==32
for i in (3,4,5,6,25):
 k=slot(i)
 print('selector',i,'group/member',tuple(d[k-20:k-18]),'base / extra / bypass / status',*(hex(w(k)+v) for v in [0,28,32,36]))
