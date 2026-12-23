from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
from struct import pack,unpack
sig=Path('extracted/psp/abl-all-full/bc250-p5-abl1.bin').read_bytes()[0xb26a:0xb282]
for p in sorted(Path('extracted/psp/abl-full-from-images').glob('*.bin')):
 d=p.read_bytes()
 start=d.find(sig)
 print(p.name,hex(start))
 if start<0:continue
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x50000,0x50000)
 u.mem_write(0x57100,d)
 sp=0x88000
 u.reg_write(UC_ARM_REG_SP,sp)
 u.reg_write(UC_ARM_REG_R4,0x82000)
 u.mem_write(sp+12,pack('<I',0x90000))
 stop=0x80000
 u.mem_write(sp+0x1dc+32,pack("<I",stop|1))
 try:u.emu_start((0x57100+start)|1,stop,count=30000)
 finally:print('end',hex(u.reg_read(UC_ARM_REG_PC)-0x57100))
 t=unpack('<2480I',u.mem_read(0x90000,0x26c0))
 for j in (0x1f4,0x235,0x227,0x20c):
  x=t[j];idx=x>>12&4095
  print(hex(j),hex(x),hex(idx),hex(t[idx]),x&63,x>>6&63)
 assert u.reg_read(UC_ARM_REG_PC)==stop
 assert [t[j] for j in (0x1f4,0x235,0x227,0x20c)]==[0x406ca140,0x406cb180,0x406bf550,0x406b6758]
 assert [t[j] for j in (0x6ca,0x6cb,0x6bf,0x6b6)]==[0x8000214,0x8000218,0x8000208,0x8000204]
 if p.name=='bc250-p5.bin':table=bytes(u.mem_read(0x90000,0x26c0))
from unicorn import UC_HOOK_CODE
body=Path('extracted/psp/abl-all-full/bc250-p5-abl4.bin').read_bytes()
def sample(chan,bank,words):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x50000,0x50000)
 base=0x57100
 u.mem_write(base,body)
 u.mem_write(0x90000,table)
 u.mem_write(0x82044,pack('<I',0x90000))
 u.mem_write(0x82049,bytes([chan]))
 u.mem_write(0x822b0,pack('<I',bank))
 u.mem_write(0x82660,body[0xafac:0xafb0])
 u.reg_write(UC_ARM_REG_SP,0x88000)
 u.reg_write(UC_ARM_REG_R4,0x82000)
 reads=[];writes=[]
 def hook(u,a,n,_):
  pc=a-base
  if pc in (0xa760,0xa82c):
   addr=u.reg_read(UC_ARM_REG_R1)
   ptr=u.reg_read(UC_ARM_REG_R2)
   if pc==0xa760:
    reads.append(addr)
    u.mem_write(ptr,pack('<I',words[len(reads)-1]))
   else:writes.append((addr,int.from_bytes(u.mem_read(ptr,4),'little')))
  elif pc!=0x20f0:return
  u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
 u.hook_add(UC_HOOK_CODE,hook)
 u.emu_start((base+0xea4e)|1,base+0xea92,count=2000)
 print(chan,bank,list(map(hex,reads)),writes)
 assert reads==[0x50200+(chan>>1)*0x100000+(chan&1)*0x2000+bank*256+x for x in (20,24,8,4)]
 assert len(writes)==1 and writes[0][0]==0x10120160
 return writes[0][1]
if __name__=='__main__':
 for chan,bank in [(0,0),(1,0),(2,1)]:
  assert sample(chan,bank,[0xffc5,0xff89,0xffce0000,0xd2000000])==11
