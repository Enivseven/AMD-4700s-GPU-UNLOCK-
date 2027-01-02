"""Audit indexed static masking and physical HW_ID1 placement before accepting graphics."""
import re,sys
from pathlib import Path as P
assert __debug__
def audit(s,mask):
 assert 1<=mask<=15
 assert not re.search(r'page fault|WARNING:|\bBUG:|Oops:|partial124|hardware fence pending|queue not drained|MODE1 reset|stop unconfirmed',s,re.I)
 wanted=[0x03070307]*2
 for bank in range(4):
  se,sa=divmod(bank,2)
  off=bool(mask&(1<<bank))
  user=0x20000 if off else 0
  if off:wanted[se]&=~(2<<(16*sa))
  rows=re.findall(fr'perf: CC se{se} sh{sa} raw=\S+ cc_rb=(\S+) user_rb=(\S+) valid=(\S+) attempts=\d+',s)
  assert len(rows)==1 and [int(x,0) for x in rows[0]]==[0xffe00000,user,0x1f0000],rows
  rows=re.findall(fr'perf: SE{se} SH{sa} WGP masks: CC inactive=\S+ USER inactive=(\S+) active=(\S+)',s)
  assert len(rows)==1 and [int(x,0) for x in rows[0]]==[user>>16,0x1f^(user>>16)],rows
  rows=re.findall(fr'slot408 bank={bank} expected=(\S+) observed=(\S+)',s)
  assert len(rows)==1 and [int(x,0) for x in rows[0]]==[user,user],rows
 pre,run=s.split('slot408 begin mask=')
 run,post=run.split('slot408 end seq=')
 first,seq=re.match(r'(\S+) seq=(\d+)',run).groups()
 assert int(first,0)==mask
 seq=int(seq)
 assert seq==int(re.findall(r'shader119 trial=4 .*? seq=(\d+)',pre)[-1])
 seen=[0,0]
 for i,n in enumerate([4,8,16,32],1):
  def row(key):
   l,=[l for l in run.splitlines() if key in l]
   return dict(re.findall(r'(\w+)=(\S+)',l))
  cfg=row(f'ramp132 target=320 groups={n} ')
  assert int(cfg['per_se'],0)==0x55555 and int(cfg['allowed'],0)==0x3070307
  f=row(f'sched119 trial={i} ')
  assert int(f['start'])==seq and f['verified'] in ('1','0') and f['status']=='1' and 0<int(f['vmid'])<8
  if f['verified']=='1':
   seq+=1
   assert int(f['mapping'])==seq
  seq+=1
  v=row(f'shader119 trial={i} ')
  assert int(f['completed'])==int(f['emitted'])==int(v['seq'])==seq
  assert v['valid']==f'{n*32}/{n*32}' and all(int(v[k])==0 for k in ('wrong','missing','outside','inconsistent','check','guard_changes'))
  for j,key in ((0,'first'),(n*32-1,'last')):
   assert int(v[key],0)==((((j+1)*0x9e3779b9)^i)+(j^0x1357)*0x7f4a7c15+i-1)&0xffffffff
  raw=row(f'raw132 target=320 trial={i} ')
  pair=[int(raw[k],0) for k in ('se0','se1')]
  print('groups',n,'raw',*map(hex,pair),'expected union',*map(hex,wanted))
  assert 0<sum(x.bit_count() for x in pair)<=n
  for k,x in enumerate(pair):
   assert x&~wanted[k]==0,'unexpected hardware location'
   seen[k]|=x
 assert seen==wanted,('incomplete coverage',seen,wanted)
 assert post.startswith(f'{seq} rc=0\n') and 'credits=0 rc=0' in run
 print('PASS 1920 sums, guards, placement and readback',sum(v.bit_count() for v in seen),'WGPs')
 return pre+post
if __name__=='__main__':
 P('base408.log').write_text(audit(P('round318-run.log').read_text(),int(sys.argv[1])))
