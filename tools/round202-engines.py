from pathlib import Path
import re,sys
def verify(s):
    rows=re.findall(r'4700S prime: vm202 gfx_eng=(\d+) compute_eng=(\d+) hub=(\d+)',s)
    if len(rows)!=1:raise ValueError('Missing or ambiguous VM allocation')
    g,c,h=map(int,rows[0])
    if g==c or h!=0 or not all(n<=16 and 0x1fff3 & (1<<n) for n in (g,c)):
        raise ValueError('Invalid VM engine pairing')
    for name,n in [('gfx_0.0.0',g),('comp_1.0.0',c)]:
        if f'ring {name} uses VM inv eng {n} on hub {h}' not in s:
            raise ValueError('Missing per-ring evidence for '+name)
    return g,c
if __name__=='__main__':print('Verified graphics and compute invalidation engines',verify(Path(sys.argv[1]).read_text()))
