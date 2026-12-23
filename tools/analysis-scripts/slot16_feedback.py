"""Resolve feature 34 and slot decimal 16 in archived 4700S images."""
from pathlib import Path
import struct,json
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def target(i):return int(ops[i].split()[-1],0)
 def lit(i):return word(target(i))
 delta=next(k for k,v in ops.items() if v=='l32i a8, a4, 0x110')-0x1d4f4
 base=lit(0x1d452+delta)
 init=word(base+16+34*4)
 print(name,hex(init))
 if name=='bc250':
  assert init==word(base+272+34*4)
  continue
 assert ops[init+150]=='movi.n a10, 0x10' and target(init+168)==0x1b1e4
 f=lit(init+152);ctx=lit(f+3)
 assert ops[f+41].startswith('bne a2, a5,')
 filt=target(f+22);update=target(f+29)
 assert ops[filt+17]=='lsi f0, a3, 0x0' and ops[update+148]=='ssxu f0, a2, a3'
 assert target(update+142)==0x3c4
 core=0xcf50 if name=='c0a' else 0xcf38
 for i in range(2):
  ctl=ctx+104+24*i
  out=lit(update+134)+4*d[ctl+1]
  assert d[ctl]==d[ctl+7]==1
  writes=[out+964*k for k in range(1,9)]
  print(hex(f),hex(ctx),i,'input',hex(word(ctx+24+44*i)),'output',hex(writes[0]),hex(writes[-1]),'core-relative',hex(writes[0]-core))
 from smu_literal_paths import trace
 sizes={int(a,16):int(n) for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 for a,pc,origin,s in sorted(trace([word(ctx+24)],ops,sizes,lit)):
  print('input reference',hex(pc),hex(origin),s)
