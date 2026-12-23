"""Resolve eight P5 DLDO entry predicates against early SMU initialization."""
from pathlib import Path
import struct,json,re
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def literal(pc):return struct.unpack_from('<I',d,int(ops[pc].split(', ')[1],0))[0]
 f=int(ops[0x1b02a].split()[1],16)
 ctx=literal(f+3)
 source=literal(f+6)+0x270
 seq=[re.sub('0x[0-9a-f]{8}', 'target',s) for pc,s in sorted(ops.items()) if f<=pc<f+0x88]
 assert source==0x115a870 and ops[f+18]=='l32i a10, a10, 0x270'
 assert [int(ops[f+i].split()[-1],16)-f for i in [0x31,0x3a,0x45,0x55,0x7d]]==[0x6d,0x48,0x4e,0x5f,0x29]
 if name=='bc250':
  reference=seq
  assert literal(0x210fb)==ctx
  print('P5 local slots',[hex(literal(0x210f5)+0x1fc+i*104) for i in range(8)])
  print('P5 secondary targets',[hex(x+0x1010) for x in struct.unpack_from('<8I',d,ctx+48)])
  print('secondary guard',hex(literal(0x210fe)+4),'data',hex(literal(0x210f8)))
 print(name,hex(f),hex(ctx),hex(source),len(seq),seq==reference, d[ctx+40:ctx+48].hex(),[hex(x) for x in struct.unpack_from('<8I',d,ctx+48)])
# Cross-check the address against the archived tools without executing either.
shell=Path('sources/bc250-core-cu-unlock/bc250-8core-unlock.sh').read_text()
driver=next(Path('sources/BC250-DXE-SMU-Core-Unlock').rglob('Bc250CoreUnlockDxe.c')).read_text()
def const(k):return int(re.search('^'+k+'=([0-9a-fA-Fx]+)',shell,re.M)[1],16)
assert const('MASK_REG')==int(re.search(r'#define MASK_REG\s+(0x\w+?)U',driver)[1],16)==source
for value in range(256):
 groups=[[i for i in range(base,base+4) if (value>>i)&1] for base in (0,4)]
 assert sum(map(len,groups))==value.bit_count()
 if value in (const('STOCK_MASK'),const('UNLOCKED_MASK')):
  print('documented CPU mask',hex(value),'selected indices',groups,'count',value.bit_count())
