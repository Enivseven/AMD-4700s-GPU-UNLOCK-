"""Model only the DXE count block with all register IO intercepted."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack
from random import Random
root=Path('extracted/uefi')
for p in root.glob('*4800S*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin'):
 d=p.read_bytes()
 assert d[0x8e40:].startswith(b'GFX has %d CUs Active')
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 def hook(u,a,n,_):
  if n!=5 or d[a-b]!=232:return
  dst=a-b+5+int.from_bytes(d[a-b+1:a-b+5],'little',signed=True)
  key=u.reg_read(UC_X86_REG_R8D)
  buf=u.reg_read(UC_X86_REG_R9)
  if dst==0x3b70:
   assert key==0x30800
   sels.append(int.from_bytes(u.mem_read(buf,4),'little'))
  elif dst==0x3bbc:
   assert key==[0x89bc,0x89c0][len(reads)%2]
   u.mem_write(buf,pack('<I',inputs[len(reads)]))
   reads.append(key)
  else:
   assert dst==0x3c50
   if u.reg_read(UC_X86_REG_RDX)==b+0x8e40:counts.append(key)
  u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 rng=Random(471)
 cases=[[0]*8,[0xffffffff]*8,[0,0x80000,0,0,0,0x80000,0,0]]+[[rng.getrandbits(32) for i in range(8)] for _ in range(100)]
 for j,inputs in enumerate(cases):
  sels=[];reads=[];counts=[]
  u.reg_write(UC_X86_REG_RSP,b+0x40000)
  u.reg_write(UC_X86_REG_R12,b+0x20000)
  u.emu_start(b+0x2774,b+0x2afa,count=1000)
  assert u.reg_read(UC_X86_REG_RIP)==b+0x2afa
  assert sels==[0x40000000,0x40000100,0x40010000,0x40010100,0xe0000000]
  expected=sum(2*(7-(((a|v)>>16)&127).bit_count()) for a,v in zip(inputs[::2],inputs[1::2]))
  assert counts==[expected] and int.from_bytes(u.mem_read(b+0x2101a,2),'little')==expected
  if j<3:print(p.parts[2],j,expected)
 print('passed',len(cases))
import capstone as cs
md=cs.Cs(cs.CS_ARCH_X86,cs.CS_MODE_64)
for p in root.glob('*.dump/**/*AmdCcxVhAriDxe/*image section/body.bin'):
 d=p.read_bytes()
 i=d.find(pack('<I',0x89c0))
 if i<0:continue
 assert d[i-2:i]==b'\x89\x05'
 x=next(md.disasm(d[i-2:i+4],i-2))
 print(p.parts[2],hex(x.address),x.mnemonic,x.op_str,hex(d.index(pack('<I',0x30800))))
