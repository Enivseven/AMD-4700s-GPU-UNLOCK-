"""Offline cross-check of address units and window sizes on two saved devices."""
import json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=(root/'sources/gc_10_1_0_offset.h').read_text()
shots=json.loads((root/'logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text())
gc=[]
for field in ('OFFSET','LOCATION_BASE','LOCATION_TOP'):
    relative=int(re.search(r'#define mmGCMC_VM_FB_'+field+r'\s+(0x\w+)',src)[1],16)
    gc.append(hex(4*(0x1260+relative)))
print('BC GC segment 0 dword base 0x1260, byte offsets',gc)
for dev,row in shots.items():
    mb=int(row['0x378c'],16)
    for name,keys in [('MM',['0x6a15c','0x6a1b0','0x6a1b4']),('GC',gc)]:
        off,base,top=[int(row[k],16) for k in keys]
        print(dev,mb,name,end=' ')
        if 0xffffffff in (off,base,top):
            print('unresolved all-ones field')
            continue
        print('base-to-top MiB',(top-base+1)*16,'offset-to-top MiB',(top-off+1)*16,
              'offset plus capacity exclusive',hex((off<<24)+(mb<<20)),
              'BC table22 top model',hex(0xf3ff+(mb>>4)), 'observed top',hex(top))
