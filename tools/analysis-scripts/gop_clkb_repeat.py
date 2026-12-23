"""Synthetic ATOM re-entry after a modelled P5 snapshot round trip."""
from gop_compare_commands import run
from contextlib import redirect_stdout
import io,re
from pathlib import Path
with redirect_stdout(io.StringIO()):
 import p5_snapshot as snap
keys=(0x9dc0,0xa81c)
slots={hw-0x1100000:k for k,(hw,*_) in snap.s.items() if hw-0x1100000 in keys}
assert [slots[x]-snap.ctx for x in keys]==[0x22c,0x2b4]
def cycle(values):
 saved={slots[x]:v for x,v in values.items()}
 return {snap.r[k][0]-0x1100000:v for k,v in saved.items()}
masks=re.findall(r'#define (GCEA_DRAM_(?:BANK_ARB|WR_LAZY)__\w+)_MASK\s+(0x\w+?)L\b',Path('sources/gc_10_1_0_sh_mask.h').read_text())
print(len(masks));assert masks
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 def once(rate,seed):
  with redirect_stdout(io.StringIO()):
   _,e,*_=run(*args,-1,0,initial_regs={0x160:11,0x5f9c8:rate,**seed})
  return {r:v for w,r,v in e if w and r in keys}
 for init in [(0,0),(0x8000,0x78000924)]:
  seed=dict(zip(keys,init))
  ref=once(10000,seed)
  assert once(10000,cycle(ref))==ref
  for rate in [0,0xffffffff]:
   first=once(rate,seed)
   again=once(10000,cycle(first))
   print(args[0],hex(rate),'seed, reference, first, repeat, xor')
   for k in keys:
    delta=ref[k]^again[k]
    assert delta==((0x14c000 & ~seed[k]) if rate and k==0x9dc0 else 0)
    print(hex(k),*[hex(v[k]) for v in (seed,ref,first,again)],hex(delta))
    for label,m in masks:
     if ('BANK_ARB' in label)==(k==keys[0]) and delta&int(m,16):print(label)
