"""Run native UEFI helpers only against private Unicorn memory."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
import struct
base=0xe00c0000
n=0
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdFabricAri*/*image section/body.bin')):
 d=p.read_bytes()
 pei=d[:2]==b'VZ'
 sig='558bec837d08025356578bd88bf1' if pei else '48895c240848896c241048897c241841544883ec20498bd9'
 entry=d.index(bytes.fromhex(sig))
 u=Uc(UC_ARCH_X86,UC_MODE_32 if pei else UC_MODE_64)
 u.mem_map(0,0x50000);u.mem_write(0,d);u.mem_map(base,0x8000)
 def mem(u,access,a,size,v,_):
  events.append((access,a-base,size,v))
 u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,mem,begin=base,end=base+0x7fff)
 for i in [*range(16,32),255]:
  events=[];sp=0x40000; stop=0x30000
  if pei:
   u.reg_write(UC_X86_REG_ESP,sp);u.mem_write(sp,struct.pack('<4I',stop,0,0,i))
   u.reg_write(UC_X86_REG_EAX,0xd0);u.reg_write(UC_X86_REG_ECX,1)
  else:
   u.reg_write(UC_X86_REG_RSP,sp);u.mem_write(sp,struct.pack('<6Q',stop,0,0,0,0,i))
   for reg,v in zip([UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8,UC_X86_REG_R9],[0,0,1,0xd0]):u.reg_write(reg,v)
  off=0x10d0 if i==255 else 0x4098
  u.mem_write(base+off,struct.pack('<I',0x12340000+i))
  u.emu_start(entry,stop,count=150)
  assert u.reg_read(UC_X86_REG_EIP if pei else UC_X86_REG_RIP)==stop
  assert u.reg_read(UC_X86_REG_EAX)==0x12340000+i
  assert events==([] if i==255 else [(UC_MEM_WRITE,0x405c,4,i<<16|0x8d1)])+[(UC_MEM_READ,off,4,0)],events
  n+=1
 print(p.parts[2],p.parts[-3],hex(entry),'17 passed')
print(n)
assert n==612
