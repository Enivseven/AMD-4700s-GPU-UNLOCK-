"""Thermal group layout and synthetic sensitivity tests, no hardware access."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 x,=[a for a,s in ops.items() if s=="ssi f3, a9, 0x278"]
 print(p.name,[ops[a] for a in ops if x-17<=a<=x])
 if p.name.startswith('bc'):
  print([(hex(pc),hex(val(pc))) for pc,s in ops.items() if s.startswith('l32r ') and 0x10890<=val(pc)<=0x109d0][:30])
 assert [ops[a] for a in ops if x-17<=a<=x]==['l32i a11, a9, 0x17c','extui a11, a11, 0xc, 0xc','ufloat.s f3, a11, 0x0','mul.s f2, f3, f1','add.s f3, f4, f2','addi.n a9, a9, 0x4','ssi f3, a9, 0x278']
 bc=p.name.startswith('bc')
 t=val(x-47)
 a=val(x+18 if bc else x-23)
 b=val(x+49)
 print(hex(t+0x348),hex(a),hex(b),[d[a+128+376*i] for i in range(8)],[d[b+164+220*i+j] for i in range(2) for j in range(2)])
 reg,=[pc for pc in ops if ops[pc]=='movi.n a10, 0x12' and ops.get(pc+5)=='call8 0x0001b1e4']
 ctx=val(val(reg+2)+3)
 assert struct.unpack_from('<I',d,ctx+8)[0]==t+0x348
 assert 'ssi f0, a13, 0x348' in [s for pc,s in ops.items() if x<pc<x+110]
 first=[d[a+128+376*i] for i in range(8)]+[d[b+164+220*i+j] for i in range(2) for j in range(2)]
 second=list(d[0x10854:0x10874]) if bc else []
 assert len(set(first))==12 and not set(first).intersection(second)
 def reduce_group(words,indices):
  return max(((words[i]>>12)&4095)*0.125 for i in indices)
 for group in [first]+([second] if bc else []):
  for i in range(64):
   w=[0x800]*64
   for valid in (0,0x800):
    w[i]=(640<<12)|valid
    assert reduce_group(w,group)==(80 if i in group else 0)
  assert reduce_group([0xffffffff]*64,group)==511.875
  print('synthetic group size',len(group),'128 tests passed, all ones gives 511.875 before offset')
