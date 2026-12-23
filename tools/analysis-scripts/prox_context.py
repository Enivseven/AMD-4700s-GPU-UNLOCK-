"""Execute DXE context lookup using synthetic EFI tables. Only logging stubbed."""
from pathlib import Path
from struct import pack,unpack_from
from uuid import UUID
from unicorn import *
from unicorn.x86_const import *
root=Path('extracted/uefi')
for p in sorted(root.glob('*4800S*.dump/**/*AmdNbioSmuV10Dxe*/*image section/body.bin')):
 d=p.read_bytes()
 def ref(i):return i+4+unpack_from('<i',d,i)[0]
 assert d[0x12c8]==232
 cfg=ref(0x12c9)
 assert d[cfg:cfg+3]==bytes.fromhex('488b0d')
 glob=ref(cfg+3)
 guid=UUID('03eb1d90-ce14-40d8-a6ba-103a8d7bd32d').bytes_le
 assert d[ref(0x12e1):][:16]==guid
 b=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 def q(v):return pack('<Q',v)
 sys=b+0x10000
 hob=b+0x11000
 out=b+0x12000
 u.mem_write(b+glob,q(sys))
 u.mem_write(sys+0x100,UUID('7739f24c-93d7-11d4-9a3a-0090273fc14d').bytes_le+q(hob))
 assert d[0x1359]==232
 u.mem_write(b+ref(0x135a),b'\xc3')
 for case in ('no-table','no-hob','no-flag','wrong-instance','ok','second'):
  u.mem_write(sys+0x68,q(int(case!='no-table'))+q(sys+0x100))
  def rec(flag,instance):return pack('<IHHH3xB18x',flag,0,32,32,instance)
  u.mem_write(hob,pack('<HHI',4,88,0)+(bytes(16) if case=='no-hob' else guid)+rec(0 if case=='no-flag' else 0x22000000,int(case=='wrong-instance'))+bytes(32)+pack('<Q',65535))
  if case=='second':u.mem_write(hob+24,rec(0x2000000,1)+rec(0x22000000,0))
  u.mem_write(out,q(0))
  u.reg_write(UC_X86_REG_RCX,0)
  u.reg_write(UC_X86_REG_RDX,out)
  u.reg_write(UC_X86_REG_RSP,b+0x40008)
  u.mem_write(b+0x40008,q(b+0x30000))
  u.emu_start(b+0x12a4,b+0x30000,count=500)
  assert u.reg_read(UC_X86_REG_RIP)==b+0x30000
  status=u.reg_read(UC_X86_REG_RAX)
  result=int.from_bytes(u.mem_read(out,8),'little')
  print(p.parts[2],p.parent.parent.name,case,hex(status),hex(result))
  assert (status==0)==(case in ('ok','second'))
  assert result=={'ok':hob+24,'second':hob+56}.get(case,0)
