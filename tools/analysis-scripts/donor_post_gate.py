"""Offline branch replay of archived driver POST decision before ordinary checks."""
from pathlib import Path
import subprocess,struct,itertools
from unicorn import *
from unicorn.x86_const import *
ko,=Path('logs/ssd-evidence').glob('*.ko')
def obj(*args):return subprocess.check_output(['objdump',*args,str(ko)],text=True)
s=next(l.split() for l in obj('-h').splitlines() if l.split()[1:2]==['.text'])
off=int(s[5],16)-int(s[3],16)
sym=subprocess.check_output(['readelf','-sW',str(ko)],text=True)
assert int(next(l.split()[1] for l in sym.splitlines() if l.endswith(' ipd_13fd_no_vbios')),16)==0x1a7+5
asm=''.join(obj('-dr',f'--start-address={a}',f'--stop-address={b}') for a,b in [(0x2e840,0x2e8ad),(0x323e0,0x324f4),(0x3fbb0,0x3fbd7)])
assert '.bss+0x1a7' in asm and 'amdgpu_discovery-0x5' in asm
Path('disassembly/donor-post-gate.asm').write_text(asm)
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(0x20000,0x20000);u.mem_map(0x50000,0x80000)
u.mem_write(0x2e840,ko.read_bytes()[off+0x2e840:off+0x3fbd7])
for site,target in [(0x2e847,0x50000),(0x2e853,0x50004)]:u.mem_write(site,struct.pack('<i',target-site-5))
def hook(u,pc,size,user):
 if pc==0x2e840:u.reg_write(UC_X86_REG_RIP,pc+5)
 if pc==0x2e8a8:
  sp=u.reg_read(UC_X86_REG_RSP)
  assert int.from_bytes(u.mem_read(sp,8),'little')==0x32406
  u.reg_write(UC_X86_REG_RSP,sp+8);u.reg_write(UC_X86_REG_RIP,0x32406)
 if pc in (0x2e85a,0x32478):u.emu_stop()
u.hook_add(UC_HOOK_CODE,hook)
u.mem_write(0x60008,struct.pack('<Q',0x51000))
for flag,mode,vendor,device in itertools.product([0,1],[1,2],[0x1002,0xffff],[0x13fd,0x13fe]):
 u.mem_write(0x50000,struct.pack('<II',flag,mode))
 u.mem_write(0x5103c,struct.pack('<HH',vendor,device))
 u.reg_write(UC_X86_REG_RDI,0x60000);u.reg_write(UC_X86_REG_RSP,0xc0000)
 u.emu_start(0x323e9,0x324f4,count=50)
 skip=(flag,mode,vendor,device)==(1,2,0x1002,0x13fd)
 assert u.reg_read(UC_X86_REG_RIP)==(0x32478 if skip else 0x2e85a)
 if skip:assert u.reg_read(UC_X86_REG_EAX)==0
 print(flag,mode,hex(vendor),hex(device),'skip' if skip else 'ordinary flags pending')
for x in (0,1,511,512,513,0xffffffff):
 u.reg_write(UC_X86_REG_EAX,x)
 u.emu_start(0x3fbc9,0x3fbd2,count=5)
 result=u.reg_read(UC_X86_REG_EAX)
 assert result==1-(x>>9&1)
 print('isolated scratch7',hex(x),'need post',result)
