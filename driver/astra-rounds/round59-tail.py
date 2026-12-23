"""Read only two candidate ATOM headers through the unbound local PCI aperture."""
import mmap,struct
from pathlib import Path
p=Path('/sys/bus/pci/devices/0000:01:00.0')
def check():
    if (p/'driver').is_symlink() or (p/'driver').exists(): raise SystemExit('bound')
    if (p/'power_state').read_text().strip()!='D0' or (p/'power/runtime_status').read_text().strip()!='active': raise SystemExit('inactive')
    with (p/'config').open('rb',buffering=0) as cfg:
        if struct.unpack('<HHH',cfg.read(6))!=(0x1002,0x13fd,3): raise SystemExit('unexpected PCI configuration')
    start,end,flags=map(lambda x:int(x,16),(p/'resource').read_text().splitlines()[0].split())
    if (start,end)!=(0xb0000000,0xbfffffff) or flags&0x2200!=0x2200 or (p/'resource0').stat().st_size!=0x10000000: raise SystemExit('unexpected BAR0')
check()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'unbound 13fd')
with (p/'resource0').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0xffff000) as m:
    check()
    for x in [0x800,0xc00]:
        print('BAR0',hex(0xffff000+x),m[x:x+4].hex(' '))
    check()
