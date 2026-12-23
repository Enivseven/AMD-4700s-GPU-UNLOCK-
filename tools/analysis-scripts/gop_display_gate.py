"""Replay unmodified Robin5 display commands entry with mock PCI I/O."""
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
  tables.append(u.reg_read(UC_X86_REG_RDI))
  u.reg_write(UC_X86_REG_RAX,0x140000+512*len(tables))
  u.reg_write(UC_X86_REG_RIP,a+n)
 elif pc==0xb655:u.reg_write(UC_X86_REG_RIP,a+n)
 elif a in (0x131000,0x131001):
  addr=u.reg_read(UC_X86_REG_R9)
  ptr=get(u.reg_read(UC_X86_REG_RSP)+48)
  if a==0x131001:regs[addr]=get(ptr,4)
  else:
   v=regs.get(addr,0)
   if addr==0x3b108:regs[addr]=v=(v+100000)&0xffffffff
   if addr==4:v=reply
   if addr in (0x17800,0x17b60):v|=0x10000000
   u.mem_write(ptr,pack('<I',v))
  events.append(('W' if a==0x131001 else 'R',hex(addr),hex(get(ptr,4))))
  u.reg_write(UC_X86_REG_RAX,0)
u.hook_add(UC_HOOK_CODE,hook)
ctx=u.context_save()
mem=bytes(u.mem_read(base,0x60000))
for cmd,action,phy,ready,reply in [(76,7,0,1,0x80000000),(76,7,1,1,0x80000000),(77,15,0,0,0x80000000),(77,15,1,1,0x80000000),(77,15,0,1,0x80000000),(77,15,0,1,0xffffffff)]:
 tables=[];events=[];regs={0x17800:ready,0x17b60:ready}
 u.context_restore(ctx);u.mem_write(base,mem)
 u.mem_write(0x130000,pack('<IIII',phy+(action<<8),0,0,0))
 u.mem_write(0x150008,pack('<Q',0x131100))
 for r,v in [(UC_X86_REG_RCX,0x130000),(UC_X86_REG_RDX,cmd),(UC_X86_REG_RSP,0x150008)]:u.reg_write(r,v)
 u.emu_start(base+0x7aa4,0x131100,count=500000)
 print(cmd,action,phy,ready,hex(reply),hex(u.reg_read(UC_X86_REG_RIP)),tables,len(events),events[-2:],[e for e in events if e[1] in ('0x0','0x4')][:10])
 assert u.reg_read(UC_X86_REG_RIP)==0x131100
 if cmd==76:assert tables==[76] and not events
 elif phy or not ready:assert tables==[77] and not any(e[1]=='0x0' for e in events)
 else:
  assert tables==[77,21] and events[-2:]==[('W','0x177f4','0x0'),('W','0x177b8','0x4000')]
  assert (('W','0x4','0x50000') in events)==(reply==0x80000000)
# Direct observation of table 20 returning REGPTR to encoder and timing calls.
for cmd,action,offsets in [(4,17,[0,0x100]),(35,0,[0,0x80,0x100,0x180]),(76,1,[0,0x100])]:
 for phy,delta in enumerate(offsets):
  tables=[];events=[];regs={}
  u.context_restore(ctx);u.mem_write(base,mem)
  u.mem_write(0x130000,pack('<IIII',phy+(action<<8),0,0,0))
  u.mem_write(0x150008,pack('<Q',0x131100))
  for r,v in [(UC_X86_REG_RCX,0x130000),(UC_X86_REG_RDX,cmd),(UC_X86_REG_RSP,0x150008)]:u.reg_write(r,v)
  u.emu_start(base+0x7aa4,0x131100,count=10000000)
  print('inherit',cmd,action,phy,hex(u.reg_read(UC_X86_REG_RIP)),tables,len(events),events[:2],events[-2:], [e for e in events if e[1]!="0x3b108"][-3:])
  assert tables[:2 if cmd!=76 else 3]==([cmd,20] if cmd!=76 else [76,4,20])
  assert int(events[0][1],16)==4*((0x5001 if cmd==35 else 0x556f)+delta)
  if cmd!=76:assert u.reg_read(UC_X86_REG_RIP)==0x131100
  assert u.reg_read(UC_X86_REG_RIP)==0x131100
  if cmd==76:
   print('returned params',u.mem_read(0x130000,24).hex())
   assert 21 not in tables and 12 in tables
   assert all(not 0xa000<=int(e[1],16)<0xb000 for e in events)
   assert get(0x13000c,4)==0xe0
