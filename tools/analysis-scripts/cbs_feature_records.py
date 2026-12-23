"""Follow Robin5 CBS feature questions to the INV serializer and GFX PEI callback."""
from p5_setup_pcd import *
import struct
r=next(root.glob('Robin5*.dump'))
cbs=next(r.glob('**/*CbsSetupDxe/*image section/body.bin')).read_bytes()
mapping=[]
for q in range(0x7040,0x7061):
 sig=pack('<HH',q,0x5000)
 i=cbs.index(sig)
 assert cbs.count(sig)==1 and cbs[i-6:i-4]==b'\x05\x91'
 offset=unpack_from('<H',cbs,i+4)[0]
 assert fallback[offset]==15
 key=0x132c+len(mapping)
 mapping.append((q,offset,key))
 print(hex(q),hex(offset),hex(key))
 for val in (0,1,15):
  data=bytearray(fallback)
  data[offset]=val
  assert execute(data)[1]==auto
for path in r.glob('**/*TE image section/body.bin'):
 code=path.read_bytes()
 sig=b'\xba'+pack('<I',mapping[0][2])+bytes.fromhex('8b45f8668910')
 if sig not in code:continue
 start=code.index(sig)
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x10000,0x60000)
 u.mem_write(0x10000,code)
 u.reg_write(UC_X86_REG_EBP,0x40000)
 for val in (0,1,15):
  data=bytearray(fallback)
  for j,(_,off,key) in enumerate(mapping):data[off]=(j+val)&255
  u.mem_write(0x50000,bytes(data))
  u.mem_write(0x3fff8,pack('<II',0x60000,0x50000))
  end=0x10000+start+50*len(mapping)
  u.emu_start(0x10000+start,end,count=1000)
  assert u.reg_read(UC_X86_REG_EIP)==end
  for j,(_,off,key) in enumerate(mapping):
   assert bytes(u.mem_read(0x60000+j*4,4))==pack('<HBB',key,0,data[off]),(j,off,key)
 print(path.parents[1].name,'verified')
