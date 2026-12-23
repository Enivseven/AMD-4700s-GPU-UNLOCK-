"""Resolve paired callbacks from archived row 42 via raw literal loads."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(i):
  assert d[i]&15==1
  return word(((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536))
 def call(i):
  assert d[i]&63==37
  return (i&~3)+4+4*(int.from_bytes(d[i:i+3],'little',signed=True)>>6)
 cb=word(word(0xbb8)+42*20+16)
 loop=call(cb+41)
 tab=lit(loop+33)
 for slot in (4,5):
  f=word(tab+4*slot)
  assert ops[f+9]==f'l32i.n a9, a9, {4*slot:#x}'
  addr=(word(lit(f+3)+4*slot)&lit(f+6))+lit(f+11)
  assert ops[f+24]=='extui a9, a9, 0x0, 0x2'
  assert ops[f+27]==f'bnez.n a9, 0x{f+36:08x}' and ops[f+36]==f'bnei a9, 0x3, 0x{f+42:08x}'
  for val,off,end in [(0,31,75),(3,39,67)]:
   sub=call(f+off);bit=8-slot
   assert ops[sub+end]==f'movi.n a10, {bit:#x}' and ops[sub+end+2]==f'movi.n a11, {int(val!=0):#x}'
   helper=call(sub+end+4)
   assert lit(helper+8)+0x1f0==0x115abf0
   print(p.stem,slot,hex(f),hex(addr),val,hex(sub),hex(lit(sub+3)+0x308),'conditional bit',bit,int(val!=0))
