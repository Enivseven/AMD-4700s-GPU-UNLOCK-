"""Compare selected trace fields only. Inputs are already captured text."""
import re
def require(cond):
 if not cond: raise ValueError('incomplete or inconsistent trace')
def chunks(text,tag):
 result=[]
 active=None
 for line in text.splitlines():
  if not line.startswith(tag+' '):continue
  t=line.split()[1:]
  require(bool(t))
  if t[0]=='begin':
   require(active is None and len(t)==2 and 0<int(t[1])<=65536)
   active=[]; size=int(t[1]); used=0
  elif t==['end']:
   require(active is not None and size==used)
   result.append(tuple(active));active=None
  else:
   require(active is not None and t[0] in ('pkt','reg','set','draw'))
   require(len(t)==(2 if t[0]=='draw' else 3))
   if t[0]=='pkt':
    h=int(t[1],16)
    require(0<=h<2**32 and h>>30 in (2,3))
    length=1 if h>>30==2 or h==0xffff1000 else ((h>>16)&16383)+2
    require(length==int(t[2]))
    used+=length
   active.append(tuple(t))
 require(active is None)
 return result
def compare(target,ref):
 for tag,counts in [('INIT345',(47,45,19,0)),('LAB344',(286,221,75,10))]:
  def select(t):
   cs=chunks(t,tag)
   if tag=='LAB344':cs=[x for x in cs if any(z[0]=='draw' for z in x)]
   require(len(cs)==1)
   seq=cs[0]
   require(tuple(sum(x[0]==k for x in seq) for k in ('pkt','set','reg','draw'))==counts)
   return seq
  require(select(target)==select(ref))
 def draws(s):return [x for x in s.splitlines() if x.startswith('BOUND241 ')]
 require(len(draws(target))==10 and draws(target)==draws(ref))
if __name__=='__main__':
 import sys,pathlib
 target,ref=[pathlib.Path(p).read_text() for p in sys.argv[1:]]
 compare(target,ref.split('FENCE 3 0')[0])
 print('Selected startup records match')
