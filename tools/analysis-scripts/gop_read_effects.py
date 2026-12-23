"""Perturb one mocked read per run, keeping later stored values intact."""
import contextlib,io
from gop_compare_commands import run
def test(args,override=None):
 with contextlib.redirect_stdout(io.StringIO()):
  return run(*args,-1,0,override=override)
def audit(args):
 t,ref,p=test(args)
 records=[]
 for i,(w,r,v) in enumerate(ref):
  if w or not (0x8000<=r<0xc000 or 0x33000<=r<0x34000 or r==0x1d098):continue
  t1,events,p1=test(args,(i,r,0xffffffff))
  assert events[:i]==ref[:i] and events[i]==(0,r,0xffffffff)
  same=[x[:2] for x in ref]==[x[:2] for x in events]
  changes=[(hex(a),hex(b),hex(y)) for (wr,a,b),(_,_,y) in zip(ref,events) if wr and b!=y] if same else []
  records.append((i,r,t1==t,p1==p,same,changes))
  print(args[0],i,hex(r),hex(v),'tables',t1==t,'params',p1==p,'order',same,'writes',changes[:6],len(changes))
 return records
a=audit(('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655))
b=audit(('4700s-c03',0x7cd4,0xe768,0xb998,0xba22))
assert a==b and a
print(len(a),'paired cases')
args=('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655)
_,ref,_=test(args)
for idx in (144,254):
 assert ref[idx][1]==0x1d098
 for bit in range(32):
  _,ev,_=test(args,(idx,0x1d098,1<<bit))
  if ev[idx+1:]!=ref[idx+1:]:
   print('effect',idx,bit,len(ev),[(hex(r),hex(v)) for w,r,v in ev if w and r in (0xa90c,0x6850c,0xa8d0,0xa8d4)])
