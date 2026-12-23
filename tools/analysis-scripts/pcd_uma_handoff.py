"""Offline C0A PEI Get8/Set64 and DXE Get64 through native PCD services."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
from uuid import UUID
root=next(Path('extracted/uefi').glob('4700s-c0a*.dump'))
def body(s):return next(root.glob('**/*'+s+'/body.bin')).read_bytes()
db=body('PcdPeim/0 Raw section')
dx=body('PcdDxe/2 PE32 image section')
guid=UUID('11b34006-d85b-4d0a-a290-d5a571310ef7').bytes_le
assert dx[0x25f0:0x2600]==guid and guid in body('AmdNbioGfxARIDxe/1 PE32 image section')
assert unpack_from('<Q',dx,0x2690+32)[0]==0x4b0
folder=Path('disassembly/pcd-peim-c0a')
gfx=next(Path('disassembly').glob('4700s-c0a*/AmdNbioGfxARIPei-*.0.bin')).read_bytes()
start=gfx.index(bytes.fromhex('837f0802'))
def check(policy,lo,mib,source=gfx,edited=False):
 keep=policy or edited
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x9e20000,0x50000)
 u.mem_map(0x10000,0x50000)
 u.mem_write(0x9e2a468,source[start:start+0x120])
 u.mem_write(0x9e6a9c0,(folder/'.text.bin').read_bytes())
 u.mem_write(0x9e6bba0,(folder/'.data.bin').read_bytes())
 u.mem_write(0x20018,db)
 u.mem_write(0x20018+0x58e,bytes([policy]))
 u.reg_write(UC_X86_REG_ESP,0x40000)
 u.reg_write(UC_X86_REG_EDI,0x50008)
 u.mem_write(0x50000,pack('<QQI',lo,mib<<20,2))
 u.mem_write(0x40028,pack('<I',0x50100))
 status=[]
 def hook(u,a,n,_):
  if a in (0x9e2a4ad,0x9e2a56e,0x9e2a4a5):
   u.reg_write(UC_X86_REG_EAX,0x9e6bc10)
   u.reg_write(UC_X86_REG_EIP,a+n)
  if a==0x9e6ba15:
   sp=u.reg_read(UC_X86_REG_ESP)
   ret,arg=unpack_from('<II',u.mem_read(sp,8))
   u.reg_write(UC_X86_REG_EAX,{0x9e6bbb0:0x20000,0x9e6bba0:0x30000}[arg])
   u.reg_write(UC_X86_REG_ESP,sp+4)
   u.reg_write(UC_X86_REG_EIP,ret)
  if a==0x9e2a57d:status.append(u.reg_read(UC_X86_REG_EAX))
 u.hook_add(UC_HOOK_CODE,hook)
 u.emu_start(0x9e2a468,0x9e2a580,count=2000)
 assert u.reg_read(UC_X86_REG_EIP)==0x9e2a580
 d=bytes(u.mem_read(0x20018,0x5bf))
 v=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 v.mem_map(b,0x50000)
 v.mem_write(b,dx)
 v.mem_write(b+0x10000,d)
 v.mem_write(b+0x28a0,pack('<Q',b+0x10000))
 v.mem_write(b+0x2870,pack('<I',239))
 v.mem_write(b+0x2858,pack('<Q',b+0x20000))
 v.mem_write(b+0x20018,pack('<QQ',b+0x20100,b+0x20100))
 v.mem_write(b+0x20100,bytes.fromhex('31c0c3'))
 v.reg_write(UC_X86_REG_RSP,b+0x30008)
 v.mem_write(b+0x30008,pack('<Q',b+0x40000))
 v.reg_write(UC_X86_REG_RCX,76)
 v.emu_start(b+0x4b0,b+0x40000,count=300)
 assert v.reg_read(UC_X86_REG_RIP)==b+0x40000
 value=v.reg_read(UC_X86_REG_RAX)
 size=unpack_from('<Q',u.mem_read(0x50008,8))[0]
 print(policy,hex(lo),mib,size>>20,status,hex(value))
 assert size==((2032 if mib==2048 else mib)<<20 if keep else 0)
 assert status==([0] if keep else [])
 assert value==unpack_from('<Q',d,0x4e8)[0]==(lo+size-2048 if keep else 0)
for mode in (0,1,2,3):
 for lo,mib in [(0xd0000000,256),(0x460000000,256),(0x450000000,512),(0x400000000,2048)]:check(mode,lo,mib)

for name in ('board-stock.bin','read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM'):
 raw=(Path('recovery-dec06')/name).read_bytes()[0xe2a238:0xe2a238+6720]
 pos=raw.index(bytes.fromhex('837f0802'))
 code=raw[pos:pos+0x120]
 original=gfx[start:start+0x120]
 diff=[i for i in range(len(original)) if original[i]!=code[i]]
 assert diff==([] if name=="board-stock.bin" else [82])
 print(name,pos,diff,flush=True)
 for mode in (0,1):
  for lo,mib in [(0x460000000,256),(0x51000000,512)]:
   check(mode,lo,mib,bytes(start)+code,name!='board-stock.bin')
