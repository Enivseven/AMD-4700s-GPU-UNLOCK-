from gop_rom_test import *
from unicorn.x86_const import *
def replay(scratch,clock,blocked=False,timing=0,avg=0,rate=0,window=None,post=False,mib=256,posted=0,paired=None,df=None,tail=False,extra=(),probe=None):
 print("CASE",scratch,clock,blocked,hex(timing),avg,rate)
 ctx=u.context_save()
 mem=bytes(u.mem_read(base,0x60000))
 def read(addr,n=8):return int.from_bytes(u.mem_read(addr,n),'little')
 pos=0xf0a0
 while pos<0xf2c0:
  page,length=read(base+pos,4),read(base+pos+4,4)
  assert length>=8
  for i in range(pos+8,pos+length,2):
   item=read(base+i,2)
   if item>>12==10:
    a=base+page+(item&4095);u.mem_write(a,pack("<Q",base+read(a)))
  pos+=length
 divs={}
 writes=[]
 if posted:u.mem_write(0x110000+0x957a+16,bytes([1]))
 records=[]
 tables=[]
 def interp(u,a,n,_):
  pc=a-base
  if pc==0x423b:records.append(u.reg_read(UC_X86_REG_BX))
  if pc==0x295b:
   print("window",hex(read(0x120068,4)))
   assert read(0x120068,4)==window
  if pc in (0x4d4e,0x4daf):step(u,a,n,_)
  if pc==0xb5cf:
   tables.append(u.reg_read(UC_X86_REG_RDI))
   u.reg_write(UC_X86_REG_RAX,0x140000+len(tables)*512)
   u.reg_write(UC_X86_REG_RIP,a+n)
  elif pc==0xc8bb:
   divisor=u.reg_read(UC_X86_REG_R8D)
   divs[state[0]]=divisor
   print("DIV",hex(state[0]),divisor)
   if divisor==0:u.emu_stop()
  elif pc==0xb655:u.reg_write(UC_X86_REG_RIP,a+n)
  elif pc==0xb63a:state[0]=u.reg_read(UC_X86_REG_RAX)-0x110000
  elif a in (0x131000,0x131001):
   addr=u.reg_read(UC_X86_REG_R9)
   if addr==0x34:addr=regs[0x30]
   if addr==4:addr=regs[0]
   if df and addr==0x1d098:regs[addr]=df[regs[0x1d05c]]
   if post and addr==0x3b108:regs[addr]=regs.get(addr,0)+10000
   ptr=read(u.reg_read(UC_X86_REG_RSP)+48)
   inaccessible=(blocked and 0xa000<=addr<0xb000) or any(lo<=addr<hi for lo,hi in extra)
   if probe is not None and a==0x131000 and addr==0x14c and state[0]==0xa53a:
    value,status=probe
    print("GATE_INPUT",hex(read(ptr,4)),value,hex(status))
    if value is not None:u.mem_write(ptr,pack('<I',value))
    u.reg_write(UC_X86_REG_RAX,status)
    return
   if a==0x131001:
    writes.append(addr)
    if not (paired and inaccessible):regs[addr]=read(ptr,4)
   else:u.mem_write(ptr,pack('<I',0xffffffff if inaccessible else regs.get(addr,0)))
   print(hex(state[0]),'WR' if a==0x131001 else 'RD',hex(addr),hex(read(ptr,4)))
   u.reg_write(UC_X86_REG_RAX,0)
 state=[0]
 regs={0x160:avg,0x5f9c8:rate,0x14c:scratch,0x378c:mib,0x15c:clock,0x164:timing,0x6a15c:0x460}
 if paired:regs.update(paired)
 u.mem_write(0x120020,pack('<Q',0x132000))
 u.mem_write(0x120068,pack('<I',0x40000))
 if window is not None:
  regs[0x37a0]=window
  u.mem_write(0x120068,bytes(4))
  u.mem_write(0x120060,pack('<Q',0x110000))
  for r,v in [(UC_X86_REG_RSI,0x120000),(UC_X86_REG_R13,2),(UC_X86_REG_R15,0),(UC_X86_REG_RBP,0x150000),(UC_X86_REG_RSP,0x14ffa0)]:u.reg_write(r,v)
 u.mem_write(0x1200dc,b'\x03')
 u.mem_write(0x132010,pack('<QQ',0x131000,0x131001))
 u.mem_write(0x131000,b'\xc3\xc3')
 h=u.hook_add(UC_HOOK_CODE,interp)
 try:
  if tail:
   u.reg_write(UC_X86_REG_RCX,0x12094c) # empty modeled name
   u.emu_start(base+0x2d36,base+0x2d7a,count=50000)
   assert u.reg_read(UC_X86_REG_RIP)==base+0x2d7a and tables==[6]
   assert writes==[0x30] and read(0x150030,4)==mib and read(0x120100)==(((mib-1)&0xffffffff)<<20)
   print("TAIL",hex(mib),hex(read(0x150030,4)),hex(read(0x120100)),writes)
   return read(0x120100)
  u.emu_start(base+(0xb572 if window is None else 0x2916),base+(0x2971 if post else 0x4df5),count=500000)
 finally:
  flag=read(0x110000+0x957a+16,1)
  if paired:
   changed=[(hex(i),b) for i,b in enumerate(u.mem_read(0x110000+0x957a,read(0x110000+0x957a,2))) if b!=rom[0x957a+i]]
   print("INFO",changed)
   assert changed==[("0x10",1),("0x24",0)]
  u_result=u.reg_read(UC_X86_REG_AL)
  stop=u.reg_read(UC_X86_REG_RIP)-base
  print("RESULT",tables,"stop",hex(stop),"scratch",hex(regs[0x14c]),"end",hex(regs.get(0x6a188,0)))
  u.hook_del(h);u.mem_write(base,mem);u.context_restore(ctx)
 if post:
  assert stop==0x2971 and u_result==1
  vr=sorted(k for k in regs if k>=0x80000000)
  top=0x80000000+(mib<<20)
  assert records==[8,128]
  assert vr==[top-off+i for off in (0x5800,0x4800) for i in range(0,0x3ec,4)]
  assert [regs[top-off+8] for off in (0x5800,0x4800)]==records
  print("SIZE",mib,len(vr),[hex(top-k) for k in (min(vr),max(vr))],sum(regs[k]!=0 for k in vr))
  print("POST",hex(window),blocked,u_result,len(vr),hex(min(vr)),hex(max(vr)))
  assert not any(top-65536<=k<top-65536+10240 for k in vr)
  if probe is not None:
   skip=bool((probe[0] or 0)&512)
   touched=set(writes)&set(obs)
   assert flag==1 and (22 not in tables)==skip
   assert touched==(set() if skip else set(obs)-{0x6a15c})
   print("GATE_PATH",tables,flag,hex(regs[0x14c]),"touched",len(touched))
   return regs
  if paired:
   assert flag==1 and (22 in tables)==(scratch==0) and (0x387c in writes)==(scratch==0)
   assert [regs[k] for k in (0x6a1b0,0x6a1b4)]==([paired[k] for k in (0x6a1b0,0x6a1b4)] if scratch else [0xf400,0xf400+(mib>>4)-1])
   print("PROFILE",mib,scratch,posted,flag,len(writes),[hex(regs[k]) for k in paired],tables)
   print("PROFILE_WR",sorted(hex(k) for k in set(writes) if 0<k<0x80000000))
  return regs
 if window is not None:assert tables.pop(0)==6
 if scratch&512:
  assert tables==[0] and stop==0x4df5 and not divs
 else:
  assert regs[0x6a188]==(0x460 if blocked else 0x46f)
  assert divs[0xa9dd]==50*(clock&127)
  if clock&127:
   assert divs[0xaaa4]==50*(clock&127)
   assert tables==[0,26,25,22,6,24,61] and stop==0x4df5 and regs[0x14c]==512
  else:
   assert stop==0xc8bb and state[0]==0xa9dd and regs[0x14c]==0
 return regs
