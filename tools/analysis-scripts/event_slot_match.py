"""Static function comparison with address operands normalized."""
from pathlib import Path
from difflib import SequenceMatcher
import re
root=Path('logs/xtensa')
groups={}
for line in (root/'event-install.txt').read_text().splitlines():
 if 'queues' in line:
  name=line.split()[0].replace('-queues','-body')
  ops={int(a,16):s for a,n,s in (l.split('\t') for l in (root/(name+'.instructions.tsv')).read_text().splitlines()[1:])}
  entries=sorted(i for i,s in ops.items() if s.startswith('entry '))
  group=groups[name]={};continue
 pc,slot,fn=map(lambda x:int(x,16),line.split())
 if fn not in entries:
  print('missing',name,hex(fn));continue
 end=entries[entries.index(fn)+1]
 seq=[]
 for k in sorted(i for i in ops if fn<=i<end):
  s=ops[k]
  if s.startswith(('l32r ','call','j ','b','loop')):s=re.sub(r'0x[0-9a-f]{8}', '@',s)
  seq.append(s)
 group[slot,fn]=tuple(seq)
ref=groups.pop('bc250-smu0587-body')
for name,g in groups.items():
 exact=[(k,l) for k,v in ref.items() for l,w in g.items() if v==w]
 print(name,len(ref),len(g),'exact same slot',sum(k[0]==l[0] for k,l in exact),'other',[(hex(k[0]),hex(l[0])) for k,l in exact if k[0]!=l[0]])
 for k,v in ref.items():
  if k[0] not in [11,22]:continue
  ranked=sorted(((SequenceMatcher(None,v,w,autojunk=False).ratio(),l,len(w)) for l,w in g.items()),reverse=True)
  print(hex(k[0]),len(v),'best',[(round(r,3),hex(l[0]),hex(l[1]),n) for r,l,n in ranked[:3]])
import json
def body(name):
 return Path(json.loads((root/(name.replace('-body','-queues.json'))).read_text())['file']).read_bytes()
bc=body('bc250-smu0587-body')
for fn,end in [(0x2b094,0x2b0b8),(0x25f2c,0x26191)]:
 pattern=b'';cursor=fn
 for row in (root/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:]:
  a,n,s=row.split('\t');pc=int(a,16);n=int(n)
  if not fn<=pc<end:continue
  assert pc==cursor;cursor+=n
  raw=bc[pc:pc+n]
  if s.startswith('l32r '):pattern+=re.escape(raw[:1])+b'..'
  elif s.startswith('call8 '):pattern+=b'...'
  else:pattern+=re.escape(raw)
 for name in ['bc250-smu0587-body',*groups]:
  hits=[hex(m.start()) for m in re.finditer(pattern,body(name),re.S)]
  print(hex(fn),name,hits)
  if name.startswith('bc'):assert hex(fn) in hits
