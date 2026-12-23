"""Replay vendor PcdDxe lookup in isolation on extracted PEI/DXE databases."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
def word(d,p):return unpack_from('<I',d,p)[0]
for name in ['4700s-c03','4700s-c06','4700s-c07','4700s-c08','4700s-c09','4700s-c0a','Robin5']:
 root=next(Path('extracted/uefi').glob(name+'*.dump'))
 def file(s):return next(root.glob('**/*'+s+'/body.bin')).read_bytes()
 pe=file('PcdDxe/2 PE32 image section')
 assert pe[0xd13:0xd17]==bytes.fromhex('448b4024')
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x60000)
 u.mem_write(b,pe)
 count=0
 for j,mod in enumerate(['PcdPeim','PcdDxe']):
  d=file(mod+'/0 Raw section')
  a=b+0x10000*(j+1)
  u.mem_write(a,d)
  u.mem_write(b+0x28a0+j*8,pack('<Q',a))
  n=unpack_from('<H',d,64)[0]
  if not j:u.mem_write(b+0x2870,pack('<I',n))
  tokens=([0xe4,0x82,0xe6] if not j else [0x152,0x106]) if name=='Robin5' else ([74,75,76] if not j else [count+49,count+50])
  for t in tokens:
   u.reg_write(UC_X86_REG_RCX,1-j)
   u.reg_write(UC_X86_REG_RDX,t)
   u.reg_write(UC_X86_REG_RSP,b+0x50008)
   u.mem_write(b+0x50008,pack('<Q',b+0x40000))
   u.emu_start(b+0xcf0,b+0x40000,count=100)
   assert u.reg_read(UC_X86_REG_RIP)==b+0x40000
   x=u.reg_read(UC_X86_REG_EAX)
   assert x==word(d,word(d,36)+4*(t-count-1))
   w=(x>>24)&15
   assert w==([2,1,8] if not j else [4,4])[tokens.index(t)]
   p=x&0xfffff
   assert p+w<=word(d,20)+word(d,32)
   print(name,mod,hex(t),hex(x),w,hex(int.from_bytes(u.mem_read(a+p,w),'little')))
  count+=n
