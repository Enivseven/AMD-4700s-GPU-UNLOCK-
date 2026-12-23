"""Offline selector comparison only. No device I/O."""
import json,re,struct
from pathlib import Path
src=Path('sources/atl-access-v6.12.c').read_text()
m={k:((2<<int(h))-1)^((1<<int(l))-1) for k,h,l in re.findall(r'#define DF_FICAA_(\w+)\s+GENMASK\((\d+), (\d+)\)',src)}
assert 'DF_FICAA_INST_EN\tBIT(0)' in src and 'reg >>= 2;' in src
p=Path('logs/xtensa/bc250-smu0587')
fw=Path(json.loads(Path(str(p)+'-queues.json').read_text())['file']).read_bytes()
ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in Path(str(p)+'-body.instructions.tsv').read_text().splitlines()[1:])}
word=lambda a:struct.unpack_from('<I',fw,a)[0]
assert [word(i) for i in [0x17428,0x17430]]==[m['INST_ID'],m['FUNC_NUM']]
assert int(ops[0x1ee8f].split(', ')[1],0)==m['REG_NUM_LEGACY']
for pc,op in [(0x2a34f,'l32r a2, 0x00017420'),(0x2a357,'l32i.n a10, a2, 0x8'),(0x2a359,'movi.n a11, 0x1'),(0x2a35b,'movi a12, 0xd0'),(0x2a35e,'call8 0x0001ee3c'),(0x2a439,'addi.n a2, a2, 0x4'),(0x1eebe,'l32i a2, a6, 0x288')]:
 assert ops[pc]==op
print('local spacing',hex(0x288-0x254),'Linux legacy PCI spacing',hex(0x98-0x5c))
for i in range(16):
 a=word(0x17420)+8+i*4
 inst=word(a)
 assert inst==16+i
 packed=1|(inst<<16)|(1<<11)|(0xd0&0x7fc)
 def prep(k,v):
  mask=m[k]
  return (v*(mask&-mask))&mask
 assert packed==1|prep('INST_ID',inst)|prep('FUNC_NUM',1)|prep('REG_NUM_LEGACY',0xd0>>2)
 assert packed!=1|prep('INST_ID',inst)|prep('FUNC_NUM',1)|prep('REG_NUM',0xd0>>2)
 print(i,hex(a),hex(inst),hex(packed),'controlled bits only')
