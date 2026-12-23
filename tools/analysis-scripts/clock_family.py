"""Linear entry-delimited Xtensa comparison. Relative call targets excluded from exact match."""
from pathlib import Path
import re,difflib,collections
def parse(f):
 funcs={}
 cur=None
 for row in f.read_text().splitlines()[1:]:
  pc,n,ins=row.split('\t')
  if ins.startswith('entry '):
   cur=int(pc,16)
   funcs[cur]=[]
  if cur is not None:
   funcs[cur].append(re.sub(r'0x[0-9a-f]{8}$','@',ins))
 return funcs
allf={f.name.split('-')[0]:parse(f) for f in sorted(Path('logs/xtensa').glob('*-body.instructions.tsv'))}
print('P5',*allf)
for a in [0x23a64,0x23c40,0x23c78,0x23cb8,0x2aa20,0x2ab14,0x2af2c,0x2aff8,0x2b094,0x2b0b8,0x2b4d4]:
 ref=allf['bc250'][a]
 out=[]
 for build,fs in allf.items():
  exact=[hex(p) for p,t in fs.items() if t==ref]
  if exact:out.append(','.join(exact));continue
  m=difflib.SequenceMatcher(None,[],[s.split()[0] for s in ref],autojunk=False)
  best=(0,0)
  for p,t in fs.items():
   m.set_seq1([s.split()[0] for s in t])
   if m.real_quick_ratio()>best[0] and m.quick_ratio()>best[0]:best=max(best,(m.ratio(),p))
  out.append(f'{best[1]:x}~{best[0]:.2f}')
 print(hex(a),*out)
