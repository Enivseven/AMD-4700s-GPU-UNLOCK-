"""Offline Robin5 GFX setup callback, observing PCD setter requests only."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack,unpack_from
root=Path('extracted/uefi')
d=next(root.glob('Robin5*.dump/**/*AmdNbioGfxARIPei/*image section/body.bin')).read_bytes()
base=0x9e3cdcc
assert d[0x9e51123-base:0x9e51123-base+7]==bytes.fromhex('0fb6865d020000')
def execute(data=None):
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x9e30000,0x30000)
 u.mem_write(base,d)
 u.mem_map(0x10000,0x40000)
 u.reg_write(UC_X86_REG_EBP,0x30000)
 u.reg_write(UC_X86_REG_ESP,0x2f000)
 buf=0x30000-0x8c0
 if data is not None:u.mem_write(buf,bytes(data))
 writes=[]
 def hook(u,a,n,_):
  if a in (0x9e3d5c2,0x9e3d5d9,0x9e3d5f1,0x9e3d608):
   u.reg_write(UC_X86_REG_EAX,0x20000)
   u.reg_write(UC_X86_REG_EIP,a+n)
  elif 0x9e3d5c2<a<0x9e3d61f and bytes(u.mem_read(a,2))==b'\xff\x50':
   key,val=unpack_from('<II',u.mem_read(u.reg_read(UC_X86_REG_ESP),8))
   writes.append((key,val,u.mem_read(a+2,1)[0]))
   u.reg_write(UC_X86_REG_EAX,0)
   u.reg_write(UC_X86_REG_EIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 u.emu_start(0x9e3e923 if data is None else 0x9e3e932,0x9e3e93d,count=40000)
 assert u.reg_read(UC_X86_REG_EIP)==0x9e3e93d
 return bytes(u.mem_read(buf,0x8b5)),writes
fallback,auto=execute()
assert fallback[0x25d]==15
if __name__=="__main__":
 print('fallback',fallback[0x25c:0x263].hex(),len(auto))
 for p in root.glob('*dump/**/* AmdSetup/body.bin'):
  data=p.read_bytes()
  if len(data)==len(fallback):
   print(p.parts[2],data[0x25c:0x263].hex())
 for mode in (0,2,15):
  data=bytearray(fallback)
  data[0x25d]=mode
  _,reference=execute(data)
  assert [x for x in reference if x[0]==0x82]==([] if mode==15 else [(130,mode,60)])
  assert [x for x in reference if x[0]!=130]==auto
  for offset,size in [(0x25e,1),(0x25f,4),(0x280,1),(0x281,2)]:
   test=data.copy()
   for i in range(size):test[offset+i]^=255
   _,result=execute(test)
   print(mode,hex(offset),len(result),[x for x in result if x[0]==130])
   assert reference==result
 for name in ['4700s-c03','4700s-c06','4700s-c07','4700s-c08','4700s-c09','4700s-c0a','Robin5']:
  count=0
  for p in (next(root.glob(name+'*.dump'))).glob('**/*image section/body.bin'):
   count+=p.read_bytes().count(bytes.fromhex('0fb6865d0200003ac374'))
  print(name,'specific setup getter pattern',count)
