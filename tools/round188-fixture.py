from pathlib import Path
import runpy
verify=runpy.run_path('round188-check.py')['verify']
s="""gfx187 validated offset=512 code=262144 jt=128/96/128
local PFP verified addr=0x46fd80000 bytes=263168 io=1
local CE verified addr=0x46fd30000 bytes=263040 io=1
local ME verified addr=0x46fce0000 bytes=263168 io=1
jt87 PFP addr=0x94 restored=0x94 select_failed=0 samples=4 matches=4 zero=0 ones=0
jt87 CE addr=0x25 restored=0x25 select_failed=0 samples=4 matches=4 zero=0 ones=0
jt87 ME addr=0x63 restored=0x63 select_failed=0 samples=4 matches=4 zero=0 ones=0
kgq183 initial=0x1 cleared=0x0/0x0 polls=0
kgq181 pre active=0x0 mapped=0x0 base=0x0:0x0 vm=0x0 rp=0x0 wp=0x0 sw=0x0 fault=0x0 polls=0
kgq181 map=1 marker=0x1810aa01 polls=1
kgq185 halted active=1 mapped=0 vm=0 rp=0 wp=0 wh=0 dq=0 fault=0 check=0
kgq181 unhalted active=0x1 mapped=0x1 base=0x0:0x64 vm=0x0 rp=0x0 wp=0x0 sw=0x0 fault=0x0 polls=0
gfx188 local=2 rb=0x80a
ring77 after-first rc=0 scratch=0xdeadbeef sw=0x100
kgq181 started active=0x1 mapped=0x1 base=0x0:0x64 vm=0x0 rp=0x100 wp=0x200 sw=0x200 fault=0x0 polls=0
kgq181 start=0 scratch=0xdeadbeef check=0
kgq181 fence active=0x1 mapped=0x1 base=0x0:0x64 vm=0x0 rp=0x300 wp=0x300 sw=0x300 fault=0x0 polls=0
kgq181 fence=0x1810f00d polls=2 rc=0
kgq181 ib184 active=0x1 mapped=0x1 base=0x0:0x64 vm=0x0 rp=0x400 wp=0x400 sw=0x400 fault=0x0 polls=0
ib184 data=0x1840babe fence=0x1840f00d guard=0x1840face irq=1 rc=0
ib184 int=0/0x4000000/0 put=0 rc=0
kgq181 map=0 marker=0x1810aa02 polls=2
kgq181 unmapped active=0x0 mapped=0x0 base=0x0:0x64 vm=0x0 rp=0x300 wp=0x300 sw=0x300 fault=0x0 polls=0
kgq181 unmap=0 check=0 halt=0 uncertain=0 result=0
kgq181 completed=0 uncertain=0
kcq93 after-kgq queue=1.0.0 active=0x1 base=0x64b0 vmid=0x700 db=0xe0000018 rptr=0x200 wptr=0xa00 sw=0xa00 err=0x0 fault=0x0
native176 register=0 accel=1
"""
verify(s)
verify(s.replace("mapped=0x1","mapped=0x0"))
verify(s.replace("halted active=1 mapped=0","halted active=1 mapped=1"))
for broken in [s.replace(a,b) for a,b in [("local=2","local=0"),("263040","263168"),("0x46fd80000","0x400000"),("matches=4","matches=3"),("unmapped active=0x0 mapped=0x0","unmapped active=0x0 mapped=0x1"),("unhalted active=0x1","unhalted active=0x0"),("unhalted active=0x1 mapped=0x1","unhalted active=0x1 mapped=0x2"),("dq=0","dq=1"),("check=0","check=-5"),("irq=1","irq=0"),("1840face","1840facf"),("1840babe","1840f00d"),("0/0x4000000/0","0/0x4000000/0x1"),("put=0","put=-1"),("1840f00d","1840babe")]]+[s.replace(line,'') for line in s.splitlines()]+[s+'WARNING:',s.replace('fault=0x0','fault=0x1'),s.replace('0x1810f00d','0xdeadbeef')]:
    try:verify(broken)
    except ValueError:continue
    raise AssertionError('false pass')
print('Synthetic only: success, missing stages, warning, fault and stale marker checked')
