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
 if pc in (0x4d4e,0x4daf):
  step(u,a,n,_)
  if pc==0x4d4e:u.reg_write(UC_X86_REG_RAX,0x121000)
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
   if tables[-2:]==[35,20] and addr in (0x14004,0x14204) and v&0x10000 and not v&1:
    polls[addr]=polls.get(addr,0)+1
    if release and polls[addr]>=5:regs[addr]=v=v&~0x10000
   if blocked and 0xa000<=addr<0xb000:v=0xffffffff
   if addr in (0x17800,0x17b60):v|=0x10000000
   u.mem_write(ptr,pack('<I',v))
  events.append(('W' if a==0x131001 else 'R',hex(addr),hex(get(ptr,4))))
  u.reg_write(UC_X86_REG_RAX,0)
u.hook_add(UC_HOOK_CODE,hook)
ctx=u.context_save()
mem=bytes(u.mem_read(base,0x60000))
from struct import unpack_from
def word(a):return unpack_from('<H',rom,a)[0]
def data(i):return word(word(word(72)+32)+4+i*2)
obj=data(22)
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:]
assert rom[obj:obj+word(obj)]==live[obj:obj+word(obj)]
assert rom[obj+2:obj+4]==bytes([1,4])
scratch=4*(unpack_from('<I',rom,data(4)+24)[0]+3)
print('scratch',hex(scratch),'mask',hex(word(obj+4)))
entries=[]
for i in range(rom[obj+6]):
 conn,off,enc,ext,a,b,tag,prio=unpack_from('<7HB',rom,obj+8+i*16)
 print('path',hex(conn),hex(enc),hex(ext),hex(tag),prio)
 entries.append((tag,conn,enc,ext))
def track(u,a,n,_):
 if a==base+0x7aa4:
  args.append((u.reg_read(UC_X86_REG_EDX),bytes(u.mem_read(u.reg_read(UC_X86_REG_RCX),8)).hex()))
 if a==base+0x9180:actions.append((u.reg_read(UC_X86_REG_CL),hex(get(u.reg_read(UC_X86_REG_RDX)+20,2))))
u.hook_add(UC_HOOK_CODE,track)
for selected,blocked,release in [(s,b,True) for s in (0,8,128,136) for b in (False,True)]+[(8,False,False)]:
 polls={}
 tables=[];events=[];regs={scratch:selected};actions=[];args=[];reply=0x80000000
 u.context_restore(ctx);u.mem_write(base,mem)
 regs.update({0x37a0:0x40000,0x378c:256,0x15c:32,0x6a15c:0x460})
 seed={0:0,8:0xffffffff,128:0xa55aa55a,136:0x5aa55aa5}[selected]
 fields={0x4c8:(0xff,0)}
 for j in range(4):
  for off in (0x3b2b,0x3b40):fields[4*(off+220*j)]=(0x30,0x20)
  fields[4*(0x5001+128*j)]=(0x300,0x300)
 regs.update(dict.fromkeys(fields,seed))
 u.mem_write(0x120060,pack('<Q',0x110000))
 for r,v in [(UC_X86_REG_RSI,0x120000),(UC_X86_REG_R13,2),(UC_X86_REG_R15,0),(UC_X86_REG_RBP,0x150000),(UC_X86_REG_RSP,0x14ffa0)]:u.reg_write(r,v)
 u.emu_start(base+0x2916,base+0x2971,count=500000)
 assert u.reg_read(UC_X86_REG_RIP)==base+0x2971 and get(0x120058)==0x121000
 print('post',tables,hex(regs[scratch]),blocked)
 assert 21 not in tables and tables.count(23)==4 and tables.count(77)==2
 for j in range(4):
  assert any(e[0]=='W' and int(e[1],16)==4*(0x3ab6+220*j) for e in events)
 assert regs[scratch]==selected
 for a,(mask,bits) in fields.items():
  expected=(seed&~mask)|bits
  assert regs[a]==expected,(hex(a),hex(regs[a]),hex(expected))
 print("fields",hex(seed),len(fields),'verified')
 tables.clear();events.clear();args.clear();actions.clear()
 u.mem_write(0x150008,pack('<Q',0x131100))
 u.reg_write(UC_X86_REG_RSP,0x150008)
 for tag,conn,enc,ext in entries:
  u.reg_write(UC_X86_REG_RCX,tag)
  u.emu_start(base+0x3ffc,0x131100,count=500)
  node=u.reg_read(UC_X86_REG_RAX)
  assert 0x121000<=node<0x130000
  print('node',hex(node),u.mem_read(node,24).hex())
  assert (get(node+8,2),get(node+12,2),get(node+20,2),get(node+22,2))==(tag,conn,enc,ext)
  u.reg_write(UC_X86_REG_RSP,0x150008)
 try:u.emu_start(base+0x70bc,0x131100,count=1000000)
 finally:print('case',selected,hex(u.reg_read(UC_X86_REG_RIP)),actions,args[:12],tables[:25],len(events),events[-2:])
 print("status",release,polls)
 if not release:
  assert u.reg_read(UC_X86_REG_RIP)!=0x131100 and polls[0x14004]>100
  assert all(e==('R','0x14004','0xffffff00') for e in events[-100:])
  continue
 if selected==8:assert all(polls[a]>=5 for a in (0x14004,0x14204))
 assert u.reg_read(UC_X86_REG_RIP)==0x131100 and u.reg_read(UC_X86_REG_AX)==0x88
 assert 21 not in tables and 0 not in tables and 22 not in tables
 assert not any(0xa000<=int(e[1],16)<0xb000 for e in events)
 assert [x[:4] for t,x in args if t==76]==(['0000','0007','0100','0107'] if selected else ['0007','0107'])
 assert [x[:2] for t,x in args if t==23]==(['00','01'] if selected else [])
 print('late',selected,blocked,len(events),sorted(set(e[1] for e in events)))
