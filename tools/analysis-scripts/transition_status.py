"""Derive the optional status reads on the transition into state 3."""
import json,struct
from pathlib import Path
from p5_snapshot_defaults import names
gc=names()
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(q.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def arg(i):return int(ops[i].split()[-1],16)
 h=word(j['queue_table_raw'][5]+8*20)
 t=arg(h+3)
 assert ops[t+18]=='movi.n a10, 0x3' and ops[arg(t+20)+6]=='s8i a2, a3, 0x2'
 x=t+23
 reads=[]
 if ops[x].startswith('l32r a10,'):
  base=word(arg(x))
  assert word(arg(x+3))==1<<20
  for off,s in [(9,'l32i a8, a10, 0x208'),(12,'and a8, a8, a9'),(15,'extui a8, a8, 0x14, 0xc'),(18,f'bnez.n a8, 0x{x+26:08x}'),(23,'l32i a11, a10, 0x21c')]:assert ops[x+off]==s
  reads=[gc[base+v] for v in (0x208,0x21c)]
  x+=26
 if ops[x].startswith('call8'):x+=3
 assert ops[x].startswith('l32r a9,') and ops[x+8].endswith('a9, 0x214')
 print(q.stem,hex(h),hex(t),reads,'next RMW',hex(word(arg(x))+0x214))
