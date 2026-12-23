"""Read-only comparison of local SPI archives against the emulated C0A module."""
from pathlib import Path
from hashlib import sha256
from unicorn import *
from unicorn.x86_const import *
d=next(Path('extracted/uefi').glob('4700s-c0a*.dump/**/*AmdNbioBaseARIPei/*TE image section/body.bin')).read_bytes()
off=0xe300a4
for name,expected in [('board-stock','ad11c68edd03db7347a3f99d0a0b5564ae8919fdc225b82739cd5cf96beba67f'),('read1','4b7f4ab7a8c415c78593e197e97de276fdc48096ffad577b2302b662cda454a3')]:
 image=Path('recovery-dec06',name+'.bin').read_bytes()
 assert sha256(image).hexdigest()==expected
 body=image[off:off+len(d)]
 diff=[hex(off+j) for j,(a,b) in enumerate(zip(d,body)) if a!=b]
 print(name,len(body),sha256(body).hexdigest(),diff)
 assert diff==([] if name=='board-stock' else ['0xe30ad6','0xe30ad7','0xe30ad8'])
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0xe30000,0x10000)
 u.mem_write(off,body)
 for value in (0,1,2,15):
  u.reg_write(UC_X86_REG_EAX,value)
  u.reg_write(UC_X86_REG_ECX,0xffffffff)
  u.reg_write(UC_X86_REG_ESI,0xfa0000c2)
  u.emu_start(0xe30ad2,0xe30ae0,count=10)
  flags=u.reg_read(UC_X86_REG_ESI)
  assert u.reg_read(UC_X86_REG_EIP)==0xe30ae0
  assert flags==0xfa0000c2+(value==0 and name=='board-stock')
  print(value,hex(flags))
