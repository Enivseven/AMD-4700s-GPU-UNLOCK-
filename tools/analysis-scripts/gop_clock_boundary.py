"""Find the first passing synthetic step for the second command-78 sample."""
from gop_compare_commands import run
from contextlib import redirect_stdout
import io
class More(Exception):pass
def passes(args,gate,step):
 count=0
 def tick(t,e):
  nonlocal count
  count+=1
  if count>3:raise More
  return step if count==3 else 0
 try:
  with redirect_stdout(io.StringIO()):run(*args,-2,gate,clock_model=tick)
 except More:return False
 assert count==3
 return True
bc=('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655)
lo,hi=0,10000
while hi-lo>1:
 mid=(hi+lo)//2
 if passes(bc,0,mid):hi=mid
 else:lo=mid
for args in (bc,('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)):
 for gate in (0,1):
  assert not passes(args,gate,lo) and passes(args,gate,hi)
  print(args[0],gate,'still polling',lo,'completed',hi)
