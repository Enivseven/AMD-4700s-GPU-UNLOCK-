"""Find group 7 wrappers and direct links independently of function labels."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def lit(pc):return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 fn,=[i-8 for i,s in ops.items() if s=='addx8 a7, a2, a2' and ops.get(i+6)=='l8ui a8, a7, 0x14']
 base=lit(fn+3)
 assert struct.unpack_from('<I',d,base+7*72+8)[0]==0x5f800
 sites=[i for i,s in ops.items() if s==f'call8 0x{fn:08x}' and ops.get(i-2)=='movi.n a10, 0x7']
 assert len(sites)==2
 for site,val in zip(sites,[1,0]):
  start=max(i for i,s in ops.items() if i<site and s.startswith('entry '))
  assert ops[start+6]=='l8ui a8, a8, 0x80'
  assert f'movi.n a11, {val:#x}' in [s for i,s in ops.items() if start<i<site]
  guard=lit(start+3)+128
  assert guard==base+7*72+20 and d[guard]==1
  raw=[hex(i) for i in range(len(d)-2) if d[i]&63==37 and (i&~3)+4+4*((int.from_bytes(d[i:i+3],'little')>>6)^0x20000)-0x80000==start]
  print(p.stem,hex(fn),val,hex(start),'guard',hex(guard),'group flag',hex(base+7*72+20),'raw calls',raw,'pointer count',d.count(struct.pack('<I',start)))
