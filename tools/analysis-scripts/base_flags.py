"""Offline evaluation of NBIO flag construction and table argument pushes."""
from pathlib import Path
import struct
from unicorn import *
from unicorn.x86_const import *
fields=[(44,30),(50,28),(42,29),(51,27),(48,25),(55,7),(54,6),(49,31),(43,1)]
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioBaseARIPei/*TE image section/body.bin')):
 d=p.read_bytes()
 a=d.index(bytes.fromhex('0fb6702c'))
 z=d.index(bytes.fromhex('83e1020bf1e8'),a)+5
 i=d.index(bytes.fromhex('ff50045933c984c00f94c1'))
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x10000,0x10000)
 u.mem_write(0x10000,d[:i+64])
 def run(s,t):
  u.emu_start(0x10000+s,0x10000+t,count=100)
  assert u.reg_read(UC_X86_REG_EIP)==0x10000+t
 for n in range(512):
  buf=bytearray(64)
  for k,(off,bit) in enumerate(fields):buf[off]=255*((n>>k)&1)
  u.mem_write(0x18000,bytes(buf))
  u.reg_write(UC_X86_REG_EAX,0x18000)
  run(a,z)
  flags=u.reg_read(UC_X86_REG_ESI)
  assert flags==sum(1<<bit for off,bit in fields if bool(buf[off])!=(off in (43,50)))
  for policy in (0,1,2,15):
   u.reg_write(UC_X86_REG_ESI,flags)
   u.reg_write(UC_X86_REG_EAX,policy)
   u.reg_write(UC_X86_REG_ESP,0x1f000)
   for lo,hi in [(3,20),(25,32),(37,44)]:
    assert d[i+hi]==232
    run(i+lo,i+hi)
    assert struct.unpack('<I',u.mem_read(u.reg_read(UC_X86_REG_ESP)+4,4))[0]==flags+(policy==0)
 print(p.parts[2],512*4*3,'arguments passed')
