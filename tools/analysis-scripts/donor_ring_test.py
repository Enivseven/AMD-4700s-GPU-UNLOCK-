"""Offline compiled CP test with simulated register returns, no GPU access."""
from donor_wc_replay import *
from unicorn import UC_HOOK_CODE
a,b=0x1b6610,0x1b67b9
o=0x36a08+a-0x2d280
u.mem_write(a,d[o:o+b-a])
Path('disassembly/donor-ring-test.asm').write_text(obj('-dr',f'--start-address={a}',f'--stop-address={b}'))
ring=0x345000
put(0x310004,0xa000);put(ring,dev);put(ring+0x1b0,0x350000)
put(ring+0x200,255);put(ring+0x208,255);put(dev+0x6a0,4)
def intercept(u,pc,size,data):
 if pc in (0x1b6778,0x1b6790):u.emu_stop();return
 if pc==0x1b6646:
  assert u.reg_read(UC_X86_REG_ESI)==0xc040 and u.reg_read(UC_X86_REG_EDX)==0xcafedead
 elif pc==0x1b6653:u.reg_write(UC_X86_REG_EAX,0)
 elif pc==0x1b670f:
  assert struct.unpack('<III',u.mem_read(0x350000,12))==(0xc0017900,64,0xdeadbeef)
 elif pc==0x1b673d:
  assert u.reg_read(UC_X86_REG_ESI)==0xc040
  u.reg_write(UC_X86_REG_EAX,reads.pop(0))
 elif pc!=0x1b6728:return
 u.reg_write(UC_X86_REG_RIP,pc+5)
u.hook_add(UC_HOOK_CODE,intercept)
for pattern in ([0xffffffff]*4,[0]*4,[0xcafedead]*4,[0xcafedead]*3+[0xdeadbeef],[0xdeadbeef]*4):
 reads=pattern.copy()
 put(ring+0x1d8,0);put(ring+0x1f0,3)
 u.reg_write(UC_X86_REG_RSP,0x380000);u.reg_write(UC_X86_REG_RDI,ring)
 u.emu_start(0x1b6619,0,count=400)
 assert u.reg_read(UC_X86_REG_RIP) in (0x1b6778,0x1b6790)
 rc=struct.unpack('<i',struct.pack('<I',u.reg_read(UC_X86_REG_EAX)))[0]
 assert rc==(0 if 0xdeadbeef in pattern else -110)
 print('scratch byte 0x30100',list(map(hex,pattern)),'polls',4-len(reads),'rc',rc)
