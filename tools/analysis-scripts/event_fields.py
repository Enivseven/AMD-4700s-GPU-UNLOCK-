"""Decode event leaf operations statically. No physical register access."""
import json,struct
from pathlib import Path
ref={}
for f in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(f.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in f.with_name(f.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 h,=[a-12 for a,(n,s) in ops.items() if s=='movi a6, 0x7bc']
 def target(pc):
  s=ops[pc][1];assert s.startswith('call8 ')
  return int(s.split()[1],16)
 def leaf(pc,page,arg,old):
  r={'a2':page,'a3':0,'a4':arg};sig=[];reads=[];writes=[]
  for _ in range(32):
   size,s=ops[pc];op,_,tail=s.partition(' ')
   dst,*args=tail.split(', ')
   a,b,c=([r[x] if x.startswith('a') else int(x,0) for x in args]+[0]*3)[:3]
   raw=d[pc:pc+size];pc+=size
   if op=='l32r':
    assert a==((pc&~3)+4*(int.from_bytes(raw[1:],'little')-65536))
    v=struct.unpack_from('<I',d,a)[0];sig.append((dst,v))
   else:
    sig.append(raw)
    if op=='retw.n':return sig,reads,writes
    if op in ('entry','memw'):continue
    if op in ('s32i','s32i.n'):writes.append((a+b,r[dst]));continue
    if op in ('l32i','l32i.n'):reads.append(a+b);v=old
    elif op=='slli':v=a<<b
    elif op=='ssl':shift=r[dst]&31;continue
    elif op=='sll':v=a<<shift
    elif op=='xor':v=a^b
    elif op=='and':v=a&b
    elif op=='or':v=a|b
    elif op=='add.n':v=a+b
    elif op=='movi.n':v=a-256 if a>=224 else a
    elif op=='movi':v=a
    elif op=='extui':v=(a>>b)&((1<<c)-1)
    else:raise ValueError(s)
   r[dst]=v&0xffffffff
  raise AssertionError
 print(f.stem)
 for off,mask,shift,forced,relative in [(64,12,2,None,8),(123,3,0,1,8),(134,96,5,None,8),(149,1,0,1,4)]:
  fn=target(h+off)
  for page in [11,18]:
   for arg in (0,1):
    for old in (0,0xffffffff,0xaa55aa55):
     sig,reads,writes=leaf(fn,page,arg,old)
     assert sig==ref.setdefault(off,sig)
     src=0x1000000+page*4096+relative
     dest=src+(0x100000 if off==64 else 0)
     val=old&~mask | (forced if forced else arg<<shift)
     assert reads==[src] and writes==[(dest,val)]
   print(hex(fn),hex(src),'->',hex(dest),'field mask',hex(mask))
 before=h-0xa0
 assert ops[before][1].startswith('entry')
 assert target(before+0x54)==target(h+64) and target(before+0x5f)==target(h+134)
 for off,mask,relative in [(0x68,3,8),(0x77,1,4)]:
  fn=target(before+off)
  for page in [11,18]:
   for old in (0,0xffffffff,0xaa55aa55):
    sig,reads,writes=leaf(fn,page,0,old)
    assert sig==ref.setdefault(('before',off),sig)
    src=0x1000000+page*4096+relative
    assert reads==[src] and writes==[(src,old&~mask)]
  print('before',hex(fn),'clears',hex(mask))
 # Include adjacent page-indexed leaves beyond the list walkers.
 import re
 shifts=[pc for pc,(_,s) in sorted(ops.items()) if re.fullmatch('slli a[0-9]+, a2, 0xc',s) and 0x1bf00<=pc<0x1c400]
 assert len(shifts)==10
 for pc in shifts:
  fn=max(i for i,(_,s) in ops.items() if i<pc and s.startswith('entry '))
  sig,reads,writes=leaf(fn,11,1,0xffffffff)
  print('page11',hex(fn),list(map(hex,reads)),[(hex(x),hex(y)) for x,y in writes],sum(s==f'call8 0x{fn:08x}' for _,s in ops.values()))