u.hook_del(step_hook)
if __name__=="__main__" and "--gate" in __import__("sys").argv:
 import re
 from pathlib import Path
 saved=Path('logs/ssd-evidence/c03-post-preparation-driver-probe.txt').read_text()
 obs={int(a,16):int(v,16) for a,v in re.findall(r'4700S pre-discovery BAR5\[(0x\w+)\]=(0x\w+)',saved)}
 assert len(obs)==20 and obs[0x14c]==0
 seeds=dict(obs)
 for src,dst,val in re.findall(r'required UMC input (0x\w+) for (0x\w+) (0x\w+)',Path('logs/xtensa/boot-residue.txt').read_text()):
  assert obs[int(dst,16)]==int(val,16)
  seeds[int(src,16)]=int(val,16)
 assert len(seeds)==36
 for status in (0,0x8000000000000007):
  for value in (0,0x200,0xffffffff,0xfffffdff,None):
   if not status and value is None:continue
   result=replay(0,32,True,window=0x40000,post=True,paired=seeds,probe=(value,status))
   diff=[hex(a) for a in obs if result.get(a)!=obs[a]]
   assert set(diff)==(set() if (value or 0)&512 else {'0x14c','0x6a1b0','0x6a1b4'})
   print("GATE_DIFF",diff,hex(result.get(0x387c,0)))
 raise SystemExit
