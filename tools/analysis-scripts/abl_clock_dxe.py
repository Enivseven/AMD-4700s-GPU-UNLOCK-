"""Offline SMU DXE OPN clock override and eight-mode log replay."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack,unpack_from
n=absent=0
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 d=p.read_bytes()
 if b'GfxClkFreq override from ABL OPN' not in d:
  assert b'\x66\x39\x48\x46' not in d
  print("absent",p.parts[2]);absent+=1
  continue
 assert d[0x18b1:0x18b5]==bytes.fromhex('66394846')
 u=Uc(UC_ARCH_X86,UC_MODE_64);u.mem_map(0,0x60000);u.mem_write(0,d)
 sp=0x50000;table=0x30000;row=0x40000
 u.reg_write(UC_X86_REG_RSP,sp);u.reg_write(UC_X86_REG_R12,1)
 u.mem_write(sp+0x50,pack('<Q',table))
 def hook(u,a,size,_):
  if a==0x18f3 or a==0x1b39:
   if a==0x1b39:out.append((u.reg_read(UC_X86_REG_R8D),u.reg_read(UC_X86_REG_R9D)))
   u.reg_write(UC_X86_REG_RIP,a+size)
 u.hook_add(UC_HOOK_CODE,hook)
 for status,ptr,limit in [(0,row,1800),(0,row,2000),(0,row,65535),(0,row,0),(0,0,1800),(1<<63,row,2000)]:
  buf=bytearray([0xcc]*1024)
  for i in range(8):buf[68+100*i:72+100*i]=pack('<I',700+i)
  u.mem_write(table,bytes(buf));u.mem_write(row+70,pack('<H',limit));u.mem_write(sp+0x98,pack('<Q',ptr))
  u.reg_write(UC_X86_REG_RAX,status)
  u.emu_start(0x189a,0x18f8,count=50)
  assert u.reg_read(UC_X86_REG_RIP)==0x18f8
  if ptr and not status and limit!=65535:
   for i in range(3):buf[68+100*i:72+100*i]=pack('<I',limit)
  assert u.mem_read(table,len(buf))==buf
  out=[]
  u.emu_start(0x1b0e,0x1b4c,count=150)
  assert out==[(i,unpack_from('<I',buf,68+100*i)[0]) for i in range(8)]
  print(p.parts[2],hex(status),hex(ptr),limit,[x[1] for x in out])
  n+=1
print(n,absent)
assert n==36 and absent==14
