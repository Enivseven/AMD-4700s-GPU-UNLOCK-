"""Verify memory-hub data transfer before the first framebuffer readback."""
import re,io,contextlib
from pathlib import Path
from gop_compare_commands import run
def defs(f):
 return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[\dA-Fa-f]+|\d+)L?\s*$',Path('sources',f+'-6.19.10.h').read_text(),re.M)}
for rev,k in [('gc_10_1_0','GCVM'),('mmhub_2_0_0','MMVM')]:
 m=defs(rev+'_sh_mask');d=defs(rev+'_default')
 key=k+'_L2_PROTECTION_FAULT_CNTL2'
 assert m[key+'__ACTIVE_PAGE_MIGRATION_PTE_MASK']==0x20000
 assert d['mm'+key+'_DEFAULT']^0x20000==m[key+'__ENABLE_RETRY_FAULT_INTERRUPT_MASK']==0x80000
assert m['MMVM_L2_MM_GROUP_RT_CLASSES__GROUP_0_RT_CLASS_MASK']|m['MMVM_L2_MM_GROUP_RT_CLASSES__GROUP_2_RT_CLASS_MASK']==5
def replay(args,override=None):
 with contextlib.redirect_stdout(io.StringIO()):
  return run(*args,-1,0,override=override)[1]
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 ref=replay(args)
 first=next(i for i,(w,r,v) in enumerate(ref) if not w and 0x8000<=r<0xc000)
 assert ref[first][1]==0xa604
 before=[(r,v) for w,r,v in ref[:first] if w and r]
 print([hex(r) for r,v in before])
 assert [r for r,v in before]==[0x30,0x158,0x18,0x387c,0xa600,0x6a1b0,0xa604,0x6a1b4,0xa614,0x6a1c4,0xa618,0x6a1c8,0x69a64,0xa5c8,0x6a178,0xa124,0x69a24,*range(0xa590,0xa5b0,4),0xa5d4,0x6a184]
 assert dict(before)[0x69a64]==5 and dict(before)[0xa124]==dict(before)[0x69a24]==0x20000
 for j in range(8):
  src=0x6a140+4*j;dst=0xa590+4*j
  i=next(i for i,(w,r,v) in enumerate(ref) if not w and r==src)
  val=0xa5a50000+j
  trace=replay(args,(i,src,val))
  assert len(trace)==len(ref)
  diff=[(w,hex(r),hex(v)) for (w,r,v),prev in zip(trace,ref) if (w,r,v)!=prev]
  print(args[0],hex(src),diff)
  assert diff==[(0,hex(src),hex(val)),(1,hex(dst),hex(val))]
