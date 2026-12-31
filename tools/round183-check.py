import re,sys
from pathlib import Path
def verify(s):
    s=re.sub(r"=0x0(?=\s|$)", "=0", s)
    if re.search(r'WARNING:|BUG:|Oops:|stop unconfirmed|page fault|hardware fence pending|queue not drained|MODE1 reset',s):
        raise ValueError('kernel error or incomplete teardown')
    required=[
        r"kgq183 initial=(?:0|0x1) cleared=0/0 polls=[0-9]+",
        r'kgq181 pre active=0 mapped=0 .*fault=0 ',
        r'kgq181 map=1 marker=0x1810aa01 ',
        r'kgq181 halted active=0x1 mapped=0x1 .*vm=0 .*fault=0 ',
        r'ring77 after-first rc=0 scratch=0xdeadbeef ',
        r'kgq181 started active=0x1 mapped=0x1 .*vm=0 .*fault=0 ',
        r'kgq181 start=0 scratch=0xdeadbeef check=0',
        r'kgq181 fence active=0x1 mapped=0x1 .*vm=0 .*fault=0 ',
        r'kgq181 fence=0x1810f00d polls=\d+ rc=0',
        r'kgq181 map=0 marker=0x1810aa02 ',
        r'kgq181 unmapped active=0 mapped=0 .*fault=0 ',
        r'kgq181 unmap=0 check=0 halt=0 uncertain=0 result=0',
        r'kgq181 completed=0 uncertain=0',
        r'kcq93 after-kgq queue=1.0.0 active=0x1 .*err=0 fault=0',
        r'native176 register=0 accel=1',
    ]
    for pattern in required:
        match=re.search(pattern,s)
        if not match:raise ValueError('missing or out of order '+pattern)
        s=s[match.end():]
if __name__=='__main__':
    verify(Path(sys.argv[1]).read_text())
    print('KGQ mapping, scratch, clear-state fence, unmap and KCQ recheck passed')
