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
 if not kps and "ProxB0" not in str(p):continue
 start,end,write,read,log,msg,reg,field,w,n=(0x289e,0x2aa8,0x3b90,0x3bdc,0x3c70,0x9210,UC_X86_REG_RSI,0x17d2,6,2) if kps else (0x2854,0x2bd2,0x4060,0x3fd4,0x40b0,0x9440,UC_X86_REG_RDI,0x101a,7,4)
 assert d[msg:].startswith(b'GFX has %d CUs Active')
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 def hook(u,a,n,_):
  if n!=5 or d[a-b]!=232:return
  dst=a-b+5+int.from_bytes(d[a-b+1:a-b+5],'little',signed=True)
  key=u.reg_read(UC_X86_REG_R8D)
  buf=u.reg_read(UC_X86_REG_R9)
  if dst==write:
   assert key==0x30800
   sels.append(int.from_bytes(u.mem_read(buf,4),'little'))
  elif dst==read:
   assert key==[0x89bc,0x89c0][len(reads)%2]
   u.mem_write(buf,pack('<I',inputs[len(reads)]))
   reads.append(key)
  else:
   assert dst==log
   if u.reg_read(UC_X86_REG_RDX)==b+msg:counts.append(key)
  u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 rng=Random(471)
 cases=[[0]*8,[0xffffffff]*8,[0,0x80000,0,0,0,0x80000,0,0]]+[[rng.getrandbits(32) for i in range(8)] for _ in range(100)]
 for j,inputs in enumerate(cases):
  sels=[];reads=[];counts=[]
  u.reg_write(UC_X86_REG_RSP,b+0x40000)
  u.reg_write(reg,b+0x20000)
  u.emu_start(b+start,b+end,count=1000)
  assert u.reg_read(UC_X86_REG_RIP)==b+end
  assert sels==[0x40000000,0x40000100,0x40010000,0x40010100][:n]+[0xe0000000]
  expected=sum(2*(w-(((a|v)>>16)&((1<<w)-1)).bit_count()) for a,v in zip(inputs[:2*n:2],inputs[1::2]))
  assert counts==[expected] and int.from_bytes(u.mem_read(b+0x20000+field,2),'little')==expected
  if j<3:print(p.parent.parent.name,j,expected)
 print('passed',len(cases))
for p in sorted(root.glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 if '4800S' in str(p):continue
 d=p.read_bytes()
 terms=[b'GfxNumCUs',b'GFX has',*[pack('<I',v) for v in (0x89bc,0x89c0,0x101a,0x17d2)]]
 print(p.parts[2],[d.count(t) for t in terms])
 for i in range(len(d)):
  if d.startswith(terms[-1],i):
   assert d[i-1]==232
   print('call displacement',hex(i-1),hex(i+4+0x17d2))
