"""Checked bounds for computed REGPTR writes, assuming initial zero and Linux operand semantics."""
import subprocess,sys
from pathlib import Path
d=next(Path("extracted/atom-embedded").glob("Robin5*")).read_bytes()
w=lambda i:int.from_bytes(d[i:i+2],"little")
o=w(w(w(72)+32)+4+2*27)
n=min(d[o+42],d[o+43]) if d[o+2]>=4 else 2
print("table27",hex(o),"selector count",n)
assert 0<n<32
bounds={4:{0xbf71:896,0xbf90:0,0xbf9e:896,0xbfc8:0,0xbfd6:896,0xc004:0},
23:{0xace9:(n-1)*220,0xad18:(n-1)*128},35:{0xb3fc:255},46:{0xd32c:255,0xd338:255,0xd351:255},56:{0xbcf3:255}}
for t,sites in bounds.items():
 rows=subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True)
 c={int(a,16):(op,arg,bytes.fromhex(raw),[int(x,16) for x in edges.split(',') if x!='-']) for a,op,arg,raw,edges in map(str.split,rows.splitlines())}
 pending=[(min(c),0)];seen=set();hits=set();ranges=set()
 while pending:
  p,m=pending.pop()
  if (p,m) in seen:continue
  seen.add((p,m))
  op,arg,b,edges=c[p]
  if op=='setregblock':m=int.from_bytes(b[1:],'little')
  if arg=='ATOM_ARG_WS' and b[2]==0x48:
   if p in sites:
    hits.add(p);m=sites[p]
   elif op=='clear':m=0
   else:
    assert t==46 and b[1]==12 and d[0xd361:0xd369].hex()=='0000000080000400'
    m={0:128,2:4}[int.from_bytes(b[3:],'little')]
  def check(pos):
   assert pos+2<=len(b)
   a=int.from_bytes(b[pos:pos+2],'little')
   assert a+m<65536 and not (a<=0x2bff and a+m>=0x2800)
   if m>2:ranges.add((a,a+m))
  if arg=='ATOM_ARG_REG':check(2)
  if (arg.startswith('ATOM_ARG_') or op in ('switch','setfbbase')) and op not in ('clear','shift_left','shift_right') and b[1]&7==0:
   pos=2+(2 if arg=='ATOM_ARG_REG' else int(arg.startswith('ATOM_ARG_')))
   if op=='mask':pos+=[4,2,2,2,1,1,1,1][b[1]>>3&7]
   check(pos)
  pending.extend((e,m) for e in edges)
 assert hits==sites.keys() and len({p for p,m in seen})==len(c)
 print(t,len(c),len(hits),[(hex(a),hex(b)) for a,b in sorted(ranges)])
