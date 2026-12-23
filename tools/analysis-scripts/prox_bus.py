"""Model only the DXE count block with all register IO intercepted."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack
from random import Random
root=Path('extracted/uefi')
for p in root.glob('*4800S*.dump/**/*AmdNbioSmuV10Dxe*/*image section/body.bin'):
 d=p.read_bytes()
 kps="KPS" in str(p)
 standard=not kps and "ProxB0" not in str(p)
 start,end,write,read,log,msg,reg,field,w,n=(0x289e,0x2aa8,0x3b90,0x3bdc,0x3c70,0x9210,UC_X86_REG_RSI,0x17d2,6,2) if kps else (0x2854,0x2bd2,0x4060,0x3fd4,0x40b0,0x9440,UC_X86_REG_RDI,0x101a,7,4)
 if standard:start,end,write,read,log,msg,reg,field,w,n=0x2774,0x2afa,0x3b70,0x3bbc,0x3c50,0x8e40,UC_X86_REG_R12,0x101a,7,4
 assert d[msg:].startswith(b'GFX has %d CUs Active')
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 u.mem_map(0xe0000000,4096)
 def bus(u,access,a,size,value,_):
  assert size==4
  if access==UC_MEM_WRITE:
   assert a==0xe00000b8 and value==[0x89bc,0x89c0][len(reads)%2]
   reads.append(value)
  else:
   assert a==0xe00000bc
   u.mem_write(a,pack('<I',inputs[len(reads)-1]))
 u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,bus,begin=0xe0000000,end=0xe0000fff)
 def hook(u,a,n,_):
  if not start<=a-b<end:return
  if n!=5 or d[a-b]!=232:return
  dst=a-b+5+int.from_bytes(d[a-b+1:a-b+5],'little',signed=True)
  key=u.reg_read(UC_X86_REG_R8D)
  buf=u.reg_read(UC_X86_REG_R9)
  if dst==write:
   assert key==0x30800
   sels.append(int.from_bytes(u.mem_read(buf,4),'little'))
  elif dst==read:return
  else:
   assert dst==log
   if u.reg_read(UC_X86_REG_RDX)==b+msg:counts.append(key)
  u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 rng=Random(471)
 cases=[[0]*8,[0xffffffff]*8,[0,0x80000,0,0,0,0x80000,0,0]]+[[rng.getrandbits(32) for i in range(8)] for _ in range(100)]
 cases.extend([[0xffffffff]+[0]*7,[0,0xffffffff]+[0]*6,[0xffffffff,0]*4])
 for j,inputs in enumerate(cases):
  sels=[];reads=[];counts=[]
  u.reg_write(UC_X86_REG_RSP,b+0x40000)
  u.reg_write(reg,b+0x20000)
  u.reg_write(UC_X86_REG_RBP if standard else UC_X86_REG_R12,b+0x18000)
  u.emu_start(b+start,b+end,count=5000)
  assert len(reads)==2*n
  assert u.reg_read(UC_X86_REG_RIP)==b+end
  assert sels==[0x40000000,0x40000100,0x40010000,0x40010100][:n]+[0xe0000000]
  expected=sum(2*(w-(((a|v)>>16)&((1<<w)-1)).bit_count()) for a,v in zip(inputs[:2*n:2],inputs[1::2]))
  assert counts==[expected] and int.from_bytes(u.mem_read(b+0x20000+field,2),'little')==expected
  if j<3 or j>=103:print(p.parts[2],p.parent.parent.name,j,expected)
 print('passed',len(cases))
