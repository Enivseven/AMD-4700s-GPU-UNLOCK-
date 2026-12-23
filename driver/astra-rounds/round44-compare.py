"""Usage: python3 round44-compare.py one-kernel-capture.log"""
import re,sys
from pathlib import Path
phases=('baseline','armed','post','late')
def fields(v):
 return v&255,(v>>8)&127,(v>>16)&127,(v>>24)&63
def parse(s):
 rows={}; timing={}
 for line in s.splitlines():
  if 'ea44 phase=' not in line: continue
  row=dict(re.findall(r'(\w+)=([\w.]+)',line))
  p=row['phase']
  if p not in phases: raise ValueError(p)
  if 'ns' in row:
   t0,t1=map(int,row['ns'].split('..'))
   if t0>t1 or p in timing: raise ValueError('bad or duplicate timestamp')
   timing[p]=(t0,t1,int(row['status2'],0))
  else:
   k=p,int(row['view'])
   if k in rows: raise ValueError('duplicate view. Supply one run only')
   rows[k]=tuple(int(row[f],0) for f in ('credit','err','en'))
 if set(rows)!={(p,i) for p in phases for i in range(16)} or set(timing)!=set(phases):
  raise ValueError('incomplete or unexpected capture')
 last=0
 for p in phases:
  a,last_new,v=timing[p]
  if a<last or v==0xffffffff: raise ValueError('invalid phase or status')
  last=last_new
 if any(0xffffffff in v for v in rows.values()): raise ValueError('unavailable register')
 return timing,rows
if __name__=='__main__':
 t,r=parse(Path(sys.argv[1]).read_text())
 for p in phases:
  start,end,v=t[p]
  print(p,'sweep_ns',end-start,'EA_BUSY',(v>>16)&1,'EA_LINK_BUSY',(v>>20)&1)
 print('armed end to post start (ns)',t['post'][0]-t['armed'][1])
 for i in range(16):
  a,b,c,d=[r[p,i] for p in phases]
  print(i,' '.join(f'{p}={x:08x}/{y:08x}/{z:08x}' for p,(x,y,z) in zip(phases,(a,b,c,d))),
        'armed_fields',fields(b[0]),'post_fields',fields(c[0]),
        'seed_match',b[0]==0x3f3f3f4f,'post_changed',b!=c,'late_changed',c!=d)
