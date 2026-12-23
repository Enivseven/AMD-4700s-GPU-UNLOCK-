"""Verify the known two ATOM tables in reserved UMA. Report hashes only."""
import os,hashlib,struct,mmap
from pathlib import Path
p=Path('/sys/bus/pci/devices/0000:01:00.0')
def validate():
    if (p/'driver').is_symlink() or (p/'driver').exists(): raise SystemExit('bound')
    if (p/'power_state').read_text().strip()!='D0' or (p/'power/runtime_status').read_text().strip()!='active': raise SystemExit('inactive')
    with (p/'config').open('rb',buffering=0) as cfg:
        if struct.unpack('<HHH',cfg.read(6))!=(0x1002,0x13fd,3): raise SystemExit('unexpected PCI configuration')
    if (p/'resource5').stat().st_size!=524288:raise SystemExit('wrong BAR size')
    if not any(tuple((q/k).read_text().strip() for k in ('start','end','type'))==('0x460000000','0x46fffffff','Reserved') for q in Path('/sys/firmware/memmap').iterdir()):raise SystemExit('no matching UMA reservation')
validate()
print('boot',Path('/proc/sys/kernel/random/boot_id').read_text().strip())
with (p/'resource5').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0x3000) as m:
    def reg(x):return struct.unpack_from('<I',m,x-0x3000)[0]
    print('memsize',hex(reg(0x378c)),'BIF_FB_EN',hex(reg(0x387c)))
    if reg(0x378c)!=256:raise SystemExit('wrong size')
    validate()
    with open('/dev/mem','rb',buffering=0) as mem,mmap.mmap(mem.fileno(),4096,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0x46ffff000) as page:
        if page[0x800:0x804]!=bytes.fromhex('0004010b'):raise SystemExit('ATOM header mismatch')
        for address in (0x46ffff800,0x46ffffc00):
            data=page[address-0x46ffff000:address-0x46ffff000+1024]
            if len(data)!=1024 or page[address-0x46ffff000:address-0x46ffff000+1024]!=data:raise SystemExit('short or unstable read')
            print(hex(address),'nonzero',len(data)-data.count(0),'sha256',hashlib.sha256(data).hexdigest())
    validate()
# The exact 10 KiB native discovery region from amdgpu_discovery.h.
validate()
with open('/dev/mem','rb',buffering=0) as mem,mmap.mmap(mem.fileno(),10240,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0x46fff0000) as page:
    data=page[:]
    if page[:]!=data: raise SystemExit('unstable discovery region')
    print('discovery',hex(0x46fff0000),'prefix',data[:4].hex(),'all_ff',data==bytes([255])*len(data),'signature_position',data.find(bytes.fromhex('07142128')),'IPDS_position',data.find(b'IPDS'))
validate()
