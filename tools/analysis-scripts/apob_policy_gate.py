"""Offline C0A NBIO Base APOB selection with synthetic HOB. No hardware IO."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
root=next(Path('extracted/uefi').glob('4700s-c0a*.dump'))
def get(mod):return next(root.glob('**/*'+mod+'/*image section/body.bin')).read_bytes()
d=get('AmdNbioBaseARIPei')
smu=get('AmdNbioSmuV10Dxe')
assert smu[0x6230:].startswith(b'APOB/PSP Boot Mode') and smu[0x6250:].startswith(b'APOB Memory Clock Freq')
def pei(rows,version):
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x10000,0x50000)
 b=0x10000
 u.mem_write(b+0x3e0,d)
 u.reg_write(UC_X86_REG_ESP,0x50000)
 u.mem_write(0x30000,pack('<IIQ',1,4096,0x31000))
 off=64 if version<5 else 96
 u.mem_write(0x31000,pack('<4sIII',b'APOB',version,off+128*len(rows),off))
 for group,kind,instance,mode in rows:
  u.mem_write(0x31000+off,pack('<IIII',group,kind,instance,128))
  u.mem_write(0x31000+off+78,pack('<H',mode))
  off+=128
 calls=[]
 def hook(u,a,n,_):
  pc=a-b
  if pc==0x367b:u.mem_write(u.reg_read(UC_X86_REG_ESI),pack('<I',0x30000))
  elif pc in (0x10c6,0x10d1,0x10dc):calls.append(unpack_from('<II',u.mem_read(u.reg_read(UC_X86_REG_ESP),8)))
  elif pc not in (0x3616,0x10be,0x10c9,0x10d4) and not (pc>=0x360d and d[pc-0x3e0]==232 and pc+n+int.from_bytes(u.mem_read(a+1,4),'little',signed=True)==0x1f48):return
  u.reg_write(UC_X86_REG_EAX,0)
  u.reg_write(UC_X86_REG_EIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 u.emu_start(b+0x10a0,b+0x10e2,count=3000)
 assert u.reg_read(UC_X86_REG_EIP)==b+0x10e2
 return calls
for v in (4,5):
 for mode in range(9):
  calls=pei([(1,3,0,6),(1,2,1,6),(1,2,0,mode)],v)
  assert calls==([(75,0),(87,0),(88,0)] if mode==6 else [])
  print('PEI',v,mode,calls)
 assert not pei([(1,2,1,6)],v)
for name in ['4700s-c03','4700s-c06','4700s-c07','4700s-c08','4700s-c09','4700s-c0a','Robin5']:
 root=next(Path('extracted/uefi').glob(name+'*.dump'))
 smu=get('AmdNbioSmuV10Dxe')
 pc=smu.index(bytes.fromhex('6683fe06740ab9d6060000663be9740783e0df89442430'))
 for mode in range(9):
  for freq in [0,1750,1751]:
   u=Uc(UC_ARCH_X86,UC_MODE_64)
   u.mem_map(0x10000,0x30000)
   u.mem_write(0x10000,smu)
   u.reg_write(UC_X86_REG_RSP,0x30000)
   u.reg_write(UC_X86_REG_EAX,0x61)
   u.mem_write(0x30030,pack('<I',0x61))
   u.reg_write(UC_X86_REG_ESI,mode)
   u.reg_write(UC_X86_REG_EBP,freq)
   u.emu_start(0x10000+pc,0x10000+pc+23,count=10)
   assert u.reg_read(UC_X86_REG_RIP)==0x10000+pc+23
   assert int.from_bytes(u.mem_read(0x30030,4),'little')==(0x61 if mode!=6 and freq==1750 else 0x41)
 print(name,hex(pc),'27 frequency/mode pairs passed')
for p in Path('recovery-dec06').iterdir():
 if p.is_file() and p.stat().st_size==16777216:
  x=p.read_bytes()[0xab3000:0xab5000]
  print(p,'erased',x==b'\xff'*8192)
