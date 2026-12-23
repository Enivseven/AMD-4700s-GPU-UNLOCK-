"""Necessary return conditions only. Called helpers may add more waits."""
from p5_link_reply import simulate,word,op
from credit_replay import d
from itertools import product
for pc,s in {0x1ff49:'movi a7, 0x78c',0x1ff4c:'movi a6, 0x7bc',0x1ff57:'l8ui a10, a2, 0x0',0x1ff5a:'slli a9, a10, 0xc',0x1ff6f:'l32i a11, a9, 0x200',0x1ff72:'bnez a11, 0x0001ff6c',0x1ffaf:'l32i a12, a9, 0x200',0x1ffb2:'bnez a12, 0x0001ffac',0x2003f:'addi.n a2, a2, 0x3',0x20066:'bbsi a3, 0x0, 0x00020075',0x2006f:'extui a8, a3, 0x6, 0x3',0x200bb:'beq a11, a4, 0x000200b0',0x200f1:'beq a15, a4, 0x000200e6'}.items():assert op[pc]==s
addr=word(0x17524)
ids=d[addr:addr+18:3]
assert ids.hex()=='23100b0c2928'
waits=[(word(0x17154)+0x200+(((i<<12)+k)&word(0x17134))) for i in ids for k in (0x7bc,0x78c)]
print('ordered zero polls',*map(hex,waits))
assert len(set(waits))==12 and word(0x17490)==65535
def route(records,status300c,gc,mm,busy):
 reply,*_=simulate(2,{0x20139:0,0x20182:busy})
 for a,v in zip(waits,records,strict=True):
  if v:return hex(a)
 if not status300c&0x1c1:return 'status300c'
 if gc&65535==65535:return 'GCVM'
 if mm&65535==65535:return 'MMVM'
 return 'reply '+hex(reply)
for i in range(12):
 vals=[0]*12;vals[i]=1
 assert route(vals,1,0,0,0)==hex(waits[i])
for v in [0,0xffffffff]:
 print('uniform',hex(v),route([v]*12,v,v,v,v))
for b,g,m in product([0,1,0xffffffff],[0,65535],[0,65535]):
 print('status300c GC MM',b,g,m,*(route([0]*12,b,g,m,v) for v in (0,1<<20)))
