"""Cross-check local SMU literal loads and subsequent status accesses offline."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def lit(i):
  assert d[i]&15==1
  ptr=((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536)
  assert int(ops[i].split()[-1],16)==ptr
  return struct.unpack_from('<I',d,ptr)[0]
 stages=[]
 for i,s in ops.items():
  if s!='l32i a8, a10, 0x208' or ops.get(i+14)!='l32i a11, a10, 0x21c':continue
  assert lit(i-9)==0x1107e00 and lit(i-6)==1<<20
  assert ops[i+9]==f'bnez.n a8, 0x{i+17:08x}'
  stages.append((hex(i),ops[i+17]))
 v,=[i for i,s in ops.items() if s=='s32i a8, a5, 0x11c' and ops.get(i+6)=='s32i a9, a5, 0x120' and lit(i-8)==0x110a200]
 assert ops[v+12]=='l32i a10, a5, 0x8c' and ops[v+31]=='s32i a2, a5, 0x8c'
 assert ops[v+37]=='l32i a12, a5, 0xd4' and ops[v+45]==f'beq a11, a4, 0x{v+34:08x}'
 entry=v-22
 assert ops[entry].startswith('entry ')
 print(p.name,stages,'VM',hex(entry),'compare',hex(lit(entry+9)),'calls',[hex(i) for i,s in ops.items() if s==f'call8 0x{entry:08x}'],'ptr',d.count(struct.pack('<I',entry)))
