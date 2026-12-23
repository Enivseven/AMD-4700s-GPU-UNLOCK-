"""Stop at first diagnostic service call or early return, model CPUID only."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack
deps=set()
for p in sorted(Path('extracted/uefi').glob('*4800S*.dump/**/*AmdNbioSmuV10Dxe*/*image section/body.bin')):
 d=p.read_bytes()
 deps.add(next(p.parent.parent.glob('*dependency section/body.bin')).read_bytes())
 assert d[0x2c0]==232
 entry=0x2c5+int.from_bytes(d[0x2c1:0x2c5],'little',signed=True)
 b=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 def hook(u,a,n,_):
  if d[a-b:a-b+2]==b'\x0f\xa2':
   assert u.reg_read(UC_X86_REG_EAX)==0x80000001
   u.reg_write(UC_X86_REG_EAX,cpu)
   u.reg_write(UC_X86_REG_RIP,a+2)
  if n==5 and d[a-b]==232:
   dest=a-b+5+int.from_bytes(d[a-b+1:a-b+5],'little',signed=True)
   if dest in (0x4168,0x3d08,0x3d28):
    reached.append(cpu)
    u.emu_stop()
   else:assert dest in (0x5ad0,0x5620)
 u.hook_add(UC_HOOK_CODE,hook)
 reached=[]
 for cpu in [0x880f00,0x880f01,0x880f80,0x880f81,0x880f82,0]:
  u.reg_write(UC_X86_REG_RSP,b+0x40008)
  u.mem_write(b+0x40008,pack('<Q',b+0x30000))
  u.emu_start(b+entry,b+0x30000,count=200)
  assert cpu in reached or u.reg_read(UC_X86_REG_RIP)==b+0x30000
 print(p.parts[2],p.parent.parent.name,hex(entry),[hex(x) for x in reached])
assert len(deps)==1
