"""Identify which input bits affect BC-250 CBS help text by executing its switch."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack
d=next(Path('extracted/uefi').glob('Robin5*.dump/**/*CbsSetupDxe/*image section/body.bin')).read_bytes()
assert d[0x4eb9:0x4ebb]==bytes.fromhex('8bf0')
for path in Path('extracted/uefi').glob('*.dump/**/*CbsSetupDxe/*image section/body.bin'):
 other=path.read_bytes()
 print(path.parts[2], 'same switch',other[0x4eb1:0x59ac]==d[0x4eb1:0x59ac])
b=0x100000
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(b,0x200000)
u.mem_write(b,d)
def hook(u,a,n,_):
 if a==b+0xcf8:
  addr=u.reg_read(UC_X86_REG_RDX)
  if b<=addr<b+len(d):
   strings.append(bytes(u.mem_read(addr,160)).decode('utf-16le','replace').split(chr(0))[0].strip())
  sp=u.reg_read(UC_X86_REG_RSP)
  u.reg_write(UC_X86_REG_RIP,int.from_bytes(u.mem_read(sp,8),'little'))
  u.reg_write(UC_X86_REG_RSP,sp+8)
u.hook_add(UC_HOOK_CODE,hook,begin=b+0xcf8,end=b+0xcf8)
sp=b+0x180000
u.mem_write(sp+80,pack('<Q',sp+256))
u.mem_write(sp+256,b'\x0f')
for q in range(0x7040,0x7061):
 outputs=[]
 for j in range(-1,64):
  value=0 if j<0 else 1<<j
  strings=[]
  for r,v in [(UC_X86_REG_RSP,sp),(UC_X86_REG_R12,2),(UC_X86_REG_RBP,q),(UC_X86_REG_ESI,value&0xffffffff),(UC_X86_REG_EAX,value>>32)]:
   u.reg_write(r,v)
  u.emu_start(b+0x4ec8,b+0x58d9,count=150)
  assert u.reg_read(UC_X86_REG_RIP)==b+0x58d9
  outputs.append(strings)
 changes=[i for i,x in enumerate(outputs[1:]) if x!=outputs[0]]
 print(hex(q),outputs[0],changes,flush=True)
 if q==0x7046:assert changes==[6] and 'Enable' in outputs[7][-1]
 assert changes==([q-0x7040] if q<0x7060 else [])
