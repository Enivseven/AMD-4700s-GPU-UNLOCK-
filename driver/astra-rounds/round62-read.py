"""Capture ATOM routing, geometry, scratch and EA status in one passive sample series."""
from pathlib import Path
import mmap,struct,time
p=Path('/sys/bus/pci/devices/0000:01:00.0')
did=(p/'device').read_text().strip()
def check():
    if (p/'vendor').read_text().strip()!='0x1002' or did not in ('0x13fd','0x13fe') or (p/'device').read_text().strip()!=did: raise SystemExit('wrong device')
    if (p/'power_state').read_text().strip()!='D0' or (p/'power/runtime_status').read_text().strip()!='active': raise SystemExit('inactive')
    if (p/'resource5').stat().st_size!=524288: raise SystemExit('BAR size')
    if did=='0x13fd' and (p/'driver').is_symlink(): raise SystemExit('local bound')
    if did=='0x13fe' and (p/'driver').resolve().name!='amdgpu': raise SystemExit('reference not bound')
    with (p/'config').open('rb',buffering=0) as cfg:
        if not struct.unpack('<HHH',cfg.read(6))[2]&2: raise SystemExit('memory decode off')
check()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip(),did)
with (p/'resource5').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
    for i in range(3):
        check()
        print('sample',i,*(f'{x:#06x}={struct.unpack_from("<I",m,4*x)[0]:#010x}' for x in (0x0053,0x0de3,0x0e1f,0x2002,0x296b,0x2975,0x2976,0x2981,0x2985,0x2986,0x2702,0x277a,0x277b,0x2a0a,0x2afa,0xcc4a,0x2980)))
        time.sleep(.05)

