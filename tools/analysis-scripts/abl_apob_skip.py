"""Offline branch destinations and log strings for ABL4 output staging."""
from pathlib import Path
from struct import unpack_from,pack
from hashlib import sha256
import zlib
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
root=Path('extracted/psp')
ref=(root/'abl-all-full/4700s-c0a-abl4.bin').read_bytes()
seen=set()
for f in sorted(root.glob('*/ABL4~*')):
 d=zlib.decompress(f.read_bytes()[256:])
 h=sha256(d).hexdigest()
 if h in seen:continue
 seen.add(h)
 loc=d.index(ref[0xfcb8:0xfcf8])-46
 assert d[loc:loc+12]==ref[0xfc8a:0xfc96]
 flag=unpack_from('<I',d,((loc+4)&~3)+0x348)[0]
 base=unpack_from('<I',d,loc+0x59a)[0]-d.index(b'Memory Init Error detected')
 assert base in (0x56100,0x57100)
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x50000,0x40000)
 u.mem_write(base,d)
 out=[]
 def hook(u,a,n,_):
  if a==base+loc+12:
   out.append('allocate')
   u.emu_stop()
  elif a==base+loc+0x30c:
   ptr=u.reg_read(UC_ARM_REG_R2)
   out.append(bytes(u.mem_read(ptr,100)).split(b'\0')[0].strip().decode())
   u.emu_stop()
 u.hook_add(UC_HOOK_CODE,hook)
 for i in range(11):
  u.mem_write(flag,pack('<I',i))
  u.emu_start((base+loc)|1,base+len(d),count=25)
  assert len(out)==i+1
  assert out[-1].startswith({7:'Memory Init Error',9:'Memory Init FATAL Error'}.get(i,'allocate'))
 print(f.parent.name,hex(base),hex(loc),hex(flag),out[7],out[9])
print('tests',11*len(seen))
# C0A caller after earlier SVC response, through the callee's first decision.
base=0x57100
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x50000,0x50000)
u.mem_write(base,ref)
def step(u,a,n,_):
 if a-base in (0xdbb2,0xfc86):u.reg_write(UC_ARM_REG_PC,(a+n)|1)
 if a-base in (0xdbbc,0xfc96,0xfd7c,0xfd7e):u.emu_stop()
u.hook_add(UC_HOOK_CODE,step)
for mode in (0,1,2,6,7,9):
 for status in (0,6,7,9):
  u.reg_write(UC_ARM_REG_SP,0x90000)
  u.mem_write(0x90554,pack('<I',mode))
  u.mem_write(0x6c7fc,pack('<I',status))
  u.emu_start(base+0xdba5,base+len(ref),count=50)
  dest=u.reg_read(UC_ARM_REG_PC)-base
  assert dest==(0xdbbc if mode==2 else {9:0xfd7c,7:0xfd7e}.get(status,0xfc96))
  print(mode,status,hex(dest))
