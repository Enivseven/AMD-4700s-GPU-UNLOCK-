"""Offline selector only. Stop before dispatch. No privileged instructions executed."""
from pathlib import Path
import struct
from unicorn import *
from unicorn.x86_const import *
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdCcxVhAriDxe/*image section/body.bin')):
 d=p.read_bytes()
 def get(fmt,i):return struct.unpack_from('<'+fmt,d,i)
 sig=bytes.fromhex('b901000000751283f90374204883c00c')
 i=d.index(sig)-7
 table=i+7+get('i',i+3)[0]
 mode=i+get('i',i-5)[0]
 assert d[i-7:i-5]==b'\x80\x3d' and d[i-1]==3
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x30000)
 u.mem_write(b,d)
 for v in range(8):
  u.mem_write(b+mode,bytes([v]))
  u.emu_start(b+i-7,b+i+0x41,count=50)
  assert u.reg_read(UC_X86_REG_RIP)==b+i+0x41
  l=u.reg_read(UC_X86_REG_RCX)
  assert l==get('Q',table+(16 if v==3 else 4))[0]
  if v==3:
   assert get('Q',l)[0]==0
   print(p.parts[2],'empty',hex(l),'literal pointers',d.count(struct.pack('<Q',l)))
  else:normal=l
 indices=[]
 while get('Q',normal)[0]:
  q=get('Q',get('Q',normal)[0]+4)[0]
  normal+=8
  while get('H',q)[0]!=65535:
   op=get('H',q)[0]
   off={3:0,4:6,5:4}[op]
   index,data,mask=get('IQQ',q+2+off)
   assert mask
   indices.append(index)
   q+=22+off
 assert len(indices)==40
 print('MSR',len(set(indices)),*[hex(x) for x in sorted(set(indices))])
