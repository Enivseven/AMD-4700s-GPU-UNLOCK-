import runpy
from pathlib import Path
m=runpy.run_path('stages.py')
f=m['summarize']
x=Path('original').read_text().splitlines()
y=Path('fixture').read_text().splitlines()
assert len(x)==11 and len(y)==13
out=[f(a,b,a) for a,b in zip(x,y)]
assert out[0]['gfx']=='no precommit'
assert out[1]['gfx']=='processor and writeback differ'
assert out[2]['gfx']==out[4]['gfx']=='final sequence observed'
assert out[3]['gfx']==out[5]['compute']=='no progress sample for target'
assert out[6]['compute']=='final sequence observed'
assert out[8]['other_ring']==1 and out[9]['blocked']==1
extra=m['parse'](y[11])
assert extra[1]==2 and m['classify'](extra[2])=='VM-stage sequence observed'
assert m['parse'](y[-1])[2][2:4]==(0,0)
for i in range(10):
 for bad in [(x[i],y[i],x[i+1]),(x[i],y[i]+' bad',x[i]),(x[i],y[i].replace('holds=0','holds=4294967296'),x[i]),(x[i],y[i].replace('blocked=','blocked=2'),x[i])]:
  try:f(*bad)
  except ValueError:continue
  raise AssertionError
print('PASS 11 paired snapshots, VM-stage zero, absent VM fence, 40 rejection cases')
