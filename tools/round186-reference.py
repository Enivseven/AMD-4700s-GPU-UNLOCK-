from pathlib import Path
import os,struct
cards=[p for p in Path('/sys/class/drm').glob('card[0-9]*') if p.name[4:].isdigit() and (p/'device/device').read_text().strip()=='0x13fe']
c,=cards
assert (c/'device/vendor').read_text().strip()=='0x1002' and (c/'device/driver').resolve().name=='amdgpu'
assert Path('/sys/module/amdgpu/parameters/async_gfx_ring').read_text().strip()=='1'
fd=os.open('/sys/kernel/debug/dri/'+c.name[4:]+'/amdgpu_regs',os.O_RDONLY)
regs=dict(select=0xdc2,index=0x1e37,me=0xf56,active=0x1e80,mapped=0x1e94,rp=0x1e88,wp=0x1e91,db=0x1e8d,status=0x1e98,rb=0x1f40,select_end=0xdc2)
print(' '.join(f'{k}={struct.unpack("<I",os.pread(fd,4,(0x1260+v)*4))[0]:#x}' for k,v in regs.items()))
os.close(fd)
