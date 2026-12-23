"""Read-only, BC-250 P3, before the first amdgpu bind. No driver management."""
import mmap,struct,time
from pathlib import Path
PCI='sys/bus/pci/devices/0000:01:00.0'
REGS={'memsize':0x378c,'scratch7':0x14c,'scratch11':0x15c,'scratch12':0x160,
      'scratch13':0x164,'msg33':0x58184,'msg64':0x58200}
def capture(root=Path('/')):
    p=root/PCI
    def validate():
        if (root/'sys/module/amdgpu').exists() or (p/'driver').is_symlink() or (p/'driver').exists():
            raise SystemExit('driver present, do not unbind')
        for name,value in [('vendor','0x1002'),('device','0x13fe'),('power_state','D0'),('power/runtime_status','active')]:
            if (p/name).read_text().strip()!=value:
                raise SystemExit('unexpected '+name)
        if (p/'resource5').stat().st_size!=524288:
            raise SystemExit('unexpected BAR size')
        with (p/'config').open('rb',buffering=0) as f:
            vendor,device,command=struct.unpack('<HHH',f.read(6))
        if (vendor,device)!=(0x1002,0x13fe) or not command&2:
            raise SystemExit('identity or memory decode mismatch')
        return command
    boot=(root/'proc/sys/kernel/random/boot_id').read_text().strip()
    cmd=validate()
    with (p/'resource5').open('rb',buffering=0) as f, mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
        samples=[]
        for _ in range(2):
            if validate()!=cmd: raise SystemExit('command changed')
            samples.append({k:struct.unpack_from('<I',m,x)[0] for k,x in REGS.items()})
        if validate()!=cmd: raise SystemExit('command changed')
    print('boot',boot,'monotonic',time.monotonic(),'pci_command',hex(cmd))
    for s in samples: print(*(f'{k}={v:#010x}' for k,v in s.items()))
    if samples[0]!=samples[1] or any(s[k]==0xffffffff for s in samples for k in REGS if k.startswith('scratch')):
        raise SystemExit('unstable or unavailable scratch sample')
    return samples[0]
if __name__=='__main__': capture()
