"""Static first argument domain for direct selector callers including the float loop."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def lit(pc):return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 def callers(target):return [i for i,s in ops.items() if s==f'call8 0x{target:08x}']
 def parent(pc):return max(i for i,s in ops.items() if i<pc and s.startswith('entry '))
 fn,=[i-8 for i,s in ops.items() if s=="addx8 a7, a2, a2" and ops.get(i+6)=="l8ui a8, a7, 0x14"]
 setter=parent(callers(fn)[0])
 assert lit(setter+3)+128==lit(fn+3)+0x240
 loop=parent(callers(setter)[-1])
 a,b=lit(loop+3),lit(loop+6)
 assert ops[loop+38]=='l32i.n a4, a3, 0x8'
 assert ops[loop+171]=='addi.n a3, a3, 0x4' and ops[loop+173]=='addi.n a2, a2, 0xc'
 assert ops[loop+175]==f'beq a2, a5, 0x{loop+181:08x}'
 assert (b-a)%12==0
 ids=struct.unpack_from(f'<{(b-a)//12}I',d,a+8)
 print(p.stem,hex(setter),hex(loop),hex(a),ids)
 def arg(i):
  s=next(ops[k] for k in sorted([k for k in ops if i-9<=k<i],reverse=True) if ' a10,' in ops[k])
  assert s.startswith('movi.n a10,'),s
  return int(s.split()[-1],16)
 sites=callers(setter)
 direct=[arg(i) for i in sites if i<setter]
 z,r,f,*extra,last=[i for i in sites if i>setter]
 assert callers(parent(z))==[loop+57] and ops[loop+55]=='mov.n a10, a4'
 assert last==loop+153 and ops[last-5]=='mov.n a10, a4'
 assert callers(parent(r))==[]
 assert ops[f-5]=='mov.n a10, a2'
 via=[arg(i) for i in callers(parent(f))]
 fixed=direct+via+[arg(i) for i in extra]
 assert set(ids)==set(range(25))-set(range(14,19))
 assert set(fixed+list(ids))==set(range(26 if p.name.startswith('bc250') else 25))
 print('direct',direct,'frequency',via,'extra',len(extra),'unlinked',hex(parent(r)),'pointer count',d.count(struct.pack('<I',parent(r))))
 print('literal paths into table',[(hex(k),lit(k)-a) for k,s in ops.items() if s.startswith('l32r ') and a<=lit(k)<a+88])
