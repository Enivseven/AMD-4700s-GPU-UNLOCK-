"""Offline donor PDE validation. Stop before BUG_ON or further translation."""
from donor_wc_replay import *
from unicorn import UC_HOOK_CODE
asm=obj('-dr','--start-address=0x11c560','--stop-address=0x11c63d')
assert 'amdgpu_gmc_vram_mc2pa' in asm and 'ud2' in asm
Path('disassembly/donor-pde.asm').write_text(asm)
def stop(u,addr,size,data):
 if addr in (0x11c595,0x11c62e):u.emu_stop()
u.hook_add(UC_HOOK_CODE,stop)
def test(base,offset,delta,flags):
 put(dev+0xc38,base);put(dev+0xe4f0,offset)
 put(0x340000,base+delta);put(0x340008,flags)
 for r,v in [(UC_X86_REG_RSP,0x380000),(UC_X86_REG_RDI,dev),(UC_X86_REG_RSI,2),(UC_X86_REG_RDX,0x340000),(UC_X86_REG_RCX,0x340008)]:u.reg_write(r,v)
 pc=0x11c569
 if not flags:
  run(pc,0x11c5fd);run(0x8d629,0x8d63a);pc=0x11c602
 u.emu_start(pc,0,count=60)
 end=u.reg_read(UC_X86_REG_RIP)
 addr=int.from_bytes(u.mem_read(0x340000,8),'little')
 assert addr==(base if flags else offset)+delta
 assert end==(0x11c62e if addr&0xffff00000000003f else 0x11c595)
 return end==0x11c595
for name,row in capt.items():
 size=int(row['0x378c'],16)<<20
 base=(int(row['0xa600'],16)&0xffffff)<<24
 offset=int(row['0xa5ac'],16)<<24
 mm=int(row['0x6a15c'],16)<<24
 for label,b,o in [('GC',base,offset),('offset only',base,mm),('base only',0,offset),('both hypothetical',0,mm)]:
  deltas=[0,4096,2**24-4096,2**24,size-4096,1]
  print(name,label,'first, second, before 16MiB, 16MiB, last page, misaligned', ['pass' if test(b,o,d,0) else 'guard' for d in deltas])
 for f in [2,1<<54]:
  assert test(0,offset,4096,f) and not test(0,offset,1,f)
