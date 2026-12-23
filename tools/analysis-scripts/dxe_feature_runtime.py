"""Join native DXE feature word setters to callback through the outbound command boundary."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
def w(d,i):return unpack_from('<I',d,i)[0]
for root in sorted(Path('extracted/uefi').glob('*.dump')):
 if '4800S' in root.name:continue
 def file(s):return next(root.glob('**/*'+s+'/body.bin')).read_bytes()
 p=file('PcdDxe/2 PE32 image section')
 pe=file('PcdPeim/0 Raw section')
 dx=file('PcdDxe/0 Raw section')
 d=file('AmdNbioSmuV10Dxe/1 PE32 image section')
 i=d.index(bytes.fromhex('ff501889442430e8'))-5
 assert d[i]==185 and d[i+17]==185 and d[i+34]==185
 t1,t2,g=[w(d,i+k) for k in (1,18,35)]
 count=unpack_from('<H',pe,64)[0]
 def loc(db,t):return w(db,w(db,36)+4*(t-1))&0xfffff
 b=0x100000
 c=0x180000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(b,0x100000)
 u.mem_write(c,d)
 u.mem_write(b,p)
 u.mem_write(b+0x10000,pe)
 u.mem_write(b+0x20000,dx)
 u.mem_write(b+0x28a0,pack('<QQ',b+0x10000,b+0x20000))
 u.mem_write(b+0x2870,pack('<I',count))
 u.mem_write(b+0x2858,pack('<Q',b+0x30000))
 u.mem_write(b+0x30018,pack('<QQ',b+0x30100,b+0x30100))
 u.mem_write(b+0x30100,bytes.fromhex('31c0c3'))
 table=b+0x2690
 for j in (8,24,48):u.mem_write(table+j,pack('<Q',b+w(p,0x2690+j)))
 calls=[a.address for a in Cs(CS_ARCH_X86,CS_MODE_64).disasm(d[i:i+250],i) if a.mnemonic=='call' and a.op_str.startswith('0x')]
 stop=c+calls[6]
 def hook(u,a,n,_):
  if a-c in calls[:6]:
   u.reg_write(UC_X86_REG_RAX,table if a-c in calls[:4] else 0)
   u.reg_write(UC_X86_REG_RIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook,begin=c+i,end=stop)
 gate=b+0x10000+loc(pe,g)
 arg=b+0x20000+loc(dx,t1-count)
 default=u.mem_read(gate,1)[0]
 hi=b+0x20000+loc(dx,t2-count)
 u.mem_write(table+136,pack('<Q',b+w(p,0x2718)))
 u.mem_write(b+0x2898,pack('<I',count-unpack_from('<H',pe,66)[0]))
 u.mem_write(b+0x28c0,pack('<I',unpack_from('<H',dx,64)[0]-unpack_from('<H',dx,66)[0]))
 u.mem_write(b+0x2878,pack('<Q',b+0x40000))
 for token in (t1,t2):
  head=b+0x40000+16*(token-1)
  u.mem_write(head,pack('<QQ',head,head))
 bc=g==0x82
 mask=0xdd602c7d if bc else 0x5d602c3d
 start=d.index(b'\xbb'+pack('<I',mask))
 sets=[];helpers=[]
 for a in Cs(CS_ARCH_X86,CS_MODE_64).disasm(d[start:start+160],start):
  if a.mnemonic=='call':
   if a.op_str.startswith('0x'):helpers.append(a.address)
   else:
    assert a.op_str=='qword ptr [rax + 0x88]'
    sets.append(a.address)
    if len(sets)==2:
     end=c+a.address+a.size
     break
 assert len(helpers)==3 and len(sets)==2
 observed=[]
 def writer(u,a,n,_):
  if a-c in helpers:
   u.reg_write(UC_X86_REG_RAX,table)
   u.reg_write(UC_X86_REG_RIP,a+n)
  elif a-c in sets:observed.append((u.reg_read(UC_X86_REG_ECX),u.reg_read(UC_X86_REG_EDX)))
 u.hook_add(UC_HOOK_CODE,writer,begin=c+start,end=end)
 u.reg_write(UC_X86_REG_RSP,b+0x70000)
 u.emu_start(c+start,end,count=5000)
 assert observed==[(t1,mask),(t2,1 if bc else 5)],observed
 assert [w(u.mem_read(a,4),0) for a in (arg,hi)]==[mask,observed[1][1]]
 for boot,mhz in [(0,1750),(6,1750),(0,1600)]:
  for mode in (0,1):
   u.mem_write(gate,bytes([mode]))
   for reg in [UC_X86_REG_R12,UC_X86_REG_R13,UC_X86_REG_R14]:u.reg_write(reg,0)
   u.reg_write(UC_X86_REG_RSP,b+0x70000)
   u.reg_write(UC_X86_REG_RAX,table)
   u.reg_write(UC_X86_REG_EBP,mhz)
   u.reg_write(UC_X86_REG_ESI,boot)
   u.reg_write(UC_X86_REG_R15,w(d,i-26) if d[i-28:i-26]==bytes.fromhex("41bf") else 1)
   u.emu_start(c+i,stop,count=5000)
   assert u.reg_read(UC_X86_REG_RIP)==stop and u.reg_read(UC_X86_REG_EDX)==5
   pair=unpack_from('<II',u.mem_read(u.reg_read(UC_X86_REG_R8),8))
   print(root.name,hex(start),hex(mask),default,mode,boot,mhz,*map(hex,pair),flush=True)
   assert pair==(mask & ~(0 if mode else 64) & ~(32 if boot==6 or mhz!=1750 else 0),observed[1][1])
