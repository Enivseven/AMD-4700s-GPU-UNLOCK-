"""Decode native GOP modeled index/data events using the Linux MM_INDEX convention."""
from gop_compare_commands import run
from contextlib import redirect_stdout
import io
for driver in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 for mib in (256,512,2048,2049,4096,6144):
  end=mib<<20
  expected=(end-1)>>31
  for gate in (0,512):
   with redirect_stdout(io.StringIO()):
    _,events,*status=run(*driver,-2,gate,mib=mib)
   hi=None;writes=[];access=[]
   for i,(w,r,v) in enumerate(events):
    if w and r==24:hi=v;writes.append((i,v))
    if r>>31:access.append((w,r&0x7fffffff,hi))
   assert [v for i,v in writes]==([] if gate else [expected])
   assert all(h==(None if gate else expected) for _,_,h in access)
   rd=[a for w,a,h in access if not w]
   wr={a for w,a,h in access if w}
   assert rd==[(end-2048)&0x7fffffff] and len(wr)==502
   for initial in (0,expected,expected^1):
    actual=[(((initial if h is None else h)<<31)|a) for w,a,h in access]
    delta=actual[0]-(end-2048)
    assert delta==(((initial-expected)<<31) if gate else 0)
    assert min(actual)==end-0x5800+delta and max(actual[1:])==end-0x4418+delta
   print(driver[0],mib,gate,'HI writes',writes,'ops',len(access),'zero initial displacement MiB',-(expected<<11) if gate else 0)