if __name__=="__main__" and "--credits" in __import__("sys").argv:
 import json
 from pathlib import Path
 profiles=json.loads(Path('logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text())
 for device,profile in profiles.items():
  data={int(k,16):int(v,16) for k,v in profile.items()}
  for mask in range(8):
   extra=[r for i,r in enumerate([(0x9c00,0x9e00),(0x33000,0x33200)]) if mask&(2<<i)]
   print("FAULT",device,mask)
   reg=replay(0,32,bool(mask&1),window=0x40000,post=True,mib=data[0x378c],paired=data,extra=extra)
   for bit,addr in [(1,0xabe8),(2,0x9dec),(4,0x330d0),(4,0x33128)]:
    assert (addr in reg)==(not bool(mask&bit))
   assert reg[0x14c]&512
   print("CREDIT_END",device,mask,hex(reg[0x14c]),[hex(reg.get(a,0)) for a in (0xabe8,0x9dec,0x330d0,0x33128)])
 raise SystemExit
if __name__=="__main__" and "--tail" in __import__("sys").argv:
 for m in (0,1,128,256,512,1024,2048,0xffffffff):
  replay(0,32,True,mib=m,window=0x40000,tail=True)
 raise SystemExit
replay(512,0)
for clock in (0,1,128,127,0xffffffff):
 for blocked in (False,True):replay(0,clock,blocked)
for timing in [0,0x0c020000,0x1c220000,0x1c22ffff]:
 replay(0,32,timing=timing)
for avg,rate in [(11,0),(11,1000),(11,1009),(12,1000)]:
 regs=replay(0,32,timing=0x1c220000,avg=avg,rate=rate)
 expected=1+(avg<<8)+2*((4*avg*(rate//10))//(32*50))
 print('bank arbitration',avg,rate,hex(regs[0x9dc0]),hex(expected))
 assert regs[0x9dc0]==expected

for w in (0x40000,0x100,0xffffffff,0):replay(0,32,True,window=w)

for w in (0x40000,0x100):
 for b in (False,True):replay(0,32,b,window=w,post=True)

for m in (128,512,1024,2048):replay(0,32,True,window=0x40000,post=True,mib=m)

import json
from pathlib import Path
for device,profile in json.loads(Path('logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text()).items():
 data={int(k,16):int(v,16) for k,v in profile.items()}
 for sc in (0,512):
  for posted in (0,1):
   replay(sc,32,device=='0x13fd',window=0x40000,post=True,mib=data[0x378c],posted=posted,paired=data)

for first in (0x12340000,0x12340001,0xffffffff):
 for w in (0x100,0x40000):
  second=0x45670000
  df={0x100111:first,0x100115:second,0x200105:0}
  reg=replay(0,32,window=w,post=True,df=df)
  dst=(0xa8d0,0xa8d4,0x684d0,0x684d4)
  assert [reg.get(k) for k in dst]==([first,second]*2 if first&1 else [None]*4)
  print('DF',hex(first),hex(w),[hex(reg[k]) for k in dst if k in reg])
for hole in (0x80000001,0xc0000001,0xf0000000,0xffffffff):
 reg=replay(0,32,window=0x40000,post=True,df={0x100111:1,0x100115:0,0x200105:hole})
 expected=((256-(hole>>24))<<8)|(hole&1)
 print('HOLE',hex(hole),hex(reg[0xa90c]),hex(reg[0x6850c]),hex(expected))
 assert reg[0xa90c]==reg[0x6850c]==expected
