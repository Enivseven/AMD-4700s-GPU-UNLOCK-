"""Feed ABL4 arithmetic into emulated donor ATOM. Boundary inputs only."""
import contextlib,io
from gop_compare_commands import run
with contextlib.redirect_stdout(io.StringIO()):
 from abl_scratch12 import sample
for expected,words in [(0,[0]*4),(11,[5,9,14<<16,18<<24]),(63,[63,63,63<<16,63<<24]),(64,[63,67,63<<16,63<<24]),(79,[0xffffffff]*4)]:
 with contextlib.redirect_stdout(io.StringIO()):
  avg=sample(0,0,words)
 assert avg==expected
 for rate in [10000,0xffffffff]:
  with contextlib.redirect_stdout(io.StringIO()):
   _,e,_=run('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655,-1,0,initial_regs={0x160:avg,0x5f9c8:rate})
  vals=[v for w,r,v in e if w and r==0x9dc0]
  term=2*(((4*avg*(rate//10))&0xffffffff)//2500)
  print(avg,hex(rate),list(map(hex,vals)),'extra bits',hex(vals[-1]&0xffffc000))
  assert vals==[1,1|(avg<<8),1|(avg<<8)|term]
