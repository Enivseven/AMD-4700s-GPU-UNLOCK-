"""Join Robin5 Fabric PEI's lookup to the provider's actual dispatch and serializer."""
from p5_setup_pcd import *
import struct
r=next(root.glob('Robin5*.dump'))
u=Uc(UC_ARCH_X86,UC_MODE_32)
u.mem_map(0x9e00000,0x100000)
u.mem_map(0x10000,0x60000)
def put(a,x):u.mem_write(a,pack('<I',x))
def get(a):return int.from_bytes(u.mem_read(a,4),'little')
def load(m):
 d=next(r.glob('**/*'+m+'/*TE image section/body.bin')).read_bytes()
 b=unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 u.mem_write(b,d)
 return b
f=load('AmdFabricAriPei')
c=load('CbsBasePei')
desc=0x9ecdf60
assert get(get(desc+8))==c+0xc0
put(0x20000,0x21000)
def hook(u,a,n,_):
 sp=u.reg_read(UC_X86_REG_ESP)
 fp=u.reg_read(UC_X86_REG_EBP)
 ret=0
 if a==f+0x1bbe:
  if cached:put(fp-8,0x50000)
  else:ret=1
 elif a==f+0x1c07:
  assert get(get(sp))==5637+104
  put(fp-0x17,0x50000)
 elif a==f+0x352e:ret=0x20000
 elif a==f+0x39f4:
  assert u.mem_read(get(sp+4),16)==u.mem_read(get(desc+4),16)
  put(get(sp+16),get(desc+8))
 elif a==c+0xc9:
  assert get(fp+16)==0xfffffffe
  calls.append(get(get(get(fp+12)+4)))
  put(fp-8,0x840f00);put(fp-4,0)
  u.mem_write(fp-0x8c8,bytes(data))
  u.reg_write(UC_X86_REG_EIP,c+0x20a)
  return
 elif a==f+0x1cd2:
  visited.append(u.reg_read(UC_X86_REG_AX))
  return
 else:raise AssertionError(hex(a))
 u.reg_write(UC_X86_REG_EAX,ret)
 u.reg_write(UC_X86_REG_EIP,a+n)
for a in [f+x for x in [0x1bbe,0x1c07,0x352e,0x39f4,0x1c18,0x1c44,0x1c5b,0x1c71,0x1cd2]]+[c+0xc9]:
 u.hook_add(UC_HOOK_CODE,hook,begin=a,end=a)
for mode in (0,1,15):
 data=bytearray(fallback);data[0x6a4]=mode
 for cached,key in [(False,0x10ff),(True,0x1104),(True,0x1332),(True,0xfffe)]:
  if not cached:u.mem_write(0x50000,bytes(6000))
  else:data[0x6a4]=1 if mode==0 else 0
  visited=[];calls=[]
  u.mem_write(0x40000,pack('<II',0x10000,key))
  u.reg_write(UC_X86_REG_ESP,0x40000)
  u.reg_write(UC_X86_REG_EDI,0x30000)
  u.emu_start(f+0x1ba4,0x10000,count=150000)
  assert u.reg_read(UC_X86_REG_EIP)==0x10000
  status=u.reg_read(UC_X86_REG_EAX)
  value=int.from_bytes(u.mem_read(0x30000,8),'little')
  print(mode,hex(key),cached,len(visited),status,value,calls,flush=True)
  assert status==int(key==0xfffe)
  assert calls==([] if cached else [0,0x50000])
  if key==0x1332:assert value==mode
