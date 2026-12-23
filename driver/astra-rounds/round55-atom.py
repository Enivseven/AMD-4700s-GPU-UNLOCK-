"""Conservative control-flow traversal of the archived ATOM command tables."""
import runpy,re,struct,csv
from pathlib import Path
out=Path(__file__).parent
d=runpy.run_path('scripts/disassemble_atom_command.py')
spec=d['opcode_specs'](d['ATOM_C'].read_text())
rom=next(Path('extracted/atom').glob('bc250-3-00-bin*.rom')).read_bytes()
vf=Path('logs/live-bios/bc250-reference-vfct-dec08.bin').read_bytes()
live=vf[struct.unpack_from('<I',vf,52)[0]+28:][:len(rom)]
w=lambda i:struct.unpack_from('<H',rom,i)[0]
master=w(w(0x48)+30)
rows=[]
for i in range((w(master)-4)//2):
 base=w(master+4+i*2)
 if not base: continue
 end=base+w(base)
 assert end<=len(rom) and live[base:end]==rom[base:end]
 todo=[base+6]
 seen=set()
 while todo:
  pc=todo.pop()
  if pc in seen:continue
  if pc==end: continue
  assert base+6<=pc<end,(i,pc,base,end)
  seen.add(pc)
  text,nxt,calls=d['decode_instruction'](rom,pc,end,spec)
  rows.append((i,hex(pc),text))
  if text.startswith('JUMP_'):todo.append(base+int(text.split()[1],0))
  if text.startswith('SWITCH '):todo.extend(base+int(x,0) for x in re.findall(r'->(0x[0-9a-f]+)',text))
  if text not in ('EOT','END_INVALID') and not text.startswith('JUMP_ALWAYS'):todo.append(nxt)
with (out/'round55-atom.tsv').open('w') as f:
 writer=csv.writer(f,delimiter='\t')
 writer.writerow(['slot','ROM_offset','instruction'])
 writer.writerows(rows)
print(len(set(r[0] for r in rows)),'tables',len(rows),'instructions')
for row in rows:
 if re.search(r'REG\[0x005[789]\]|SET_REG_BLOCK|REG\[0x0053\]',row[2]):print(*row)
