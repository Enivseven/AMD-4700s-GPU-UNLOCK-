"""Simulate PCIe policy through actual RMW, mock only read/write and Get8 result."""
from pathlib import Path
from struct import unpack,pack
from unicorn import *
from unicorn.x86_const import *
paths=sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioPcieARIPei/*TE image section/body.bin'))
assert len(paths)==18
for path in paths:
 d=path.read_bytes()
 i=d.index(bytes.fromhex('ff500483c41484c0742e6a046afb689c341210'))
 f=i+27+unpack('<i',d[i+23:i+27])[0]
 assert d[f+17]==d[f+49]==232,(path,f)
 b=0x10000
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 def hook(u,a,n,_):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a==b+f+17:
   space,index,ptr=unpack('<III',u.mem_read(sp,12))
   assert space==4
   u.mem_write(ptr,pack('<I',old))
  elif a==b+f+49:
   space,index=unpack('<II',u.mem_read(sp,8))
   assert space==4
   writes.append((index,unpack('<I',u.mem_read(u.reg_read(UC_X86_REG_EAX),4))[0]))
  else:return
  u.reg_write(UC_X86_REG_EIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 for mode in [0,1]:
  for old in [0,0xffffffff]+[1<<x for x in range(32)]:
   writes=[]
   u.reg_write(UC_X86_REG_ESP,0x50000)
   u.reg_write(UC_X86_REG_EAX,mode)
   u.emu_start(b+i+3,b+i+56,count=200)
   assert u.reg_read(UC_X86_REG_EIP)==b+i+56
   assert writes==([(0x1012349c,old|4),(0x101234d0,old|0x20000)] if mode else [])
 print(path.parts[2],hex(f),'68 cases passed')
