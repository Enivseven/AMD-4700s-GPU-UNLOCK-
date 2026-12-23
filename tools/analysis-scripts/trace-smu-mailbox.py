from pathlib import Path
import re
for stem in ['c03-smu046d','bc250-smu0587']:
 p=Path('logs/xtensa')
 ins={int(a,16):(int(n),s) for a,n,s in (l.split('\t',2) for l in (p/(stem+'-body.instructions.tsv')).read_text().splitlines()[1:])}
 def walk(roots):
  seen=set(); indirect=set(); gaps=set(); todo=list(roots)
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc not in ins:gaps.add(pc);continue
   n,s=ins[pc]; op=s.split()[0]; target=re.search(r'0x([0-9a-f]+)$',s)
   if op.startswith('ret'):continue
   if op.startswith('callx') or op=='jx':indirect.add(pc)
   if target and (op.startswith(('call','b','loop')) or op=='j'):todo.append(int(target[1],16))
   if op not in ('j','jx'):todo.append(pc+n)
  return seen,indirect,gaps
 roots=set(int(x,16) for x in re.findall(r'handler 0x([0-9a-f]+)',(p/(stem+'-queues.txt')).read_text()))
 for scope,r in [('all',roots),('q3.1b',[0x27f2c if stem.startswith('c03') else 0x2a958])]:
  reached,ind,gaps=walk(r)
  targets=[0x1f78c,0x27e2c] if stem.startswith('c03') else [0x2a2f4,0x2a32d,0x2a344,0x20078]
  if scope=="q3.1b" and stem.startswith("c03"):
   for site in sorted(ind):print([(hex(a),ins[a][1]) for a in sorted(ins) if site-20<=a<=site+4])
  print(stem,scope,len(r),'indirect sites',len(ind),'gaps',len(gaps),'target hits',[hex(t) for t in targets if t in reached])
