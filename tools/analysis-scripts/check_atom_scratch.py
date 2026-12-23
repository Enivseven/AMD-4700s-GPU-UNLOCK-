"""Cross-check BC firmware_info and prior C03 traces without accessing devices."""
from pathlib import Path
import re
d=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:]
w=lambda a:int.from_bytes(d[a:a+2],'little')
info=w(w(w(72)+32)+4+4*2)
assert d[info+2:info+4]==bytes([3,1])
diff=[(i,d[info+i],live[info+i]) for i in range(w(info)) if d[info+i]!=live[info+i]]
assert diff==[(16,0,1),(36,255,0)]
print("FirmwareInfo differences",diff)
base=int.from_bytes(d[info+24:info+28],'little')
header=Path('sources/atomfirmware-v6.12.h').read_text()
def constant(name):return int(re.search(name+r'\s*=\s*(\w+)',header)[1],0)
reg=base+constant('ATOM_PRE_OS_MODE_INFO_DEF')
mask=constant('ATOM_ASIC_INIT_COMPLETE')
assert (base,reg,mask)==(0x4c,0x53,512)
a=w(w(w(72)+30)+4)
for off,op in [(16,0x4a),(37,0x0d)]:
 assert d[a+off:a+off+8]==bytes([op,5])+reg.to_bytes(2,'little')+mask.to_bytes(4,'little')
p=Path('logs/ssd-evidence')
v=re.findall(r'4700S pre-discovery BAR5\['+hex(reg*4)+r'\]=(0x\w+)',(p/'c03-post-preparation-driver-probe.txt').read_text())
assert v==['0x00000000']
print('BC scratch base',hex(base),'byte address',hex(reg*4),'C03',v,'complete flag',bool(int(v[0],16)&mask))
s=(p/'c03-stock-discovery-selectors.trace').read_text()
assert re.findall(r'amdgpu_device_wreg: 0x13fd, 0x00000006, (0x\w+)',s)==['0x00000000']
print('Separate C03 selector trace shows one index 6 write of zero, no readback implied')
