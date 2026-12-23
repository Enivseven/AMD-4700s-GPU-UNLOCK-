"""Offline UEFI replay. Vary only the 63 P5 snapshot positions."""
from gop_compare_commands import run
from pathlib import Path
import contextlib,io
rows=[l.split() for l in Path('logs/xtensa/p5-snapshot-defaults.txt').read_text().splitlines() if l.startswith('0x')]
names={int(a[1],16)-0x1100000:a[3] if len(a)>3 else '?' for a in rows}
seed={int(a[1],16)-0x1100000:int(a[-1],16) for a in rows if a[2]!='unknown'}
assert len(seed)==62 and len(names)==63
for cmd in (-1,-2):
 for case,initial in [('zero',{}),('header',seed),('ones',dict.fromkeys(names,0xffffffff))]:
  traces=[]
  for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
   with contextlib.redirect_stdout(io.StringIO()):
    result=run(*args,cmd,0,initial_regs=initial)
   traces.append(result)
  assert [e for e in traces[0][1] if e[1] in names]==[e for e in traces[1][1] if e[1] in names]
  assert traces[0][1][:299]==traces[1][1][:299]
  if cmd==-1:assert traces[0]==traces[1]
  if traces[0]!=traces[1]:print("diff",[(len(t[1]),t[2:]) for t in traces],[(i,a,b) for i,(a,b) in enumerate(zip(traces[0][1],traces[1][1])) if a!=b][:2])
  events=traces[0][1]
  writes={};pre=set()
  for w,r,v in events:
   if r in names:
    if w:writes[r]=v
    elif r not in writes:pre.add(r)
  if case=='zero':reference=writes;baseline=events
  print(cmd,case,len(events),'targets',len(writes),'read first',len(pre),'same access sequence',[(w,r) for w,r,v in baseline]==[(w,r) for w,r,v in events])
  print('nonzero defaults untouched',*[hex(r) for r in seed if seed[r] and r not in writes])
  for r in sorted(set(writes)|set(reference)):
   if writes.get(r)!=reference.get(r):print(names[r],hex(r),hex(reference.get(r,-1)),hex(writes.get(r,-1)))
