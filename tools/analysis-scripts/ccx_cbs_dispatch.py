"""CCX cache miss via real DXE provider selector loop, with mocked services."""
from pathlib import Path
from struct import pack,unpack_from
from unicorn import *
from unicorn.x86_const import *
def q(d,i):return unpack_from('<Q',d,i)[0]
for path in sorted(Path('extracted/uefi').glob('*.dump/**/*CbsBaseDxe/*image section/body.bin')):
 root=Path(*path.parts[:3])
 d=path.read_bytes()
 x=next(root.glob('**/*AmdCcxVhAriDxe/*image section/body.bin')).read_bytes()
 start=x.index(b'NVTB')-38
 assert x[start:start+3]==bytes.fromhex('488bc4')
 assert q(d,0x73b8)==0xc40
 assert d[0xe3c:0xe43]==bytes.fromhex('4c8d0d75650000')
 c=0x100000;b=0x200000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(c,0x200000)
 u.mem_write(c,d);u.mem_write(b,x)
 def put(a,v):u.mem_write(a,pack('<Q',v))
 put(c+0x73b8,c+0xc40)
 for i in range(0x7310,0x7390,24):put(c+i,c+q(d,i))
 put(c+0x76a8,0x180000)
 miss=start+0x33
 assert x[miss]==232
 locator=x.index(bytes.fromhex('ff9040010000488944242848837c2428007c'),start)
 # Mock PCD methods at protocol boundary with nonzero token-specific sentinels.
 assert d[0x7210:0x7220].hex()=='0640b3115bd80a4da290d5a571310ef7'
 put(c+0x7680,0x170000)
 assert (q(d,0x7290),q(d,0x72d0))==(0x5190,0x5180)
 def db(m):return next(root.glob('**/*'+m+'/0 Raw section/body.bin')).read_bytes()
 pe,dx=db('PcdPeim'),db('PcdDxe')
 n=unpack_from('<H',pe,64)[0]
 def loc(t):
  raw,i=(pe,t) if t<=n else (dx,t-n)
  x=unpack_from('<I',raw,unpack_from('<I',raw,36)[0]+4*(i-1))[0]
  assert x>>24==4
  return (t<=n,x&0xfffff)
 slots=list(map(loc,(0xe0,0x12a,0x152,0x106)))
 assert all(a!=b0 or abs(i-j)>=4 for a,i in slots[:2] for b0,j in slots[2:])
 print(root.name,'PCD locations',slots)
 put(c+0x7290,c+0x5190)
 put(c+0x72d0,c+0x5180)
 put(0x170018,0x171000)
 put(0x170088,0x171010)
 u.mem_write(0x171000,b'\xc3')
 u.mem_write(0x171010,b'\xc3')
 def hook(u,a,n,_):
  sp=u.reg_read(UC_X86_REG_RSP)
  if a==b+miss:ret=1
  elif a==b+locator:
   assert u.mem_read(u.reg_read(UC_X86_REG_RCX),16)==d[0x7250:0x7260]
   put(u.reg_read(UC_X86_REG_R8),c+0x73b8)
   ret=0
  elif a==c+0xc89:
   selectors.append(q(u.mem_read(sp+128,8),0))
   ret=0x8000000000000005
   put(u.reg_read(UC_X86_REG_R9),0x8b5)
  elif a==c+0xcda:ret=0
  elif a==c+0xd22:put(u.reg_read(UC_X86_REG_RDX),0x840f00);ret=0
  elif a==c+0xdd2:
   dispatched.append(q(u.mem_read(u.reg_read(UC_X86_REG_RAX)+16,8),0)-c)
   return
  elif a in (0x171000,0x171010):
   t=u.reg_read(UC_X86_REG_ECX)
   v=0x5a000000+t if a==0x171000 else u.reg_read(UC_X86_REG_EDX)
   operations.append((a==0x171010,t,v))
   u.reg_write(UC_X86_REG_EAX,v if a==0x171000 else 0)
   return
   ret=0
  else:raise AssertionError
  u.reg_write(UC_X86_REG_RAX,ret)
  u.reg_write(UC_X86_REG_RIP,a+n)
 for a in [0x171000,0x171010,b+miss,b+locator,c+0xc89,c+0xcda,c+0xd22,c+0xdd2]:
  u.hook_add(UC_HOOK_CODE,hook,begin=a,end=a)
 for key in [0x1000,0x1001,0x1332,0xb000000d,0xb0000002,0xd0000002]:
  selectors=[];dispatched=[];operations=[]
  sp=0x190008
  put(sp,0x1a0000)
  u.reg_write(UC_X86_REG_RSP,sp)
  u.reg_write(UC_X86_REG_ECX,key)
  u.reg_write(UC_X86_REG_EDX,0x1b0000)
  if key<65536:u.emu_start(b+start,0x1a0000,count=2000)
  if key>=65536:
   u.reg_write(UC_X86_REG_R8,key)
   u.emu_start(c+0xc40,0x1a0000,count=2000)
  assert u.reg_read(UC_X86_REG_RIP)==0x1a0000
  print(root.name,hex(key),list(map(hex,selectors)),list(map(hex,dispatched)),u.reg_read(UC_X86_REG_EAX),operations,flush=True)
  assert selectors==[0xfffffffe if key<65536 else key]
  assert dispatched=={0xb0000002:[0x5180],0xd0000002:[0x5190]}.get(key,[])
  assert u.reg_read(UC_X86_REG_EAX)==int(key<65536)
  assert operations==([(write,t,0x5a000000+t) for t in (0xe0,0x12a) for write in (False,True)] if key==0xd0000002 else [])
