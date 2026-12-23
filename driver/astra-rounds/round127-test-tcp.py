from pathlib import Path
exec(Path('round127-tcp.py').read_text().split("if __name__")[0])
for phase in ('post','error'):
    rows=[f'4700S prime: tcp127 target=123 phase={p} se={se} sa={sa} inst={i} tcp=0x1 l0=0 credit=0x20 cntl=0 l0cfg=0,0 gl1c=0 gcrd_disable=0 inv_disable=0' for p,se,sa,i in itertools.product(('pre',phase),range(2),range(2),range(2))]
    rows[-1]=rows[-1].replace('tcp=0x1','tcp=0x2')
    compare('\n'.join(rows),123,phase)
    for bad in (rows[:-1],rows+rows[:1],[r.replace('target=123','target=122') for r in rows], [r.replace('l0cfg=0,0','l0cfg=0') for r in rows]):
        try:compare('\n'.join(bad),123,phase)
        except AssertionError:continue
        raise RuntimeError('invalid capture accepted')
print('PASS paired success/error and eight negative tests')
