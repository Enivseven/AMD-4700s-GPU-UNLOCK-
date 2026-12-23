"""Offline UEFI SMU DXE parser with deliberately distinct synthetic records."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
fixed=0x4000000
for p in Path('recovery-dec06').iterdir():
 if not p.is_file() or p.stat().st_size!=16777216:continue
 d=p.read_bytes()
 assert d[0xab0000:0xab0004]==b'$BHD'
 rows={d[a]:unpack_from('<IQQ',d,a+4) for a in range(0xab0010,0xab0070,24)}
 print(p,rows[97],rows[99])
 assert rows[97]==(0,0,fixed) and rows[99][:2]==(8192,0xffab3000)
def replay(sleep,hob,exists,valid):
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 b=0x100000
 u.mem_map(b,0x50000)
 u.mem_map(fixed,0x2000)
 u.mem_write(b,d)
 for a,mode in [(fixed,6),(0x110000,1)]:
  u.mem_write(a,pack('<4sIII',b'APOB',5,0x140,64))
  for i in [0,1]:
   u.mem_write(a+64+i*128,pack('<IIII',1,2,1-i,128))
   u.mem_write(a+64+i*128+78,pack('<H',mode))
 u.mem_write(0x120000,pack('<IIQ',valid,4096,hob))
 u.reg_write(UC_X86_REG_RSP,0x140008)
 u.mem_write(0x140008,pack('<Q',0x130000))
 u.reg_write(UC_X86_REG_R9,0x120100)
 path=[]
 def hook(u,a,n,_):
  pc=a-b-delta
  if pc==0x4c96:u.reg_write(UC_X86_REG_EAX,sleep)
  elif pc==0x4cd5:
   assert u.reg_read(UC_X86_REG_CL)==99
   path.append('directory')
   u.reg_write(UC_X86_REG_EAX,exists)
  elif pc==0x4d0e:
   path.append('hob')
   u.mem_write(u.reg_read(UC_X86_REG_RCX),pack('<Q',0x120000))
   u.reg_write(UC_X86_REG_EAX,0)
  elif pc not in [0x4e93,0x4ec6,0x4f3b,0x4cae,0x4ceb,0x4d51,0x4d89,0x4daa,0x4dbc,0x4df7,0x4e1e]:return
  u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 u.emu_start(b+entry,0x130000,count=1500)
 assert u.reg_read(UC_X86_REG_RIP)==0x130000
 ptr=int.from_bytes(u.mem_read(0x120100,8),'little')
 ok=exists if sleep==3 else valid
 assert path==(['directory'] if sleep==3 else ['hob'])
 assert ptr==((fixed if sleep==3 else hob)+192 if ok else 0)
 assert (u.reg_read(UC_X86_REG_RAX)==0)==bool(ok)
for name in ['4700s-c03','4700s-c06','4700s-c07','4700s-c08','4700s-c09','4700s-c0a','Robin5']:
 d=next(Path('extracted/uefi').glob(name+'*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')).read_bytes()
 entry=d.index(bytes.fromhex('48895c2408488974241048897c241841554881ec30080000'))
 delta=entry-0x4e54
 for sleep in (0,2,3,6,255):
  for hob in (fixed,0x110000):
   for exists in (0,1):
    for valid in (0,1):replay(sleep,hob,exists,valid)
 print(name,hex(entry),'40 checks passed')
