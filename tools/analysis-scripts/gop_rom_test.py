"""Offline PCI header-to-status test. Assumes a successful PCI I/O read, null remaining path."""
from pathlib import Path
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_RSP,UC_X86_REG_RBX,UC_X86_REG_RIP,UC_X86_REG_RSI
from struct import pack
rom=next(Path('extracted/atom-embedded').glob('*.rom')).read_bytes()
for name,begin,end,alt,func in [('4700s-c03',0x16b7,0x176b,0xe760,0x7170),('Robin5',0x16e4,0x17df,0xe1a8,0x4fe0)]:
 d=next(Path('extracted/uefi').glob(name+'*.dump/**/*DFD5316F*/body.bin')).read_bytes()
 for mode in ('absent','pci','global'):
  for dev in (0x13fd,0x13fe,0xffff):
   u=Uc(UC_ARCH_X86,UC_MODE_64)
   base=0x100000
   sp=0x130000
   u.mem_map(base,0x50000)
   u.mem_write(base,d)
   u.mem_write(0x110000,rom)
   u.mem_write(sp+0x30,pack('<Q',0x120000))
   u.mem_write(sp+0x40,pack('<HH',0x1002,dev))
   if mode!='absent':u.mem_write(base+alt if mode=='global' else 0x120098,pack('<Q',0x110000))
   u.reg_write(UC_X86_REG_RSP,sp)
   trace=[]
   u.hook_add(UC_HOOK_CODE,lambda u,a,n,_:trace.append(a-base))
   u.emu_start(base+begin,base+end,count=4000)
   assert u.reg_read(UC_X86_REG_RIP)==base+end
   result=u.reg_read(UC_X86_REG_RBX)
   print(name,mode,hex(dev),'matcher',func in trace,'status',hex(result),'extra flag',u.reg_read(UC_X86_REG_RSI)&255)
   accept=name=='Robin5' and mode!='absent' and dev!=0xffff
   assert result==(0 if accept else 0x8000000000000003)
   assert (func in trace)==(mode!='absent')
from unicorn.x86_const import UC_X86_REG_RAX,UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8
assert d[0x380:0x398]==pack('<QQQ',0x15d8,0x1830,0x1dc8)
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(base,0x60000)
u.mem_write(base,d)
u.mem_write(0x110000,rom)
u.mem_write(base+0xe0f8,pack('<Q',0x120000))
u.mem_write(0x120048,pack('<QQ',0x110000,0x120000))
u.reg_write(UC_X86_REG_RSP,0x150008)
def step(u,a,n,_):
 pc=a-base
 if pc==0x4d4e:
  assert u.reg_read(UC_X86_REG_RCX)==0x2ff4
  u.reg_write(UC_X86_REG_RAX,0x130000)
  u.reg_write(UC_X86_REG_RIP,a+n)
 elif pc==0x4daf:
  assert u.reg_read(UC_X86_REG_R8)==0x44 and u.reg_read(UC_X86_REG_RDX)==0
  u.mem_write(u.reg_read(UC_X86_REG_RCX),bytes(0x44))
  u.reg_write(UC_X86_REG_RIP,a+n)
 elif pc==0x7aa4:
  params=u.mem_read(u.reg_read(UC_X86_REG_RCX),8)
  print('command',u.reg_read(UC_X86_REG_RDX),'params',params.hex())
  assert u.reg_read(UC_X86_REG_RDX)==0
step_hook=u.hook_add(UC_HOOK_CODE,step)
u.emu_start(base+0x4d28,base+0xb572,count=500)
assert u.reg_read(UC_X86_REG_RIP)==base+0xb572
entry=u.reg_read(UC_X86_REG_R8)+2*u.reg_read(UC_X86_REG_RAX)
offset=int.from_bytes(u.mem_read(entry,2),'little')
print('master slot',hex(entry-0x110000),'table',hex(offset))
assert offset==0xa52a
