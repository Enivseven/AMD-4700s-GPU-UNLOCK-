"""Cross-check archived lookup bins and output packing in 4800S."""
import csv,struct
from pathlib import Path
p=Path('logs/xtensa')
d=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
word=lambda a:struct.unpack_from('<I',d,a)[0]
ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in (p/'prox4800-init.instructions.tsv').read_text().splitlines()[1:])}
assert ops[0x266cd]=='l32r a10, 0x00014ff4' and ops[0x266f7]=='s32i a6, a10, 0x218'
assert word(0x14ff4)+0x218==0x100b018
assert word(0x14a60)+0x348==0x113ed48 and word(0x14ff0)+0xd8==0x113c2d8
assert (word(0x14ff8),word(0x14ffc))==(0xfffff000,0xfc000fff)
base=word(0x14fcc)
low,high=[struct.unpack_from('<3H2I',d,base+j+2) for j in (0,16)]
print(hex(base),low,high)
assert low[3:]==high[3:]==(3200,4800)
for row in csv.DictReader((p/'bit2-archived-lookups.tsv').open(),delimiter='\t'):
 assert [round(float(row['threshold'+str(i)])*4000) for i in range(2)]==list(low[3:])
 if row['lookup']=='second':assert tuple(int(row['v'+str(i)]) for i in range(3))==low[:3]
assert ops[0x267ed]=='call8 0x00026674' and ops[0x267eb]=='movi.n a10, 0x0'
for x in [0,3200,3201,4800,4801]:
 i=sum(x>t for t in low[3:])
 print(x,i,hex(low[i]|high[i]<<12))
