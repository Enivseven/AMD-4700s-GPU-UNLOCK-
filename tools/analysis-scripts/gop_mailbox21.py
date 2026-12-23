"""Replay unmodified Robin5 command 21 entry with mock PCI I/O."""
from gop_rom_test import *
from unicorn.x86_const import *
u.hook_del(step_hook)
def get(a,n=8):return int.from_bytes(u.mem_read(a,n),'little')
pos=0xf0a0
while pos<0xf2c0:
 page,length=get(base+pos,4),get(base+pos+4,4)
 assert length>=8
 for i in range(pos+8,pos+length,2):
  item=get(base+i,2)
  if item>>12==10:
   a=base+page+(item&4095);u.mem_write(a,pack("<Q",base+get(a)))
 pos+=length
u.mem_write(0x120020,pack('<Q',0x132000))
u.mem_write(0x120068,pack('<I',0x40000))
u.mem_write(0x1200dc,b'\x03')
u.mem_write(0x132010,pack('<QQ',0x131000,0x131001))
u.mem_write(0x131000,b'\xc3\xc3')
def hook(u,a,n,_):
 pc=a-base
 if pc==0xb5cf:
  assert u.reg_read(UC_X86_REG_RDI)==21
  u.reg_write(UC_X86_REG_RAX,0x140000)
  u.reg_write(UC_X86_REG_RIP,a+n)
 elif pc==0xb655:u.reg_write(UC_X86_REG_RIP,a+n)
 elif a in (0x131000,0x131001):
  addr=u.reg_read(UC_X86_REG_R9)
  ptr=get(u.reg_read(UC_X86_REG_RSP)+48)
  if a==0x131001:regs[addr]=get(ptr,4)
  else:u.mem_write(ptr,pack('<I',regs.get(addr,reply)))
  events.append(('W' if a==0x131001 else 'R',hex(addr),hex(get(ptr,4))))
  u.reg_write(UC_X86_REG_RAX,0)
u.hook_add(UC_HOOK_CODE,hook)
ctx=u.context_save()
mem=bytes(u.mem_read(base,0x60000))
for reply in (0xffffffff,0x80000000,0x800000ff,0xfffffffe,0xff000000,0xfeffffff,0x7fffffff,0):
 events=[];regs={}
 u.context_restore(ctx);u.mem_write(base,mem)
 u.mem_write(0x130000,pack('<II',0x500,0))
 u.mem_write(0x150008,pack('<Q',0x131100))
 for r,v in [(UC_X86_REG_RCX,0x130000),(UC_X86_REG_RDX,21),(UC_X86_REG_RSP,0x150008)]:u.reg_write(r,v)
 u.emu_start(base+0x7aa4,0x131100,count=50000)
 print(hex(reply),hex(u.reg_read(UC_X86_REG_RIP)),hex(get(0x130000,4)),len(events),events[:12])
 assert events[:2]==[('W','0x0','0x58184'),('R','0x4',hex(reply))]
 returned=u.reg_read(UC_X86_REG_RIP)==0x131100
 if reply>>24==0xff:
  assert returned and len(events)==2 and get(0x130000,4)==0x500
 elif reply&0x80000000:
  assert returned and events[3:]==[('W','0x0','0x58188'),('W','0x4','0x0'),('W','0x0','0x58184'),('W','0x4','0x50000')]
  assert get(0x130000,4)==0x1000500
 else:
  assert not returned and len(events)>100 and all(e==events[1] for e in events[2:])
