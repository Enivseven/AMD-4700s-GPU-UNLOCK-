"""Replay straight-line Xtensa reader listings on synthetic dictionaries only."""
from pathlib import Path
import struct
prox=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
bc=next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')).read_bytes()
for p in Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8_0.4D.D.0'):
 assert p.read_bytes()[256:256+len(prox)]==prox
 print(p,'same body')
def load(d,name,start,end):
 ops=[]
 target=start
 for line in Path('logs/xtensa/'+name+'.instructions.tsv').read_text().splitlines()[1:]:
  a,n,s=line.split('\t');pc=int(a,16)
  if start<=pc<end:
   assert pc==start
   start+=int(n)
   ops.append(s.replace(',','').split())
 assert start==end
 callers=[i for i in range(len(d)-2) if d[i]&15==5 and (i&~3)+4+4*(int.from_bytes(d[i:i+3],'little',signed=True)>>6)==target]
 print(name,len(ops),list(map(hex,callers)))
 return ops
def run(d,ops,instance,seed):
 regs={'a2':instance,'a3':1,'a4':0xd0}
 mem={0x1c1d040:seed,0x1c1d054:seed,0x1c1d088:0x23456789}
 events=[]
 for op,*args in ops:
  if op in ('entry','memw','retw.n'):continue
  dst,*xs=args
  x=[regs[v] if v.startswith('a') else int(v,0) for v in xs]
  if op=='l32r':v=struct.unpack_from('<I',d,x[0])[0]
  elif op.startswith('movi'):v=x[0]-256 if op=='movi.n' and x[0]>=224 else x[0]
  elif op=='slli':v=x[0]<<x[1]
  elif op=='and':v=x[0]&x[1]
  elif op=='or':v=x[0]|x[1]
  elif op=='l32i':v=mem[sum(x)];events.append(('read',sum(x),v))
  elif op=='s32i':
   mem[sum(x)]=regs[dst]
   events.append(('write',sum(x),regs[dst]))
   continue
  else:raise ValueError(op)
  regs[dst]=v&0xffffffff
 return events,regs['a2']
a=load(prox,'prox4800-fabric',0x1ceec,0x1cf73)
b=load(bc,'bc250-smu0587-body',0x1ee3c,0x1eed2)
assert prox[0x12598:0x125d8]==bc[0x15158:0x15198]==struct.pack('<16I',*range(16,32))
for i in range(16,32):
 for seed in [0,0xffffffff,0x55555555,0xaaaaaaaa]:
  x,v=run(prox,a,i,seed);y,w=run(bc,b,i,seed)
  assert x==y[:-2] and x[-1]==('read',0x1c1d088,0x23456789) and v==w==0x23456789
  assert y[-2][0]=='read' and y[-1]==('write',0x1c1d054,y[-2][2]&0xfffffffe)
print('64 matching through data read. BC only additional selector read and masked write.')
