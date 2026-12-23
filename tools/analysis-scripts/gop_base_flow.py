"""Overapproximate in-table direct MMIO indices, including nested ATOM calls.
Assume valid selectors into the identified arrays, except where explicitly reported.
Index/data and other indirect destinations are separate from direct operands.
"""
from functools import lru_cache
from pathlib import Path
import subprocess,sys
d=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
w=lambda i:int.from_bytes(d[i:i+2],'little')
def table(t):return w(w(w(72)+30)+4+2*t)
# Relative data offsets and array sizes decoded from each table's dataptr ops.
arrays={12:(0x3af,8),20:(0x68,32),46:(0x1f9,8),54:(0x1bd,8),77:(0xb83,4),78:(0x206,8),79:(0x50,4)}
limits={}
for t,(off,size) in arrays.items():
 start=table(t)
 assert off+size<=w(start)
 vals=[w(start+off+j) for j in range(0,size,2)]
 limits[t]=max(vals)
 print('data',t,hex(start+off),list(map(hex,vals)))
# For table 4 the restored WS46 low half can include the table 20 result.
# Use the largest possible table 20 word even for the other saved offsets.
ws={4:max(limits[20],7*128),23:220,35:255,46:255,56:255,77:510}
o=w(w(w(72)+32)+4+2*27)
assert (min(d[o+42],d[o+43]) if d[o+2]>=4 else 2)==2
@lru_cache(None)
def cfg(t):
 rows=subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True)
 return {int(a,16):(op,arg,bytes.fromhex(raw),[int(x,16) for x in edges.split(',') if x!='-']) for a,op,arg,raw,edges in map(str.split,rows.splitlines())}
ops=set();sites=set();calls=set();coverage=set()
@lru_cache(None)
def trace(t,incoming):
 c=cfg(t);pending=[(min(c),incoming)];seen=set();out=[]
 while pending:
  p,m=pending.pop()
  if (p,m) in seen:continue
  seen.add((p,m));coverage.add((t,p))
  op,arg,b,edges=c[p]
  if op=='calltable':
   old=m;m=trace(b[1],m);calls.add((t,p,b[1],old,m))
  if op=='setregblock':m=w(p+1)
  if arg=='ATOM_ARG_WS' and b[2]==0x48:
   sites.add((p,b[1]&7))
   if op=='clear':m=0
   elif b[1]&7==4:m=limits[t]
   else:assert b[1]&7==2;m=ws[t]
  def check(pos):
   assert pos+2<=len(b)
   a=int.from_bytes(b[pos:pos+2],'little')
   ops.add((t,p,a,a+m))
  if arg=='ATOM_ARG_REG':check(2)
  if (arg.startswith('ATOM_ARG_') or op in ('switch','setfbbase')) and op not in ('clear','shift_left','shift_right') and b[1]&7==0:
   pos=2+(2 if arg=='ATOM_ARG_REG' else int(arg.startswith('ATOM_ARG_')))
   if op=='mask':pos+=[4,2,2,2,1,1,1,1][b[1]>>3&7]
   check(pos)
  if op=='eot':out.append(m)
  pending.extend((e,m) for e in edges)
 return max(out)
for root in (4,6,9,12,23,35,46,50,54,56,75,76,78,79):
 print('root',root,'return upper',hex(trace(root,0)))
for t,p,child,m,r in sorted(calls):print('call',t,hex(p),child,hex(m),hex(r))
print('coverage',len(coverage),'operands with bounds',len(ops),'base sites',len(sites))
assert len(coverage)==1737 and len(sites)==41
for lo,hi in [(0x2800,0x2bff),(0xa000,0xafff),(0x10000,0x1ffff)]:
 hits=[(t,hex(p),hex(a),hex(b)) for t,p,a,b in sorted(ops) if a<=hi and b>=lo]
 print('overlap',hex(lo),len(hits),hits[:8])
