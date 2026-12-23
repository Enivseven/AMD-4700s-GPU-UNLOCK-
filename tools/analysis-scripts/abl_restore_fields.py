"""Offline replay of ABL4 record-to-context loop, with logging calls omitted."""
from pathlib import Path
from hashlib import sha256
import zlib
from struct import pack
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
from unicorn import *
from unicorn.arm_const import *
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
root=Path('extracted/psp')
ref=(root/'abl-all-full/4700s-c0a-abl4.bin').read_bytes()
seen=set()
maps=[]
for p in sorted(root.glob('*/ABL4~*')):
 d=zlib.decompress(p.read_bytes()[256:])
 h=sha256(d).hexdigest()
 if h in seen:continue
 seen.add(h)
 start=d.index(ref[0xf75e:0xf772])
 end=d.index(ref[0xf98a:0xf99c])+18
 assert end-start==0x23e
 b=0x10000
 calls={i.address:i.op_str for i in md.disasm(d[start:end],b+start) if i.mnemonic=='bl'}
 assert len(set(calls.values()))==1
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(b,0x60000)
 u.mem_write(b,d)
 src=0x40000
 ctx=0x50000
 u.mem_write(0x30028,pack('<I',ctx))
 u.reg_write(UC_ARM_REG_R4,0x30000)
 u.reg_write(UC_ARM_REG_R10,src)
 u.reg_write(UC_ARM_REG_SP,0x60000)
 reads=set()
 writes=set()
 def mem(u,t,a,n,v,_):
  if t==UC_MEM_READ and src<=a<src+0x1000:reads.update(range(a-src,a-src+n))
  if t==UC_MEM_WRITE and ctx<=a<ctx+0x1000:writes.update(range(a-ctx,a-ctx+n))
 def step(u,a,n,_):
  if a in calls:u.reg_write(UC_ARM_REG_PC,(a+n)|1)
 u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,mem)
 u.hook_add(UC_HOOK_CODE,step)
 for mode in (0,6):
  row=bytearray((i%251 for i in range(0x764)))
  row[0x4e:0x50]=pack('<H',mode)
  u.mem_write(src,bytes(row))
  u.mem_write(ctx,b'\xa5'*4096)
  u.reg_write(UC_ARM_REG_R8,0)
  u.emu_start((b+start)|1,b+end+10,count=100000)
  assert u.reg_read(UC_ARM_REG_PC)==b+end+10
  result=bytes(u.mem_read(ctx,4096))
  if mode==0:baseline=result
  else:assert result==baseline
 print(p.parent.name,hex(start),len(reads),hex(min(reads)),hex(max(reads)),len(writes),hex(min(writes)),hex(max(writes)),sha256(result).hexdigest()[:16])
 assert min(reads)>=0x60 and max(reads)<len(row) and 0x790 not in writes
 maps.append((reads,writes,result))
assert all(x==maps[0] for x in maps)
assert result[0x34:0x734]==row[0x60:0x760]
# C0A path selection only. Empty channel list. Stub all external I/O.
for mode in (0,1,2,6):
 for strap in (0,128):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
  u.mem_map(0x50000,0x50000)
  base=0x57100
  u.mem_write(base,ref)
  u.reg_write(UC_ARM_REG_R4,0x80000)
  u.reg_write(UC_ARM_REG_SP,0x90000)
  u.mem_write(0x90554,pack('<I',mode))
  calls=[]
  def branch(u,a,n,_):
   pc=a-base
   if pc in (0xf708,0xb6ca):u.emu_stop()
   if pc in (0x20f0,0x9d44,0x9e2c):
    calls.append(pc)
    u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
   elif pc==0x933a:
    sp=u.reg_read(UC_ARM_REG_SP)
    assert bytes(u.mem_read(sp,4))==pack('<I',0xfed80100)
    u.mem_write(sp+20,pack('<I',strap))
    u.reg_write(UC_ARM_REG_PC,(a+2)|1)
  u.hook_add(UC_HOOK_CODE,branch)
  u.emu_start(base+0xae87,base+len(ref),count=2000)
  dest=u.reg_read(UC_ARM_REG_PC)-base
  print('mode',mode,'strap',strap,'destination',hex(dest),'request pairs',calls.count(0x9d44),calls.count(0x9e2c))
  assert dest==(0xf708 if mode==2 else 0xb6ca)
  assert calls.count(0x9d44)==calls.count(0x9e2c)==(8 if mode==2 and strap else 0)
