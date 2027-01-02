from observe import *
import subprocess as sp
rows=sp.check_output(['./check'],text=True).splitlines()
z,lag,g1,unsampled,g2,missing,c1,badid,other,blocked,stress=map(parse,rows)
assert stress.gfx.pre==40002 and stress.compute.pre==2
for args in [(z,z,0,0),(z,g1,1,0),(g1,g2,1,0),(g2,c1,0,1),(z,c1,2,1)]:
    check(*args)
assert settled(z,1,0,iter([z,lag,g1]).__next__)==g1
for row in ['','v=1',rows[0]+' trailing',rows[0].replace('v=1','v=2'),rows[0].replace('gfx=0','gfx=-1'),rows[0].replace('gfx=0','gfx=18446744073709551616'),rows[2].replace('4294967294','4294967296'),rows[2].replace('gfx=1,0','gfx=1,2'),rows[2].replace('gfx=1,0','gfx=1,')]:
    try:parse(row)
    except ValueError:continue
    raise AssertionError(row)
for args in [(z,lag,1,0),(g1,unsampled,1,0),(g2,missing,0,1),(c1,badid,0,1),(badid,other,0,0),(blocked,blocked,0,0),(z,g2,1,0),(g2,g1,0,0),(z,g1,0,1),(g1,g2,0,0),(z,g1,-1,0),(g1,g1._replace(gfx=g1.gfx._replace(pre=2)),1,0),(g1,lag,0,0),(lag,g1,0,0)]:
    try:check(*args)
    except (ValueError,RuntimeError,Pending):continue
    raise AssertionError(args)
print('PASS C counters, 40000 concurrent increments, 6 valid windows including wrap, 9 malformed snapshots and 14 rejected windows')
