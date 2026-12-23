"""Enumerate possible clock helper addresses using decoded C03 call site formulas."""
import json,re,struct
from pathlib import Path
p=Path('logs/xtensa')
# C03 call pc -> parent descriptor offset (positive) or selector displacement in bytes
parent={0x22ca9:28,0x22d0a:36,0x23266:56,0x2327e:60,0x2329c:60,0x232b4:56,
        0x234f8:32,0x23516:36,0x2352f:48,0x238e8:40,0x238f9:44,0x23902:28,
        0x23962:40,0x2396b:28,0x239ab:36}
child={0x22dde:0,0x22ea0:0,0x22ee1:32,0x22ef9:0,0x2354c:4,0x23557:24,0x23564:24,
       0x23588:20,0x23593:24,0x235d1:12,0x235eb:8}
def load(q):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 funcs={}
 for line in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]:
  a,n,s=line.split('\t')
  if s.startswith('entry '):cur=int(a,16);funcs[cur]={}
  if funcs:funcs[cur][int(a,16)]=s
 return d,funcs
def shape(f):
 return [re.sub('0x[0-9a-f]{8}$','@',s) for s in f.values()]
ref,fs=load(next(p.glob('c03*queues.json')))
def callers(funcs,h):
 return {a:entry for entry,f in funcs.items() for a,s in f.items() if s==f'call8 0x{h:08x}'}
calls=callers(fs,0x22b10)
assert set(calls)==parent.keys()|child.keys()
for q in sorted(p.glob('*-queues.json')):
 d,funcs=load(q)
 w=lambda i:struct.unpack_from('<I',d,i)[0]
 base=d.index(struct.pack('<I',0x5b114))
 root=base-0x254
 targets={w(base+i*28)+28 for i in range(3,7)}
 matches=[k for k,v in funcs.items() if shape(v)==shape(fs[0x22b10])]
 print(q.stem,'helper',list(map(hex,matches)))
 assert len(matches)==1
 current=callers(funcs,matches[0])
 outputs=set()
 for site,entry in calls.items():
  candidates=[e for e in set(current.values()) if shape(funcs[e])==shape(fs[entry])]
  if site==0x22dde:
   candidates=[e for e in set(current.values()) if shape(funcs[e])[:13]==shape(fs[entry])[:13]]
  assert len(candidates)==1,(hex(site),candidates)
  fn=funcs[candidates[0]]
  base_literals=[w(int(s.split()[-1],16)) for s in fn.values() if s.startswith('l32r ')]
  assert (base-0x8c if 0x2354c<=site<=0x23593 else root) in base_literals,hex(site)
  mapped=list(funcs[candidates[0]])[list(fs[entry]).index(site)]
  assert mapped in current
  if site==0x22dde:
   assert fn[mapped-127]=='l32i a5, a5, 0x254' and fn[mapped-4]=='mov.n a10, a5'
   assert not any(s.startswith(('mov.n a5,','l32i a5,','add.n a5,')) for a,s in fn.items() if mapped-127<a<mapped)
  if site in parent:out={w(root+i*72+8)+w(root+i*72+parent[site]) for i in range(8)}
  else:out={w(base+i*28)+child[site] for i in range(27)}
  outputs.update(out)
  current.pop(mapped)
 print(' distinct',len(outputs),'overlap',outputs&targets,'fixed sites',list(map(hex,current)))
 assert not outputs&targets
 fixed=set()
 for site,entry in current.items():
  f=funcs[entry]
  loads=[s for a,s in f.items() if site-12<=a<site and s.startswith('l32r a10,')]
  assert len(loads)==1
  fixed.add(w(int(loads[0].split()[-1],16)))
 assert fixed==(targets if q.stem.startswith('bc250') else set())
 print(' fixed controls confirmed',list(map(hex,sorted(fixed))))
