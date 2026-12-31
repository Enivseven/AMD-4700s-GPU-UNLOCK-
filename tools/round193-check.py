import re,sys
from pathlib import Path
def verify(s):
    s=re.sub(r"=0x0(?=\s|$)", "=0", s)
    if re.search(r'WARNING:|BUG:|Oops:|stop unconfirmed|page fault|hardware fence pending|queue not drained|MODE1 reset|kgq181 unmap=|kgq181 map=0',s):
        raise ValueError('kernel error or incomplete teardown')
    required=[
        'gfx187 validated offset=512 code=262144 jt=128/96/128',
        r'local PFP verified addr=0x46[0-9a-f]{7} bytes=263168 io=[01]',
        r'local CE verified addr=0x46[0-9a-f]{7} bytes=263040 io=[01]',
        r'local ME verified addr=0x46[0-9a-f]{7} bytes=263168 io=[01]',
        'jt87 PFP addr=0x94 restored=0x94 select_failed=0 samples=4 matches=4 zero=0 ones=0',
        'jt87 CE addr=0x25 restored=0x25 select_failed=0 samples=4 matches=4 zero=0 ones=0',
        'jt87 ME addr=0x63 restored=0x63 select_failed=0 samples=4 matches=4 zero=0 ones=0',

        *[rf'wake132 bank={i} cc=0xffe00000 spi=0x1f aon=0x1f' for i in range(4)],
        r'wake132 mode=913 pg=0x800008 lb=0x1f max=0x14 rc=0',
        r'kcq93 after-wake193 queue=1.0.0 active=0x1 .*err=0 fault=0',
        r'wgp193 policy=913 rc=0',
        r"kgq183 initial=(?:0|0x1) cleared=(?:0x)?0/(?:0x)?0 polls=[0-9]+",
        r'kgq181 pre active=0 mapped=0 .*fault=0 ',
        r'kgq181 map=1 marker=0x1810aa01 ',
        r'kgq185 halted active=1 mapped=[01] vm=0 rp=0 wp=0 wh=0 dq=0 fault=0 check=0\b',
        r'kgq181 unhalted active=0x1 mapped=(?:0|0x1) .*vm=0 .*fault=0 ',
        r'gfx188 local=2 rb=',
        r'ring77 after-first rc=0 scratch=0xdeadbeef ',
        r'kgq181 started active=0x1 mapped=(?:0|0x1) .*vm=0 .*fault=0 ',
        r'kgq181 start=0 scratch=0xdeadbeef check=0',
        r'kgq181 fence active=0x1 mapped=(?:0|0x1) .*vm=0 .*fault=0 ',
        r'kgq181 fence=0x1810f00d polls=\d+ rc=0',
        r'kgq181 ib184 active=0x1 mapped=(?:0|0x1) .*vm=0 .*fault=0 ',
        r'ib184 data=0x1840babe fence=0x1840f00d guard=0x1840face irq=1 rc=0\b',
        r'ib184 int=(0(?:x[0-9a-f]+)?)/0x[0-9a-f]+/\1 put=0 rc=0\b',
        r'kgq181 completed=0 uncertain=0',
        r'kcq93 after-kgq queue=1.0.0 active=0x1 .*err=0 fault=0',
        r'gfx190 ops=0 no_sched=0 no_user=0 ready=0 depth=[1-9]\d* fence=1 irq=1',
        r'gfx190 scheduler and IRQ rc=0',
        r'gfx189 ready gfx[^ ]* seq=\d+',
        r'native177 ready [^ ]+ seq=\d+',
        r'native176 register=0 accel=1',
    ]
    for pattern in required:
        match=re.search(pattern,s)
        if not match:raise ValueError('missing or out of order '+pattern)
        s=s[match.end():]
if __name__=='__main__':
    verify(Path(sys.argv[1]).read_text())
    print('KGQ descriptor, scratch, clear-state fence, graphics IB and IRQ, KGQ retention and KCQ recheck passed')
