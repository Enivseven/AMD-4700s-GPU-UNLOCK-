"""Conservative register bounds for BC table 77, zero incoming base. See atom-v6.12.c."""
from collections import defaultdict
from pathlib import Path
import subprocess,sys,runpy
def cfg(t):
 rows=subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True)
 return {int(a,16):(op,arg,bytes.fromhex(raw),[int(x,16) for x in edges.split(',') if x!='-']) for a,op,arg,raw,edges in map(str.split,rows.splitlines())}
c=cfg(77)
parents=defaultdict(set)
for p,(_,_,_,edges) in c.items():
 for e in edges:parents[e].add(p)
patterns={0xc71c:'20250002 030a4840',0xc72b:'030a4846',0xc8a0:'030a4148 560040 03214000 030a4840',0xc8ab:'030a4841',0xc927:'030a4148 560040 03214000 030a4840',0xc930:'030a4841',0xcbb6:'20250002 030a4148 03024840',0xcbbf:'030a4841',0xcd5a:'20250002 030a4840'}
for p,pat in patterns.items():
 for j,s in enumerate(reversed(pat.split())):
  if j:p,=parents[p]
  assert c[p][2].hex()==s
restore={0xc72b:0xc71c,0xc8ab:0xc8a0,0xc930:0xc927,0xcbbf:0xcbb6}
for end,start in restore.items():
 p=end
 while p!=start:
  p,=parents[p]
  assert c[p][1]!='ATOM_ARG_WS' or p==start
p=0xc71c
while p!=0xc702:
 p,=parents[p]
 assert c[p][1]!='ATOM_ARG_WS' or c[p][2][2]!=0x46 or p==0xc702
rom=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
assert rom[0xc2dc+0xb83:0xc2dc+0xb87]==bytes.fromhex('0000d800')
# Upper bounds over two entries. Temporary saves precede their restore.
todo=[(min(c),0)];seen=set();access=defaultdict(list)
while todo:
 p,m=todo.pop()
 if (p,m) in seen:continue
 seen.add((p,m))
 op,arg,b,edges=c[p]
 if op=='setregblock':assert b.hex()=='3a0000';m=0
 if arg=='ATOM_ARG_WS' and b[2]==0x48:
  if p in restore:m=216
  elif p in patterns:
   assert m<=216
   m=255 if p in (0xc8a0,0xc927) else 510
  else:assert b.hex()=='030c480000';m=216
 if op=='calltable':assert b[1]==21 and m<=216
 if op=='eot':assert m==0 or p==0xc389
 def add(pos):
  a=int.from_bytes(b[pos:pos+2],'little')
  assert a+m<65536 and not (a<=0x2bff and a+m>=0x2800)
  access[a,m].append(p)
 if arg=='ATOM_ARG_REG':add(2)
 if (arg.startswith('ATOM_ARG_') or op in ('switch','setfbbase')) and op not in ('clear','shift_left','shift_right') and b[1]&7==0:
  pos=2+(2 if arg=='ATOM_ARG_REG' else int(arg.startswith('ATOM_ARG_')))
  if op=='mask':pos+=[4,2,2,2,1,1,1,1][b[1]>>3&7]
  assert pos+2<=len(b)
  add(pos)
 todo.extend((e,m) for e in edges)
assert len({p for p,m in seen})==len(c)
print(len(c),'instructions',len(seen),'states')
for (a,m),pcs in sorted(access.items()):print(hex(a),hex(a+m),len(pcs),hex(pcs[0]))
ip=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse'](Path('logs/ssd-evidence/bc250-reference-ipd.bin'))
assert ip['binary']['checksum_ok'] and ip['binary']['tables'][0]['checksum_ok']
gc,=[i for i in ip['ips'] if i['name']=='GC']
print('GC bases (DWORD)',gc['bases'])
for base in map(lambda x:int(x,16),gc['bases']):
 assert all(not a<=base<=a+m for a,m in access)
assert all(m<=216 for p,m in seen if p in (0xc702,0xc895,0xc91c,0xcbb2))
