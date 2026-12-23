"""Compiled GART route with synthetic VRAM BO, device and function table."""
from donor_wc_replay import *
from unicorn import UC_HOOK_CODE
assert '000000000003af08 R_X86_64_64       .text+0x00000000000ef2e0' in rel
assert 0x3b420-0x540+0x28==0x3af08 and 0xef2e0+0x2d280==0x11c560
Path('disassembly/donor-gart-route.asm').write_text(''.join(obj('-dr',f'--start-address={a}',f'--stop-address={b}') for a,b in [(0x118f00,0x118f22),(0x8bdb0,0x8befa),(0x4cc30,0x4cc9e),(0x11a680,0x11a6c0)]))
bo,res,table=0x340000,0x341000,0x342000
put(dev+0x31e0,bo);put(bo+0x1c8,dev+0xee00);put(bo+0x1e8,res)
put(res+0x10,2);put(dev+0x2d08,table);put(table+0x28,0x11c560)
def stop(u,a,n,d):
 if a in (0x11c595,0x11c62e):u.emu_stop()
u.hook_add(UC_HOOK_CODE,stop)
for name,row in capt.items():
 base=(int(row['0xa600'],16)&0xffffff)<<24
 offset=int(row['0xa5ac'],16)<<24
 put(dev+0xc38,base);put(dev+0xe4f0,offset)
 for hub,cache in [(h,c) for h in (0x118f05,0x11a685) for c in (0,2)]:
  put(res+0x2c,cache)
  u.reg_write(UC_X86_REG_RSP,0x380000);u.reg_write(UC_X86_REG_RDI,dev)
  run(hub,hub+11)
  assert u.reg_read(UC_X86_REG_RDI)==bo
  # modern ASIC branch, omitting stack guard and fentry
  u.reg_write(UC_X86_REG_RSP,0x37ffd8)
  run(0x8beb2,0x8bec8)
  u.reg_write(UC_X86_REG_RSP,u.reg_read(UC_X86_REG_RSP)-8)
  run(0x8bdb9,0x8bdf9)
  u.reg_write(UC_X86_REG_RAX,base+4096) # BO offset fixture
  run(0x8bdfe,0x8be13);run(0x4cc39,0x4cc99)
  flags=u.reg_read(UC_X86_REG_RAX)
  assert flags==(5 if cache==2 else 1)
  run(0x8be18,0x8be51)
  assert u.reg_read(UC_X86_REG_RAX)==0x11c560 and u.reg_read(UC_X86_REG_RDI)==dev
  run(0x11c569,0x11c5fd);run(0x8d629,0x8d63a)
  u.emu_start(0x11c602,0,count=60)
  end=u.reg_read(UC_X86_REG_RIP)
  assert end==(0x11c62e if name=='0x13fd' else 0x11c595)
  print(name,hex(hub),'VRAM flags',flags,'level',hex(u.reg_read(UC_X86_REG_R8D)),'stop',hex(end))
