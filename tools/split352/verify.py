"""Offline R351 startup records plus R352 preamble verification."""
import sys
from pathlib import Path

def check(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent mask records')

def profile(text, split):
    lines=text.splitlines()
    if 'FENCE 2 0' in lines:
        # The reference executed two upload jobs omitted in the recording.
        start=lines.index('FENCE 2 0')
        check(not any(x.startswith('LAB344 draw ') for x in lines[:start]))
        lines=[x for x in lines[:start] if not x.startswith('LAB344 ')]+lines[start+1:]
    def values(prefix):
        return [x[len(prefix):] for x in lines if x.startswith(prefix)]
    ps='3f000c' if split else '3f000f'
    check(values('INIT345 reg b01c ')==[ps])
    check(not values('LAB344 reg b01c '))
    check(values('LAB344 reg b21c ')==['3f0003']*3)
    check(values('LAB344 reg b204 ')==['0']*3)
    for reg,val in zip(('b858','b85c','b864','b868'),('3','3','0','0')):
        check(values('INIT345 reg '+reg+' ')==[val])
    check(values('LAB344 draw ')==list('3 6 6 1536 1536 120 6 6 78 3'.split()))
    return [x if x!='INIT345 reg b01c '+ps else 'PS' for x in lines
            if x.startswith(('INIT345 ', 'LAB344 ', 'DESC346 ', 'DESC347 ', 'BACK347 ', 'BOUND241 '))]

def audit(a,b,c,d,game):
    match=profile(a,False)
    for x,flag in ((b,True),(c,False),(d,True)):
        check(profile(x.split('FENCE 3 0')[0],flag)==match)
    for x in (a,b):
        check('RECORD342 stopped before first graphics submit' in x and 'CYAN244' not in x)
    for x in (c,d):
        check('FENCE 3 0' in x and 'CAPTURE f863d91f4006d8d128afd48982936ead8c06e3aaa8cbdb993044d62723f24d9b' in x)
    pre=lambda x:[s for s in x.splitlines() if s.startswith('INIT345 ')]
    check(pre(game)==pre(b))
    check('SDL Vulkan 1002:13fd' in game and game.count('CYAN244 permitted graphics submit')==6)
    stages=[x for x in game.splitlines() if x.startswith('LATE254 stage=ngg ')]
    check(stages and all('spi=f stage_mask=3 ' in x and x.endswith(' after=0') for x in stages))
    check('PASS 6 wa' in game.splitlines())

if __name__=='__main__':
    args=[Path(p).read_text() for p in sys.argv[1:]]
    audit(*args)
    for idx,token in [(0,'3f000f'),(1,'3f000c'),(2,'LAB344 reg b21c'),(3,'CAPTURE '),(4,'PASS 6 wa'),(4,'stage_mask=3')]:
        bad=args.copy()
        bad[idx]=bad[idx].replace(token,'missing')
        try:audit(*bad)
        except ValueError:continue
        raise AssertionError('missing evidence accepted')
    print('Matched both startup policies and game preamble, six altered traces rejected')
