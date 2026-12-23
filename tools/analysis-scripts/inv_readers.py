"""Find literal NVTB readers and direct query keys. Replay 4700S cache misses."""
from pathlib import Path
import struct
from unicorn import *
from unicorn.x86_const import *
def rel(d,i):return i+5+struct.unpack_from('<i',d,i+1)[0]
for r in sorted(Path('extracted/uefi').glob('*.dump')):
 if '4800S' in r.name:continue
 hits=[]
 for p in r.glob('**/*image section/body.bin'):
  d=p.read_bytes()
  if d[:2] not in [b'MZ',b'VZ'] or b'NVTB' not in d:continue
  name=p.parents[1].name.split()[-1]
  assert d.count(b'NVTB')==1
  j=d.index(b'NVTB')
  calls=[i for i in range(len(d)-5) if d[i] in (232,233) and j-64<rel(d,i)<j and d[rel(d,i):rel(d,i)+3] in (bytes.fromhex("558bec"),bytes.fromhex("488bc4"))]
  assert len(calls)==2,(name,calls)
  start=rel(d,calls[0])
  assert rel(d,calls[1])==start
  x64=d[:2]==b'MZ'
  keys=[]
  for i in calls:
   k=d.rfind(b'\xb9' if x64 else b'\x68',i-20,i)
   keys.append(struct.unpack_from('<I',d,k+1)[0])
  assert keys==([4096,4097] if x64 else [4351,4356])
  lookup=d.index(b'\xe8',j+4,j+30)
  magic=d.index(b'$INV',j)
  print(r.name,name,hex(start),list(map(hex,keys)),hex(lookup),hex(magic),end=' ')
  if r.name.startswith('4700s'):
   u=Uc(UC_ARCH_X86,UC_MODE_64 if x64 else UC_MODE_32)
   u.mem_map(0x100000,0x100000)
   u.mem_write(0x100000,d)
   def skip(u,a,n,_):
    u.reg_write(UC_X86_REG_EAX,1)
    u.reg_write(UC_X86_REG_RIP if x64 else UC_X86_REG_EIP,a+n)
   u.hook_add(UC_HOOK_CODE,skip,begin=0x100000+lookup,end=0x100000+lookup)
   for key in keys+[0x1332]:
    u.mem_write(0x1a0000,b'unchanged')
    u.mem_write(0x180008,struct.pack('<II',0x190000,0 if x64 else key))
    u.reg_write(UC_X86_REG_RSP if x64 else UC_X86_REG_ESP,0x180008)
    u.reg_write(UC_X86_REG_ECX,key)
    u.reg_write(UC_X86_REG_EDX if x64 else UC_X86_REG_EDI,0x1a0000)
    u.emu_start(0x100000+start,0x190000,count=100)
    assert u.reg_read(UC_X86_REG_RIP if x64 else UC_X86_REG_EIP)==0x190000
    assert u.reg_read(UC_X86_REG_EAX)==1 and u.mem_read(0x1a0000,9)==b'unchanged'
   print('cache miss returns 1')
  else:print()
  hits.append(name)
 assert sorted(hits)==['AmdCcxVhAriDxe','AmdFabricAriPei'],hits
