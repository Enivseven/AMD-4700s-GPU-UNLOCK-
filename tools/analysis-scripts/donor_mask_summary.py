"""Offline compiled mask branch and legacy packing. No device I/O."""
from donor_wgp import *
from itertools import product
from collections import defaultdict
sp=0x380000
u.reg_write(UC_X86_REG_RSP,sp)
for m in range(32):
 put(sp+0x48,m)
 u.reg_write(UC_X86_REG_R14,dev);u.reg_write(UC_X86_REG_EBX,0)
 if m:
  run(0x1b1d2d,0x1b1d6e)
  assert u.reg_read(UC_X86_REG_ESI)==0x2270 and u.reg_read(UC_X86_REG_EDX)==m<<16
 else:run(0x1b1d2d,0x1b1d73)
print('zero skips, all 31 nonzero mask fixtures reach USER call boundary')
parts=[]
for i in range(4):
 row={}
 for bitmap,n in cases:
  put(sp+0x2c,0)
  u.reg_write(UC_X86_REG_R15,i);u.reg_write(UC_X86_REG_R8,bitmap)
  run(0x1b1e4c,0x1b1e66)
  val=int.from_bytes(u.mem_read(sp+0x2c,4),'little')
  assert val==bitmap<<(8*i)&0xffffffff
  row[bitmap]=val
 parts.append(row)
def pack(arr):
 a,b,c,d=(r[x] for r,x in zip(parts,arr))
 return a|b|c|d
bc=json.loads(next(Path('logs/physical-comparison-dec08').glob('bc250-amdgpu-device-info-live*.json')).read_text())['results'][0]
arr=[int(bc['cu_bitmap_4x4_hex'][i],16) for i in [0,1,4,5]]
assert pack(arr)==int(bc['cu_ao_mask_legacy_invalid'],16)
counts=defaultdict(set)
for x in product(parts[0],repeat=4):
 counts[pack(x)].add(sum(v.bit_count() for v in x))
print('topologies',32**4,'distinct packed',len(counts),'ambiguous totals',sum(len(v)>1 for v in counts.values()))
for k in (0,pack(arr),0xffffffff):print(hex(k),sorted(counts[k]))
print('BC full arrays',arr,'total',bc['cu_active_number'])
