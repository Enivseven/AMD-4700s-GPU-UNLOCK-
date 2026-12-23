"""Replay archived Base and PCIe policy uses with the same C0A PCD database."""
from pathlib import Path
from struct import pack,unpack
from unicorn import *
from unicorn.x86_const import *
folder=Path('disassembly/pcd-peim-c0a')
db=next(Path('extracted/uefi').glob('4700s-c0a*.dump/**/*PcdPeim/0 Raw section/body.bin')).read_bytes()
for name in ['board-stock.bin','read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
 raw=Path('recovery-dec06',name).read_bytes()
 for policy in [0,1]:
  for seed in [0,1,0x80]:
   u=Uc(UC_ARCH_X86,UC_MODE_32)
   u.mem_map(0x9e60000,0x10000)
   u.mem_map(0x10000,0x60000)
   u.mem_write(0x9e6a9c0,(folder/'.text.bin').read_bytes())
   u.mem_write(0x9e6bba0,(folder/'.data.bin').read_bytes())
   u.mem_write(0x20018,db)
   u.mem_write(0x20018+0x58e,bytes([policy]))
   flags=[]; requests=[]; returned=[]
   def hook(u,a,n,_):
    sp=u.reg_read(UC_X86_REG_ESP)
    if a==0x9e6ba15:
     ret,arg=unpack('<II',u.mem_read(sp,8))
     u.reg_write(UC_X86_REG_EAX,{0x9e6bbb0:0x20000,0x9e6bba0:0x30000}[arg])
     u.reg_write(UC_X86_REG_ESP,sp+4)
     u.reg_write(UC_X86_REG_EIP,ret)
    if a in [0x5098d,0x6142d]:returned.append(u.reg_read(UC_X86_REG_EAX)&255)
    if a in [0x5099e,0x509aa,0x509b6,0x61440,0x6145a]:
     if a<0x60000:flags.append(unpack('<II',u.mem_read(sp,8))[1])
     else:requests.append(unpack('<5I',u.mem_read(sp,20))[2:])
     u.reg_write(UC_X86_REG_EIP,a+n)
   u.hook_add(UC_HOOK_CODE,hook)
   for base,off,i,end in [(0x50000,0xe30144,0x98a,0x9bb),(0x60000,0xe36478,0x142a,0x1462)]:
    assert raw[off+i-2:off+i]==b'\x6a\x4b'
    u.mem_write(base,raw[off:off+end])
    u.reg_write(UC_X86_REG_ESP,0x40000)
    u.reg_write(UC_X86_REG_ESI,seed)
    u.reg_write(UC_X86_REG_EAX,0x9e6bc10)
    u.emu_start(base+i-2,base+end,count=1000)
    assert u.reg_read(UC_X86_REG_EIP)==base+end
   assert returned==[policy]*2
   assert flags==[seed|int(name=='board-stock.bin' and policy==0)]*3
   assert requests==([(0x1012349c,0xfffffffb,4),(0x101234d0,0xfffdffff,0x20000)] if policy else [])
   print(name,policy,hex(seed),flags,requests)
 # Reconstruct incoming ESI independently of the three stress cases.
 v=Uc(UC_ARCH_X86,UC_MODE_32)
 v.mem_map(0x10000,0x20000)
 v.mem_write(0x10000,raw[0xe30144:0xe30144+0x946])
 fields={0x2c:30,0x32:28,0x2a:29,0x33:27,0x30:25,0x37:7,0x36:6,0x31:31,0x2b:1}
 seen=set()
 for key in range(512):
  row=bytearray(64)
  for j,k in enumerate(fields):row[k]=(key>>j)&1
  v.mem_write(0x20000,bytes(row))
  v.reg_write(UC_X86_REG_EAX,0x20000)
  v.reg_write(UC_X86_REG_EBX,0)
  v.emu_start(0x108ba,0x10946,count=100)
  value=v.reg_read(UC_X86_REG_ESI)
  assert value==sum(1<<bit for k,bit in fields.items() if row[k]^(k in (0x32,0x2b)))
  assert not value&1
  seen.add(value)
 assert len(seen)==512
 print(name,'distinct upstream flags',len(seen),'bit zero never set')
