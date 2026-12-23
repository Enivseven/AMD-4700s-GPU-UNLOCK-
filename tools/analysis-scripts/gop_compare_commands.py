"""Offline standalone command interpreter comparison with synthetic PCI IO."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack,unpack_from
rom=next(Path('extracted/atom-embedded').glob('*.rom')).read_bytes()
def run(name,entry,glob,alloc,free,cmd,gate,payload=None,mib=256,override=None,initial_regs=None,fail_io=None,stuck=None,clock_model=None):
 d=next(Path('extracted/uefi').glob(name+'*.dump/**/*DFD5316F*/body.bin')).read_bytes()
 base=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(base,0x60000)
 u.mem_write(base,d)
 pos,size=unpack_from('<II',d,unpack_from('<I',d,60)[0]+176)
 end=pos+size
 while pos<end:
  page,n=unpack_from('<II',d,pos)
  assert n>=8
  for i in range(pos+8,pos+n,2):
   x=unpack_from('<H',d,i)[0]
   if x>>12==10:
    p=page+(x&4095)
    u.mem_write(base+p,pack('<Q',base+unpack_from('<Q',d,p)[0]))
  pos+=n
 u.mem_write(base+glob,pack('<Q',0x120000))
 u.mem_write(0x110000,rom)
 u.mem_write(0x120048,pack('<QQ',0x110000,0x120000))
 u.mem_write(0x120020,pack('<Q',0x132000))
 u.mem_write(0x120068,pack('<I',0x40000))
 u.mem_write(0x1200dc,b'\x03')
 u.mem_write(0x132010,pack('<QQ',0x131000,0x131001))
 u.mem_write(0x131000,b'\xc3\xc3')
 u.reg_write(UC_X86_REG_RSP,0x150008)
 u.mem_write(0x150008,pack('<Q',0x155000))
 u.reg_write(UC_X86_REG_RCX,0x130000)
 u.reg_write(UC_X86_REG_RDX,cmd)
 if cmd==6:u.mem_write(0x130000,pack('<I',2))
 regs={0x37a0:0x40000,0x14c:gate,0x15c:50,0x378c:mib,0x5f9c8:10000}
 if initial_regs is not None:regs.update(initial_regs)
 if payload is not None:
  assert len(payload)==2048
  addr=0x80000000+(mib<<20)-2048
  for i in range(0,2048,4):regs[addr+i]=unpack_from('<I',payload,i)[0]
 native=cmd<0
 old=name=='4700s-c03'
 endpc=0x155000
 params=[]
 if native:
  endpc=base+(0x6f7c if old else 0x4df5)
  if cmd<=-2:endpc=base+(0x2900 if old else 0x2971)
  start=0x2883 if old else 0x2916
  u.mem_write(0x120048,bytes(16))
  u.mem_write(0x120060,pack('<Q',0x110000))
  u.mem_write(0x120068,bytes(4))
  for r,v in [(UC_X86_REG_RSI,0x120000),(UC_X86_REG_R13,0 if old else 2),(UC_X86_REG_R15,2 if old else 0),(UC_X86_REG_RBP,0x150000),(UC_X86_REG_RSP,0x14ffa0),(UC_X86_REG_R11,0x134000),(UC_X86_REG_RCX,0)]:u.reg_write(r,v)
 tables=[];io=[]
 def read(p,n=8):return int.from_bytes(u.mem_read(p,n),'little')
 def hook(u,a,n,_):
  if native and a-base==entry:
   params.append((u.reg_read(UC_X86_REG_EDX),read(u.reg_read(UC_X86_REG_RCX))))
  if native and a-base in ((0x6eca,0x6f2b) if old else (0x4d4e,0x4daf)):
   if u.reg_read(UC_X86_REG_RDX if old else UC_X86_REG_RCX)==0x2ff4:u.reg_write(UC_X86_REG_RAX,0x136000)
   else:
    assert u.reg_read(UC_X86_REG_R8)==68
    u.mem_write(u.reg_read(UC_X86_REG_RCX),bytes(68))
   u.reg_write(UC_X86_REG_RIP,a+n)
  elif a-base==alloc:
   tables.append(u.reg_read(UC_X86_REG_RDI))
   u.reg_write(UC_X86_REG_RAX,0x140000+512*len(tables))
   u.reg_write(UC_X86_REG_RIP,a+n)
  elif a-base==free:u.reg_write(UC_X86_REG_RIP,a+n)
  elif a in (0x131000,0x131001):
   p=read(u.reg_read(UC_X86_REG_RSP)+48)
   r=u.reg_read(UC_X86_REG_R9)
   if r in (4,0x34):r=regs[r-4]
   if cmd<=-2 and r==0x3b108:
    regs[r]=clock_model(tables,io) if clock_model else (regs.get(r,0)+10000)&0xffffffff
   if a==0x131000 and override is not None and len(io)==override[0]:
    assert r==override[1]
    u.mem_write(p,pack("<I",override[2]))
    io.append((0,r,override[2]))
    u.reg_write(UC_X86_REG_RAX,0)
    return
   if fail_io and fail_io(a&1,r):
    io.append((a&1,r,read(p,4)))
    u.reg_write(UC_X86_REG_RAX,0x8000000000000007)  # EFI_DEVICE_ERROR, untouched buffer
    return
   if (cmd==-3 and 0xa000<=r<0xb000) or (stuck and r in stuck):
    if a==0x131000:u.mem_write(p,bytes([255])*4)
    io.append((a&1,r,read(p,4)))
    u.reg_write(UC_X86_REG_RAX,0)
    return
   if a==0x131001:regs[r]=read(p,4)
   else:u.mem_write(p,pack('<I',regs.get(r,0)))
   io.append((a&1,r,read(p,4)))
   u.reg_write(UC_X86_REG_RAX,0)
 u.hook_add(UC_HOOK_CODE,hook)
 try:u.emu_start(base+(start if native else entry),endpc,count=500000)
 finally:print(name,cmd,gate,hex(u.reg_read(UC_X86_REG_RIP)),tables,len(io),hex(read(0x130000,4)))
 assert u.reg_read(UC_X86_REG_RIP)==endpc
 if native:
  if cmd<=-2:
   print("post",read(0x11958a,1),u.reg_read(UC_X86_REG_AL),sum(1 for w,r,v in io if not w and 0xa000<=r<0xb000))
   if payload is not None:return io,bytes(u.mem_read(0x110000,len(rom)))
   return tables,io,read(0x11958a,1),u.reg_read(UC_X86_REG_AL)
  print(params,io[:6])
  return tables,io,params
 return tables,io,read(0x130000,4)
if __name__=='__main__':
 for cmd,gate in [(6,0),(0,0),(0,512),(-1,0),(-1,512)]:
  a=run('4700s-c03',0x7cd4,0xe768,0xb998,0xba22,cmd,gate)
  b=run('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655,cmd,gate)
  print('same',a==b)
  assert a==b and a[1]
  if cmd==-1:
   assert a[2]==[(6,2),(0,20000+(20000<<32))]
   assert len(a[1])==(6 if gate else 299) and (22 in a[0])==bool(not gate)
 for cmd in (-2,-3):
  for gate in (0,512):
   a=run('4700s-c03',0x7cd4,0xe768,0xb998,0xba22,cmd,gate)
   b=run('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655,cmd,gate)
   print('post same',a==b,next(((i,x,y) for i,(x,y) in enumerate(zip(a[1],b[1])) if x!=y),None))
   k=6 if gate else 299
   for t,io,flag,status in (a,b):
    assert flag==status==1
    gc=[v for w,r,v in io if not w and 0xa000<=r<0xb000]
    assert len(gc)==(0 if gate else 12)
    if cmd==-3:assert all(v==0xffffffff for v in gc)
   print('size reads',[(i,x) for i,x in enumerate(a[1]) if x[1]==0x378c],[(i,x) for i,x in enumerate(b[1]) if x[1]==0x378c])
   print('other equal',[x for x in a[1] if x[1]!=0x378c]==[x for x in b[1] if x[1]!=0x378c])
   from difflib import SequenceMatcher
   for op,i,j,l,m in SequenceMatcher(None,a[1],b[1],autojunk=False).get_opcodes():
    if op!='equal':print(op,i,j,l,m,a[1][i:min(i+2,j)],b[1][l:min(l+2,m)])
   x=a[1]
   assert b[1]==x[:k]+x[k+69:k+70]+x[k+71:k+74]+x[k:k+69]+x[k+70:k+71]+x[k+74:]
   print('moved',[(w,hex(r),hex(v)) for w,r,v in b[1][k:k+4]],'crossed',x[k+70])
