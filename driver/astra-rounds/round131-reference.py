from pathlib import Path
import os,struct,time
p=Path('/sys/class/drm/card0/device')
assert (p/'device').read_text().strip()=='0x13fe' and (p/'vendor').read_text().strip()=='0x1002' and (p/'driver').resolve().name=='amdgpu'
print(os.uname().nodename,os.uname().release,p.resolve().name,flush=True)
regs=dict(ctl=0x4c43,auto=0x4c55,dyn=0x4c4b,req=0x4c4c,static=0x4c6e,change=0x4e77,wgp=0x4e82,pending=0x4c4e,aon=0x4c53,lb=0x4cda,always=0x4c50,max_pg=0x4c54)
fd=os.open('/sys/kernel/debug/dri/0/amdgpu_regs',os.O_RDONLY)
for i in range(3):
 assert (p/'power/runtime_status').read_text().strip()=='active'
 print('reference',i,*[f'{k}={struct.unpack("<I",os.pread(fd,4,4*(0xa000+v)))[0]:#x}' for k,v in regs.items()],flush=True)
 time.sleep(.15)
os.close(fd)
