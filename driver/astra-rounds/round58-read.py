"""Read-only late, unbound sample. Never writes PCI config, BARs or selectors."""
from pathlib import Path
import collections, mmap, struct, time
p=Path('/sys/bus/pci/devices/0000:01:00.0')
def check():
    if (p/'driver').is_symlink() or (p/'driver').exists(): raise SystemExit('bound')
    if (p/'power_state').read_text().strip()!='D0' or (p/'power/runtime_status').read_text().strip()!='active': raise SystemExit('inactive')
    with (p/'config').open('rb',buffering=0) as cfg:
        if struct.unpack('<HHH',cfg.read(6))!=(0x1002,0x13fd,3): raise SystemExit('unexpected PCI configuration')
    if (p/'resource5').stat().st_size!=524288: raise SystemExit('unexpected BAR5 size')
check()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'late unbound PCI command 3')
with (p/'resource5').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
    def reg(off): return struct.unpack_from('<I',m,off)[0]
    def controls(phase):
        check()
        print(phase,*(f'{name}={reg(off):#010x}' for name,off in [('memsize',0x378c),('scratch7',0x14c),('scratch11',0x15c),('scratch12',0x160),('scratch13',0x164),('msg64',0x58200),('mp1_82',0x58a48),('mp1_90',0x58a68)]))
    controls('before')
    start=time.monotonic()
    counts=collections.Counter()
    for i in range(2000):
        if i%50==0: check()
        counts[reg(0x58184)]+=1
        time.sleep(.001)
    print('start',start,'elapsed',time.monotonic()-start,'msg33',[(hex(k),v) for k,v in counts.items()])
    controls('after')
