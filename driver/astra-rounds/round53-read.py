"""Read-only, unbound 4700S only. No configuration or BAR writes."""
import mmap,struct,time
from pathlib import Path
p=Path('/sys/bus/pci/devices/0000:01:00.0')
def check():
    if (p/'vendor').read_text().strip()!='0x1002' or (p/'device').read_text().strip()!='0x13fd' or (p/'driver').exists(): raise SystemExit('wrong device or bound')
    if (p/'power_state').read_text().strip()!='D0': raise SystemExit('not D0')
    with (p/'config').open('rb',buffering=0) as f:
        if struct.unpack_from('<H',f.read(6),4)[0]!=3: raise SystemExit('unexpected PCI command')
    if (p/'resource5').stat().st_size!=524288 or (p/'power/runtime_status').read_text().strip()!='active': raise SystemExit('unexpected BAR or power state')
check()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'unbound command=3')
with (p/'resource5').open('rb',buffering=0) as f, mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0) as m:
    for i in range(3):
        check()
        print(time.monotonic(),*(f'{n}=0x{struct.unpack_from("<I",m,off)[0]:08x}' for n,off in [('memsize',0x378c),('scratch7',0x14c),('fb',0xa600),('msg33',0x58184),('msg64',0x58200),('mp1_82',0x58a48),('mp1_90',0x58a68)]))
        time.sleep(.05)
