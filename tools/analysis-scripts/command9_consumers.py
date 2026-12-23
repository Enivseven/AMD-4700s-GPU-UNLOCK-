"""Check caller-visible command 9 result uses across decoded SMUs."""
from pathlib import Path
import re
files=sorted(Path('logs/xtensa').glob('*-body.instructions.tsv'))
assert len(files)==6
for f in files:
 rows=[(int(a,16),int(n),s) for a,n,s in (l.split('\t') for l in f.read_text().splitlines()[1:])]
 ins=[s for a,n,s in rows]
 assert ins.count('call8 0x0001b4c0')==1
 i=ins.index('call8 0x0001b4c0')
 assert ins[i-4:i]==['movi.n a10, 0x9','mov.n a11, a1','call8 0x0001b488','mov.n a10, a1']
 assert ins[i+1].startswith('l32r a10, ')
 start=max(k for k in range(i) if ins[k].startswith('entry '))
 end=ins.index('retw.n',i)
 for k in range(start,end):
  assert rows[k][0]+rows[k][1]==rows[k+1][0]
 refs=[(hex(rows[k][0]),ins[k]) for k in range(start+1,end) if re.search(r'\ba1\b',ins[k])]
 print(f.stem,hex(rows[i][0]),hex(rows[end][0]),refs)
 assert all(int(pc,16)<rows[i][0] for pc,s in refs)
