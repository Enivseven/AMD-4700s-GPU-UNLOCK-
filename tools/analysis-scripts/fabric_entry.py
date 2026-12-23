"""Audit direct entries to the shared fabric config loops in six Xtensa images."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 bc=p.name.startswith('bc')
 a,=[pc for pc,s in ops.items() if s=='entry a1, 0x20' and ops.get(pc+3)=='movi.n a10, 0x18' and ops.get(pc+11,'').startswith('bnez.n a3,') and ops.get(pc+18)=='retw.n']
 sub=int(ops[a+15].split()[-1],16)
 end=a+0x28a
 assert ops[end]=='retw.n' and ops[a+8]==f'beqz a10, 0x{end:08x}' and ops[a+13]=='movi.n a10, 0x0'
 assert ops[a+11]==f'bnez.n a3, 0x{a+20:08x}'
 direct=[];edges=[];nested=[]
 for i in range(len(d)-2):
  if d[i]&15!=5:continue
  t=(i&~3)+4+4*(int.from_bytes(d[i:i+3],'little',signed=True)>>6)
  if t==a:direct.append(i)
  if t==sub and not a<=i<=end:nested.append(i)
 for pc,s in ops.items():
  if a<=pc<=end:continue
  if s.startswith(('j ','b','loop','call')) and s.split()[-1].startswith('0x') and a<=int(s.split()[-1],16)<=end:edges.append(pc)
 assert direct==edges==([0x2b38a] if bc else [])
 assert struct.pack('<I',a) not in d
 if bc:assert ops[direct[0]-2]=='movi.n a11, 0x0'
 print(p.name,hex(a),'direct',list(map(hex,direct)),'child',hex(sub),'external child calls',list(map(hex,nested)),'child ptr count',d.count(struct.pack('<I',sub)))
