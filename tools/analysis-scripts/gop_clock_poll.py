"""Synthetic reads of RLC_GPU_CLOCK_32 during offline GOP replay."""
from gop_compare_commands import run
from pathlib import Path
import contextlib,io,re
h=Path('sources/gc_10_1_0_offset.h').read_text()
assert re.search(r'mmRLC_GPU_CLOCK_32\s+0x4c42',h) and re.search(r'mmRLC_GPU_CLOCK_32_BASE_IDX\s+1',h)
assert (0xa000+0x4c42)*4==0x3b108
class Repeated(Exception):pass
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 for gate in (0,1):
  for mode in ('moving','zero','ones','single','wrap','delayed','small','reverse'):
   history=[]
   def clock(tables,events):
    i=len(history)
    if i>=32:raise Repeated
    tick={'moving':i*10000,'zero':0,'ones':0xffffffff,'single':10000*min(i,1),'small':i,'reverse':10000-i,'wrap':0xfffffff0+10000*max(0,i-1),'delayed':10000*max(0,i-5)}[mode]&0xffffffff
    history.append((tables[-1],len(events),tick))
    return tick
   try:
    with contextlib.redirect_stdout(io.StringIO()):result=run(*args,-2,gate,clock_model=clock)
    status='completed'
   except Repeated:status='poll_limit'
   print(args[0],gate,mode,status,len(history),history[:2],history[-1:])
