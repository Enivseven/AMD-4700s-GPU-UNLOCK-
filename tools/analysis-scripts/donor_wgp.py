"""Compiled GFX10 inactive masks, pair expansion and CU count. No hardware."""
from donor_wc_replay import *
from collections import Counter
a,b=0x1b1860,0x1b200c
o=0x36a08+a-0x2d280
u.mem_write(a,d[o:o+b-a])
Path('disassembly/donor-wgp.asm').write_text(obj('-dr',f'--start-address={a}',f'--stop-address={b}'))
put(dev+0x166b0,10)
def replay(x,y):
 u.reg_write(UC_X86_REG_RSP,0x380000)
 u.reg_write(UC_X86_REG_RDI,dev)
 run(0x1b1865,0x1b18c0)
 assert u.reg_read(UC_X86_REG_ESI)==0x226f
 u.reg_write(UC_X86_REG_EAX,x)
 run(0x1b18c5,0x1b18f7)
 assert u.reg_read(UC_X86_REG_ESI)==0x2270
 u.reg_write(UC_X86_REG_EAX,y)
 run(0x1b18fc,0x1b190e)
 active=u.reg_read(UC_X86_REG_EAX)
 u.reg_write(UC_X86_REG_EBP,1);u.reg_write(UC_X86_REG_EBX,0)
 u.emu_start(0x1b1d7d,0x1b1dbf,count=300)
 assert u.reg_read(UC_X86_REG_RIP)==0x1b1dbf
 bits=u.reg_read(UC_X86_REG_EBX)
 u.reg_write(UC_X86_REG_R14,dev);put(0x380028,0)
 u.emu_start(0x1b1deb,0x1b1e3f,count=200)
 assert u.reg_read(UC_X86_REG_RIP)==0x1b1e3f
 n=int.from_bytes(u.mem_read(0x380028,4),'little')
 assert active==(~((x|y)>>16)&31) and bits==sum(3<<(2*i) for i in range(5) if active>>i&1)
 assert n==bits.bit_count()==2*active.bit_count()
 return bits,n
cases=Counter(replay(x<<16,y<<16) for x in range(32) for y in range(32))
assert cases[63,6]==9 and cases[0,0]==243
print('1024 pairs, multiplicity by CU count',{n:sum(v for (_,k),v in cases.items() if k==n) for n in range(0,11,2)})
for x,y in [(0,0),(65535,65535),(0xffffffff,0),(0,0xffffffff),(0xffffffff,0xffffffff),(0x180000,0),(0,0x180000)]:
 bits,n=replay(x,y)
 print(hex(x),hex(y),'bitmap',hex(bits),'CUs per array',n,'four identical arrays',4*n)
