"""Replay native BC Set32 with empty and controlled callback lists."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
for root in sorted(Path('extracted/uefi').glob('*.dump')):
 if not list(root.glob('**/*CbsBaseDxe')):continue
 def file(s):return next(root.glob('**/*'+s+'/body.bin')).read_bytes()
 p=file('PcdDxe/2 PE32 image section')
 b=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(b,0x80000)
 u.mem_write(b,p)
 def write(a,fmt,*args):u.mem_write(a,pack('<'+fmt,*args))
 def read(a):return int.from_bytes(u.mem_read(a,4),'little')
 def reg(x):return u.reg_read(x)
 slots={}
 for i,m in enumerate(['PcdPeim','PcdDxe']):
  d=file(m+'/0 Raw section')
  n,ex=unpack_from('<HH',d,64)
  a=b+0x10000*(i+1)
  u.mem_write(a,d)
  write(b+0x28a0+i*8,'Q',a)
  write(b+(0x28c0 if i else 0x2898),'I',n-ex)
  if not i:
   count=n
   write(b+0x2870,'I',count)
  for t in ([0xe0] if not i else [0x12a,0x152,0x106]):
   idx=t-(count if i else 0)
   assert 1<=idx<=n-ex
   x=read(a+read(a+36)+4*(idx-1))
   assert x>>24==4
   slots[t]=a+(x&0xfffff)
 write(b+0x2858,'Q',b+0x30000)
 write(b+0x30018,'QQ',b+0x30100,b+0x30100)
 u.mem_write(b+0x30100,bytes.fromhex('31c0c3'))
 table=b+0x40000
 write(b+0x2878,'Q',table)
 cb=b+0x50000
 u.mem_write(cb,b'\xc3')
 def callback(u,a,n,_):
  calls.append((reg(UC_X86_REG_RCX),reg(UC_X86_REG_RDX),read(reg(UC_X86_REG_R8)),reg(UC_X86_REG_R9)))
 u.hook_add(UC_HOOK_CODE,callback,begin=cb,end=cb)
 def alloc(u,a,n,_):
  assert reg(UC_X86_REG_EDX)==24
  u.reg_write(UC_X86_REG_RAX,node)
  u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,alloc,begin=b+0x81e,end=b+0x81e)
 for t in [0xe0,0x12a]:
  head=table+16*(t-1)
  node=cb+0x100
  for enabled in [False,True]:
   write(head,'QQ',head,head)
   if enabled:
    u.reg_write(UC_X86_REG_RCX,0)
    u.reg_write(UC_X86_REG_RDX,t)
    u.reg_write(UC_X86_REG_R8,cb)
    u.reg_write(UC_X86_REG_RSP,b+0x70008)
    write(b+0x70008,'Q',b+0x60000)
    u.emu_start(b+read(b+0x2768),b+0x60000,count=1000)
    assert reg(UC_X86_REG_RIP)==b+0x60000 and read(head)==node and read(node+16)==cb
   for change in [0,1]:
    old=read(slots[t])
    value=old^change
    calls=[]
    u.reg_write(UC_X86_REG_RCX,t)
    u.reg_write(UC_X86_REG_RDX,value)
    u.reg_write(UC_X86_REG_RSP,b+0x70008)
    write(b+0x70008,'Q',b+0x60000)
    u.emu_start(b+read(b+0x2718),b+0x60000,count=1000)
    assert reg(UC_X86_REG_RIP)==b+0x60000 and reg(UC_X86_REG_RAX)==0
    assert calls==([(0,t,value,4)] if enabled else [])
    assert read(slots[t])==value and read(slots[0x152])==read(slots[0x106])==0
    print(root.name,hex(t),enabled,hex(old),hex(value),calls)
    write(slots[t],'I',old)
