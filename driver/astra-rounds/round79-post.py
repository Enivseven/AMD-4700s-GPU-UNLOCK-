"""Capture paired MMHUB and GFXHUB framebuffer state in one passive sample series."""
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
umc=[0x14000+x for x in (0,4,8,10,12,16,20,21,28,30,50,51,52,53,54,58)]
dst=[0x2a00+x for x in (0x67,0x6b,0x6f,0x71,0x73,0x75,0x79,0x7b,0x7d,0x7f,0x49,0x4a,0x4b,0x4c,0x4d,0x51)]
check()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip(),did)
with (p/'resource5').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
    for i in range(3):
        check()
        print('sample',i,*(f'{x:#06x}={struct.unpack_from("<I",m,4*x)[0]:#010x}' for x in (0xde3,0x2002,0x2007,0x277b,0x2afa,0xcc34,0xcc4a,0x2980,0x2985,0x2986,0x2a47,0x2a67,*range(0x1a850,0x1a858),0x1a85e,0x1a861,0x1a862,0x1a86c,0x1a86d,0x1a871,0x1a872,0x1a134,0x1a135,0x1a143,0x1a147,*[x+0x17700 for x in dst],*umc)))
        time.sleep(.05)

