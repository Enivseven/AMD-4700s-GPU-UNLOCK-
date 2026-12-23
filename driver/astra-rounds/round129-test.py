from pathlib import Path as P
import contextlib,io
exec(P('round127-test.py').read_text().replace('round127-build-dir','round129-build-dir'))
verify(P('round128-run.log').read_text())
verify(P('round128-target-62.log').read_text(),62)
try:verify(P('round128-target-64.log').read_text(),64)
except AssertionError:print('PASS rejected stalled empty shader')
else:raise RuntimeError()
exec(P('round129-pair.py').read_text().split('if __name__')[0])
views=''.join(f'spi129 trial={tr} se={se} sa={sa} cc=0xffe00000 user=0 reserve=0/0/0/0 count1=0\n' for tr,se,sa in itertools.product(range(2),repeat=3))
with contextlib.redirect_stdout(io.StringIO()):
 for t in range(42,242):
    idx=(t-42)%40
    mask=3<<((idx%10 & ~1)+((idx//10)%2)*16)
    s=f'pair129 target={t} se={idx//20} mask={mask:#x}\n'+views
    check(s,t)
    for bad in (s.replace(hex(mask)+'\n','0x1\n',1),s+s,s.replace('0xffe00000','0xffff0000'),s.split('\n',1)[1]):
        try:check(bad,t)
        except AssertionError:continue
        raise RuntimeError(t)
print('PASS 200 pair cases and 800 negative tests')
