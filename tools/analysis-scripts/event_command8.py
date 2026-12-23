"""Static internal command routing. No hardware I/O."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def lit(i):return struct.unpack_from('<I',d,target(i))[0]
 def caller(fn):
  pc,=[i for i,s in ops.items() if s==f'call8 0x{fn:08x}']
  return pc
 a,b,c=map(caller,[0x1b460,0x1b4f8,0x1b474])
 assert a==b-23 and c==b+291
 g=target(a-11)
 for i in [a-11,b-18,c-11]:
  assert target(i)==g and ops[i-2]=='movi.n a10, 0x2'
 assert lit(g+3)+0x2e8==0x32000e8 and ops[g+17]=='l32i a3, a3, 0x2e8'
 assert ops[b-43]=='movi.n a4, 0xb'
 assert ops[b-10]==f'bnez.n a8, 0x{b+6:08x}' and ops[b-8]==f'bne a10, a4, 0x{b+6:08x}'
 assert ops[b-2]=='movi.n a12, 0x1'
 assert ops[0x1b4fd]=='slli a8, a3, 0x10' and ops[0x1b500]=='or a8, a2, a8'
 for site,code in [(0x1b46b,7),(0x1b509,8),(0x1b47f,6)]:
  assert target(site-4)==code and target(site)==0x10d0 and target(site+3)==site-4
 assert lit(0x10d9)+0x118==0x1210718 and lit(0x10d3)==0x20000
 assert ops[0x110f]=='bgez a2, 0x00001109' and ops[0x112d]=='extui a2, a2, 0x0, 0x10'
 print(p.stem,hex(a),hex(b),hex(c),hex(g),'data',hex(lit(0x10d9)+256))
 for site,s in sorted(ops.items()):
  if s!='call8 0x000010d0':continue
  prev=max(i for i in ops if i<site and ops[i].startswith(('movi.n a10,','movi a10,')))
  print(hex(site),'nearest immediate',hex(target(prev)),'distance',site-prev)
 if not p.name.startswith('bc'):
  call=caller(b-49)
  assert ops[call-2]=='movi.n a11, 0x1' and d[lit(call-5):lit(call-5)+3]==bytes.fromhex('120003')
  print('only decoded direct caller',hex(call),'ID 18, skips command 8')
 else:
  assert target(0x1fcbb)==b-49 and target(0x1fcb7)==6
  tab=lit(0x1fcb4)
  assert d[tab+6:tab+9]==bytes.fromhex('0b0003')
  print('six-record list third ID 11 qualifies if guard clear')
