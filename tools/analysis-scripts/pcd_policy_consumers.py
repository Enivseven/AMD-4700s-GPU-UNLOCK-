"""Check actual getter tokens and replay just the consumer decisions in RAM."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
for name in ['4700s-c03','4700s-c06','4700s-c07','4700s-c08','4700s-c09','4700s-c0a','Robin5']:
 root=next(Path('extracted/uefi').glob(name+'*.dump'))
 db=next(root.glob('**/*PcdPeim/0 Raw section/body.bin')).read_bytes()
 for mod in ['GfxARIPei','BaseARIPei','PcieARIPei','SmuV10Dxe']:
  code=next(root.glob('**/*AmdNbio'+mod+'/*image section/body.bin')).read_bytes()
  dx=mod.endswith('Dxe')
  sig={'GfxARIPei':'ff50045984c0751133c08947f8','BaseARIPei':'ff50045933c984c00f94c1','PcieARIPei':'ff500483c41484c0742e6a046afb689c341210','SmuV10Dxe':'ff5008413a'+('c5' if name=='Robin5' else 'c6')+'8b442430750ba840740783e0bf'}[mod]
  sig=bytes.fromhex(sig)
  assert code.count(sig)==1
  off=code.index(sig)
  if not dx and code[off-2]==0x6a:token=code[off-1]
  else:
   assert code[off-5]==(0xb9 if dx else 0x68)
   token=unpack_from('<I',code,off-4)[0]
  assert token==(0x82 if name=='Robin5' else 0x4b)
  x=unpack_from('<I',db,unpack_from('<I',db,36)[0]+4*(token-1))[0]
  assert x>>24==1
  p=x&0xfffff
  assert p<sum(unpack_from('<I',db,j)[0] for j in (20,32))
  default=db[p] if p<len(db) else 0
  assert default==int(name=='Robin5')
  u=Uc(UC_ARCH_X86,UC_MODE_64 if dx else UC_MODE_32)
  u.mem_map(0x10000,0x30000)
  u.mem_write(0x10000,code)
  start=0x10000+off+3
  results=[]
  for policy in (0,1,2,3,255):
   u.reg_write(UC_X86_REG_EAX,policy)
   u.reg_write(UC_X86_REG_ESP,0x30000)
   u.mem_write(0x30030,pack('<I',0x141))
   if dx:
    u.emu_start(start,start+20,count=10)
    assert u.reg_read(UC_X86_REG_RIP)==start+20
    value=unpack_from('<I',u.mem_read(0x30030,4))[0]
   elif mod.startswith('Base'):
    u.emu_start(start,start+8,count=4)
    value=u.reg_read(UC_X86_REG_ECX)
   else:
    u.emu_start(start,0x40000,count=3)
    value=u.reg_read(UC_X86_REG_EIP)-start
   results.append(value)
  expected={'GfxARIPei':(5,22),'BaseARIPei':(1,0),'PcieARIPei':(53,7),'SmuV10Dxe':(257,321)}[mod]
  assert results==[expected[0]]+[expected[1]]*4,(name,mod,results)
  print(name,mod,hex(off),hex(token),default,results)
