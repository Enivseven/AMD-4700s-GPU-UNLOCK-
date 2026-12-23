"""Synthetic reads of the donor CLKB window in two archived GOPs."""
from gop_compare_commands import run
from contextlib import redirect_stdout
import io
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 for gate in (0,512):
  ref=None
  for rate in (0,10000,0xffffffff):
   with redirect_stdout(io.StringIO()):
    tables,e,*status=run(*args,-2,gate,initial_regs={0x160:11,0x5f9c8:rate})
   hits=[(i,w,hex(r)) for i,(w,r,v) in enumerate(e) if 0x5f800<=r<0x60000]
   if ref is None:ref=e
   assert [(w,r) for w,r,v in ref]==[(w,r) for w,r,v in e]
   diff=[(i,hex(r),hex(v)) for i,((w,r,v),prev) in enumerate(zip(e,ref)) if prev!=(w,r,v)]
   print(args[0],gate,hex(rate),len(e),status,hits,diff)
   if gate==0:
    assert hits==[(269,0,'0x5f9c8')]
    term=2*(((44*(rate//10))&0xffffffff)//2500)
    assert e[272]==(1,0x9dc0,0xb01|term)
