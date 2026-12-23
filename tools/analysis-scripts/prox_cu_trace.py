"""Offline PROX helper. Intercept every call, no hardware access."""
from pathlib import Path
from struct import pack,unpack
from itertools import combinations
from collections import Counter
from unicorn import *
from unicorn.x86_const import *
root=Path('extracted/uefi')
def ptr(x):return pack('<I',x)
signatures=[ptr(x) for x in (0x3ec28,0x7f7f7f7f,0x30800,0x89c0,0x40010000)]
signatures.extend([bytes.fromhex('f6c1017402fec0d1e94a75'),b'GfxCuDownConfig',b'RLC_GC_FUSESTRAP_DEBE_0'])
for folder in sorted(root.glob('*.dump')):
 counts=Counter()
 for p in folder.glob('**/*image section/body.bin'):
  d=p.read_bytes()
  if d[:2] not in (b'MZ',b'VZ'):continue
  counts['images']+=1
  hits=[i for i,s in enumerate(signatures) if s in d]
  counts.update(hits)
  if 3 in hits or len(hits)>=3 or any(k>=5 for k in hits):print('candidate',folder.name,p.parent.parent.name,hits)
 print(folder.name,dict(counts))
for p in root.glob('*4800S*.dump/**/*AmdNbioGfxPROXPei/*TE image section/body.bin'):
 d=p.read_bytes()
 b=int.from_bytes(d[16:24],'little')+int.from_bytes(d[6:8],'little')-40
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(b&~4095,0x10000)
 u.mem_write(b,d)
 u.mem_map(0x10000,0x20000)
 def hook(u,a,n,_):
  if d[a-b]!=232:return
  dest=a+5+int.from_bytes(d[a-b+1:a-b+5],'little',signed=True)
  addr,out=unpack('<II',u.mem_read(u.reg_read(UC_X86_REG_ESP),8))
  if dest==0x9e33d45:
   assert addr==0x3ec28
   u.mem_write(out,ptr(mask))
  elif dest==0x9e33dcb:writes.append((addr,int.from_bytes(u.mem_read(out,4),'little')))
  else:assert dest==0x9e33ea0
  u.reg_write(UC_X86_REG_EAX,0)
  u.reg_write(UC_X86_REG_EIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 counts=Counter()
 for mask in [0,0xffffffff,0x80808080]+[1<<i for i in range(32)]+[(1<<i)|(1<<j) for i,j in combinations(range(32),2)]:
  writes=[]
  u.reg_write(UC_X86_REG_EAX,0x18000)
  u.reg_write(UC_X86_REG_ESP,0x29000)
  u.mem_write(0x29000,ptr(0x10000))
  u.emu_start(0x9e32a11,0x10000,count=500)
  assert u.reg_read(UC_X86_REG_EIP)==0x10000
  m=mask&0x7f7f7f7f
  expected=[]
  if m.bit_count()<2:
   for j in range(2):
    if not m&(0xffff<<(16*j)):expected.extend([(0x30800,0x40000000+(j<<16)),(0x89c0,0x80000)])
  expected.append((0x30800,0xe0000000))
  assert writes==expected,(hex(mask),writes)
  counts[len(writes)]+=1
 print('emulated',p.parts[2],counts)
